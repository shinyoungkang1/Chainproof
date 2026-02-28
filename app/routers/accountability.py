"""
Accountability routes - SLA tracking with on-chain timestamps.

Provides endpoints to:
  1. Deploy an AccountabilityTracker contract for a company
  2. Receive webhook events (from Zendesk, Freshdesk, etc.)
  3. Record each event on-chain with immutable timestamps
  4. Public SLA verification for customers
"""
import hashlib
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.accountability import (
    compile_tracker,
    create_tracker,
    record_event,
    check_sla_compliance,
    get_event_timeline,
    generate_sla_report,
)
from app.database import save_tracker, get_tracker, save_ticket_event, get_ticket_events

router = APIRouter(prefix="/accountability", tags=["accountability"])


# In-memory cache for contract ABIs (not stored in DB)
_abi_cache: dict[str, list] = {}


def _get_abi(tracker_address: str) -> list:
    """Get ABI from cache, or recompile if missing."""
    if tracker_address not in _abi_cache:
        compiled = compile_tracker()
        _abi_cache[tracker_address] = compiled["abi"]
    return _abi_cache[tracker_address]


# --- Pydantic Models ---

class CreateTracker(BaseModel):
    chain: str = "base_sepolia"
    company_name: str
    response_time_hours: float = 4.0   # default 4 hour SLA
    resolution_time_hours: float = 24.0  # default 24 hour SLA


class WebhookEvent(BaseModel):
    tracker_address: str
    chain: str
    ticket_id: str
    event_type: str   # ticket_created, assigned, response_sent, resolved, escalated
    event_data: str = ""  # optional extra data to hash


class SLAReportRequest(BaseModel):
    chain: str
    tracker_address: str
    ticket_ids: list[str]


# --- Endpoints ---

@router.post("/create-tracker")
async def create_tracker_endpoint(req: CreateTracker):
    """
    Deploy an AccountabilityTracker contract for a company.

    This creates a smart contract that records support ticket events
    with immutable on-chain timestamps for SLA verification.
    """
    try:
        response_seconds = int(req.response_time_hours * 3600)
        resolution_seconds = int(req.resolution_time_hours * 3600)

        result = create_tracker(
            chain=req.chain,
            company_name=req.company_name,
            response_time_limit=response_seconds,
            resolution_time_limit=resolution_seconds,
        )

        _abi_cache[result["address"]] = result["abi"]

        await save_tracker({
            "address": result["address"],
            "company_name": req.company_name,
            "chain": req.chain,
            "response_time_limit": response_seconds,
            "resolution_time_limit": resolution_seconds,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        return {
            "status": "tracker_deployed",
            "contract_address": result["address"],
            "chain": req.chain,
            "company_name": req.company_name,
            "sla_config": {
                "response_time_hours": req.response_time_hours,
                "resolution_time_hours": req.resolution_time_hours,
            },
            "tx_hash": result["tx_hash"],
            "explorer_url": result.get("explorer_url"),
            "next_steps": [
                "Configure your helpdesk webhook to POST to /accountability/webhook",
                "Each ticket event will be timestamped on-chain",
                "Customers can verify SLA at /accountability/verify/{ticket_id}",
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/webhook")
async def webhook_event(req: WebhookEvent):
    """
    Receive a webhook event from a helpdesk system (Zendesk, Freshdesk, etc.)
    and record it on-chain.

    The event_data is hashed to bytes32 before being stored on-chain,
    creating an immutable timestamp for SLA tracking.
    """
    tracker = await get_tracker(req.tracker_address)
    if not tracker:
        raise HTTPException(status_code=404, detail=f"Tracker {req.tracker_address} not found")

    abi = _get_abi(req.tracker_address)

    # Hash event data to bytes32
    event_hash = hashlib.sha256(req.event_data.encode()).digest()

    try:
        result = record_event(
            chain=req.chain,
            contract_address=req.tracker_address,
            abi=abi,
            ticket_id=req.ticket_id,
            event_type=req.event_type,
            event_hash=event_hash,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to record event: {e}")

    await save_ticket_event({
        "tracker_address": req.tracker_address,
        "ticket_id": req.ticket_id,
        "event_type": req.event_type,
        "event_hash": event_hash.hex(),
        "tx_hash": result["tx_hash"],
        "block_number": result["block"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    return {
        "status": "event_recorded",
        "ticket_id": req.ticket_id,
        "event_type": req.event_type,
        "event_hash": event_hash.hex(),
        "tx_hash": result["tx_hash"],
        "block": result["block"],
        "gas_used": result["gas_used"],
    }


@router.get("/ticket/{ticket_id}")
async def get_ticket_timeline(ticket_id: str, tracker_address: str, chain: str = "base_sepolia"):
    """
    Get the full event timeline for a ticket.
    Public endpoint for verification.
    """
    tracker = await get_tracker(tracker_address)
    if not tracker:
        raise HTTPException(status_code=404, detail=f"Tracker {tracker_address} not found")

    abi = _get_abi(tracker_address)

    try:
        timeline = get_event_timeline(chain, tracker_address, abi, ticket_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read timeline: {e}")

    db_events = await get_ticket_events(tracker_address, ticket_id)

    return {
        "ticket_id": ticket_id,
        "tracker_address": tracker_address,
        "chain": chain,
        "on_chain_events": timeline,
        "event_count": len(timeline),
        "db_events": db_events,
    }


@router.post("/sla-report")
async def sla_report_post(req: SLAReportRequest):
    """
    Generate SLA compliance report for multiple tickets.
    Accepts ticket IDs in request body.
    """
    tracker = await get_tracker(req.tracker_address)
    if not tracker:
        raise HTTPException(status_code=404, detail=f"Tracker {req.tracker_address} not found")

    abi = _get_abi(req.tracker_address)

    try:
        report = generate_sla_report(req.chain, req.tracker_address, abi, req.ticket_ids)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to generate report: {e}")

    return {
        "tracker_address": req.tracker_address,
        "chain": req.chain,
        **report,
    }


@router.get("/sla-report/{tracker_address}")
async def sla_report_get(tracker_address: str, chain: str = "base_sepolia"):
    """
    Get SLA compliance report for a tracker.
    Uses ticket IDs from the database.
    """
    tracker = await get_tracker(tracker_address)
    if not tracker:
        raise HTTPException(status_code=404, detail=f"Tracker {tracker_address} not found")

    abi = _get_abi(tracker_address)

    # Get all ticket IDs from DB events for this tracker
    events = await get_ticket_events(tracker_address)
    ticket_ids = list({e["ticket_id"] for e in events})

    if not ticket_ids:
        return {
            "tracker_address": tracker_address,
            "chain": chain,
            "total_tickets": 0,
            "fully_compliant": 0,
            "compliance_rate": 0,
            "tickets": [],
            "note": "No ticket events recorded yet.",
        }

    try:
        report = generate_sla_report(chain, tracker_address, abi, ticket_ids)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to generate report: {e}")

    return {
        "tracker_address": tracker_address,
        "chain": chain,
        **report,
    }


@router.get("/verify/{ticket_id}")
async def verify_ticket(ticket_id: str, tracker_address: str, chain: str = "base_sepolia"):
    """
    Customer-facing verification endpoint.

    Allows customers to independently verify their support ticket
    response times against the company's SLA commitments.
    All data comes directly from the blockchain.
    """
    tracker = await get_tracker(tracker_address)
    if not tracker:
        raise HTTPException(status_code=404, detail=f"Tracker {tracker_address} not found")

    abi = _get_abi(tracker_address)

    try:
        compliance = check_sla_compliance(chain, tracker_address, abi, ticket_id)
        timeline = get_event_timeline(chain, tracker_address, abi, ticket_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read on-chain data: {e}")

    response_hours = tracker["response_time_limit"] / 3600
    resolution_hours = tracker["resolution_time_limit"] / 3600

    return {
        "ticket_id": ticket_id,
        "tracker_address": tracker_address,
        "chain": chain,
        "company_name": tracker["company_name"],
        "sla_commitments": {
            "response_time_hours": response_hours,
            "resolution_time_hours": resolution_hours,
        },
        "compliance": compliance,
        "timeline": timeline,
        "verification_note": (
            "This data is read directly from the blockchain. "
            "Neither the company nor the customer can alter these records. "
            "Timestamps are set by the blockchain at the time of each event."
        ),
    }


@router.get("/explainer")
def accountability_explainer():
    """Explain blockchain-based SLA accountability and why it matters."""
    return {
        "what_is_blockchain_accountability": (
            "A system that records every support ticket event (creation, assignment, "
            "response, resolution) on a blockchain with immutable timestamps. "
            "Neither the vendor nor the customer can alter these records after the fact."
        ),
        "why_blockchain": {
            "immutable_timestamps": (
                "Each ticket event is timestamped by the blockchain itself. "
                "No one can backdate a response or claim they replied earlier than they did."
            ),
            "independent_verification": (
                "Customers can verify response times directly on the blockchain "
                "without relying on the vendor's internal reporting."
            ),
            "trustless_sla_enforcement": (
                "SLA compliance is calculated by smart contract logic, not by "
                "the vendor's own tools. The math is transparent and auditable."
            ),
            "tamper_proof_audit_trail": (
                "The full history of every ticket is permanently recorded. "
                "Useful for regulatory compliance, dispute resolution, and "
                "vendor accountability reporting."
            ),
        },
        "how_it_works": {
            "step_1": "Company deploys an AccountabilityTracker contract with SLA time limits",
            "step_2": "Helpdesk (Zendesk/Freshdesk) webhook sends events to /accountability/webhook",
            "step_3": "Each event is hashed and recorded on-chain with a blockchain timestamp",
            "step_4": "Customers verify SLA compliance at /accountability/verify/{ticket_id}",
        },
        "use_case": (
            "A managed IT provider promises 4-hour response and 24-hour resolution SLAs. "
            "Every Zendesk ticket event is automatically sent to the blockchain via webhook. "
            "The customer can independently verify that response times meet the SLA, "
            "with cryptographic proof that no records were altered."
        ),
        "trust_model": (
            "The customer doesn't need to trust the vendor's reporting. "
            "They don't need to trust a third-party auditor. "
            "They verify directly against the blockchain - the same immutable "
            "ledger that both parties agreed to use."
        ),
        "supported_event_types": [
            "ticket_created - Customer opens a support ticket",
            "assigned - Ticket assigned to an agent",
            "response_sent - First response sent to customer",
            "resolved - Ticket marked as resolved",
            "escalated - Ticket escalated to higher tier",
        ],
        "integrations": [
            "Zendesk - via webhook triggers",
            "Freshdesk - via automation rules",
            "ServiceNow - via business rules",
            "Jira Service Management - via automation",
            "Any system with webhook support",
        ],
    }
