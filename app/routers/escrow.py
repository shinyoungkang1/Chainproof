"""
Escrow routes for freelancer project management.

Full lifecycle:
  1. Create a project (deploy escrow contract with milestones)
  2. Fund the project (client deposits ETH)
  3. Submit deliverables (freelancer submits work hashes per milestone)
  4. Approve milestones (client approves, releasing funds)
  5. Dispute milestones (either party can trigger arbitration)
"""
import time
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from web3 import Web3

from app.services.escrow import (
    compile_escrow,
    create_project,
    add_milestone,
    fund_project,
    submit_deliverable,
    approve_milestone,
    dispute_milestone,
    get_project_status,
    get_timeline,
)
from app.database import (
    save_project,
    get_project,
    update_project_status,
    save_milestone as save_milestone_db,
    save_event,
)

router = APIRouter(prefix="/escrow", tags=["escrow"])


# --- Pydantic models ---


class MilestoneDefinition(BaseModel):
    description: str
    amount_eth: float
    deadline_days: int  # days from now


class CreateProject(BaseModel):
    chain: str = "base_sepolia"
    freelancer_address: str
    arbitrator_address: str
    milestones: list[MilestoneDefinition]


class FundProject(BaseModel):
    chain: str
    contract_address: str


class SubmitDeliverable(BaseModel):
    chain: str
    contract_address: str
    milestone_id: int
    file_hash: str  # hex string of SHA-256


class ApproveMilestone(BaseModel):
    chain: str
    contract_address: str


# In-memory cache for contract ABIs (not stored in DB)
_abi_cache: dict[str, list] = {}


def _get_abi(contract_address: str) -> list:
    """Get ABI from cache, or recompile if missing."""
    if contract_address not in _abi_cache:
        compiled = compile_escrow()
        _abi_cache[contract_address] = compiled["abi"]
    return _abi_cache[contract_address]


# --- Endpoints ---


@router.post("/create-project")
async def create_project_endpoint(req: CreateProject):
    """
    Deploy a new escrow contract and add milestones.

    This deploys the Escrow smart contract with the freelancer and arbitrator
    addresses, then adds each milestone with its funding amount and deadline.
    """
    try:
        result = create_project(
            chain=req.chain,
            freelancer_address=req.freelancer_address,
            arbitrator_address=req.arbitrator_address,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Contract deployment failed: {e}")

    contract_address = result["address"]
    abi = result["abi"]
    _abi_cache[contract_address] = abi
    milestone_results = []

    total_eth = sum(ms.amount_eth for ms in req.milestones)

    for i, ms in enumerate(req.milestones):
        desc_hash = Web3.keccak(text=ms.description)
        amount_wei = Web3.to_wei(ms.amount_eth, "ether")
        deadline = int(time.time()) + (ms.deadline_days * 86400)

        try:
            ms_result = add_milestone(
                chain=req.chain,
                contract_address=contract_address,
                abi=abi,
                description_hash=desc_hash,
                amount_wei=amount_wei,
                deadline=deadline,
            )
            milestone_results.append(
                {
                    "description": ms.description,
                    "amount_eth": ms.amount_eth,
                    "deadline_days": ms.deadline_days,
                    "tx_hash": ms_result["tx_hash"],
                }
            )
            await save_milestone_db({
                "project_address": contract_address,
                "milestone_index": i,
                "description_hash": desc_hash.hex(),
                "amount": str(amount_wei),
                "deadline": str(deadline),
                "status": "pending",
            })
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to add milestone '{ms.description}': {e}",
            )

    now = datetime.now(timezone.utc).isoformat()
    await save_project({
        "address": contract_address,
        "client": result.get("address", "deployer"),
        "freelancer": req.freelancer_address,
        "arbitrator": req.arbitrator_address,
        "chain": req.chain,
        "status": "created",
        "total_amount": str(Web3.to_wei(total_eth, "ether")),
        "created_at": now,
    })
    await save_event({
        "project_address": contract_address,
        "event_type": "project_created",
        "data": {"milestone_count": len(req.milestones), "total_eth": total_eth},
        "tx_hash": result["tx_hash"],
        "block_number": result["block"],
        "timestamp": now,
    })

    return {
        "status": "project_created",
        "contract_address": contract_address,
        "chain": req.chain,
        "explorer_url": result["explorer_url"],
        "deploy_tx": result["tx_hash"],
        "milestone_count": len(req.milestones),
        "total_funding_required_eth": total_eth,
        "milestones": milestone_results,
        "next_step": f"Fund the project with POST /escrow/fund (send {total_eth} ETH)",
    }


@router.post("/fund")
async def fund_project_endpoint(req: FundProject):
    """
    Fund the escrow project. Client deposits ETH to cover all milestones.
    """
    project = await get_project(req.contract_address)
    if not project:
        raise HTTPException(
            status_code=404,
            detail=f"Project {req.contract_address} not found. Create it first.",
        )

    abi = _get_abi(req.contract_address)
    total_wei = int(project["total_amount"])
    total_eth = Web3.from_wei(total_wei, "ether")

    try:
        result = fund_project(
            chain=req.chain,
            contract_address=req.contract_address,
            abi=abi,
            amount_wei=total_wei,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Funding failed: {e}")

    await update_project_status(req.contract_address, "funded")

    return {
        "status": "project_funded",
        "contract_address": req.contract_address,
        "amount_eth": float(total_eth),
        "tx_hash": result["tx_hash"],
        "block": result["block"],
        "gas_used": result["gas_used"],
        "next_step": "Freelancer can now work and submit deliverables with POST /escrow/submit-deliverable",
    }


@router.post("/submit-deliverable")
async def submit_deliverable_endpoint(req: SubmitDeliverable):
    """
    Freelancer submits a SHA-256 hash of their deliverable for a milestone.

    The hash proves what was delivered at a specific point in time.
    The actual file stays off-chain; only the hash goes on the blockchain.
    """
    project = await get_project(req.contract_address)
    if not project:
        raise HTTPException(
            status_code=404,
            detail=f"Project {req.contract_address} not found.",
        )

    abi = _get_abi(req.contract_address)

    try:
        file_hash_bytes = bytes.fromhex(req.file_hash.removeprefix("0x"))
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="file_hash must be a valid hex string (SHA-256 hash of the deliverable file)",
        )

    try:
        result = submit_deliverable(
            chain=req.chain,
            contract_address=req.contract_address,
            abi=abi,
            milestone_id=req.milestone_id,
            file_hash=file_hash_bytes,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Submission failed: {e}")

    return {
        "status": "deliverable_submitted",
        "contract_address": req.contract_address,
        "milestone_id": req.milestone_id,
        "file_hash": req.file_hash,
        "tx_hash": result["tx_hash"],
        "block": result["block"],
        "gas_used": result["gas_used"],
        "next_step": f"Client reviews and approves with POST /escrow/approve/{req.milestone_id}",
    }


@router.post("/approve/{milestone_id}")
async def approve_milestone_endpoint(milestone_id: int, req: ApproveMilestone):
    """
    Client approves a milestone, triggering fund release to the freelancer.
    """
    project = await get_project(req.contract_address)
    if not project:
        raise HTTPException(
            status_code=404,
            detail=f"Project {req.contract_address} not found.",
        )

    abi = _get_abi(req.contract_address)

    try:
        result = approve_milestone(
            chain=req.chain,
            contract_address=req.contract_address,
            abi=abi,
            milestone_id=milestone_id,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Approval failed: {e}")

    return {
        "status": "milestone_approved",
        "contract_address": req.contract_address,
        "milestone_id": milestone_id,
        "tx_hash": result["tx_hash"],
        "block": result["block"],
        "gas_used": result["gas_used"],
        "note": "Funds for this milestone have been released to the freelancer.",
    }


@router.post("/dispute/{milestone_id}")
async def dispute_milestone_endpoint(milestone_id: int, req: ApproveMilestone):
    """
    Either party disputes a milestone, freezing funds for arbitration.
    The arbitrator (set at project creation) resolves the dispute.
    """
    project = await get_project(req.contract_address)
    if not project:
        raise HTTPException(
            status_code=404,
            detail=f"Project {req.contract_address} not found.",
        )

    abi = _get_abi(req.contract_address)

    try:
        result = dispute_milestone(
            chain=req.chain,
            contract_address=req.contract_address,
            abi=abi,
            milestone_id=milestone_id,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Dispute failed: {e}")

    return {
        "status": "milestone_disputed",
        "contract_address": req.contract_address,
        "milestone_id": milestone_id,
        "tx_hash": result["tx_hash"],
        "block": result["block"],
        "gas_used": result["gas_used"],
        "arbitrator": project.get("arbitrator", "unknown"),
        "note": "Funds are frozen. The arbitrator will review and resolve the dispute.",
    }


@router.get("/project/{address}")
async def get_project_endpoint(address: str):
    """
    Get full project status including on-chain milestone states and event timeline.
    """
    project = await get_project(address)
    if not project:
        raise HTTPException(
            status_code=404,
            detail=f"Project {address} not found.",
        )

    abi = _get_abi(address)
    chain = project["chain"]

    try:
        on_chain = get_project_status(
            chain=chain,
            contract_address=address,
            abi=abi,
        )
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to read on-chain status: {e}",
        )

    try:
        timeline = get_timeline(
            chain=chain,
            contract_address=address,
            abi=abi,
        )
    except Exception:
        timeline = []

    return {
        "contract_address": address,
        "chain": chain,
        "status": project["status"],
        "on_chain_status": on_chain,
        "timeline": timeline,
    }


@router.get("/verify/{address}")
async def verify_project(address: str):
    """
    Public verification page data.

    Anyone can verify the state of an escrow project on-chain.
    No login required - blockchain is the source of truth.
    """
    project = await get_project(address)
    if not project:
        raise HTTPException(
            status_code=404,
            detail=f"Project {address} not found in local database. "
            "You can still verify on-chain using the contract ABI.",
        )

    abi = _get_abi(address)
    chain = project["chain"]

    try:
        on_chain = get_project_status(
            chain=chain,
            contract_address=address,
            abi=abi,
        )
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to read on-chain status: {e}",
        )

    try:
        timeline = get_timeline(
            chain=chain,
            contract_address=address,
            abi=abi,
        )
    except Exception:
        timeline = []

    from app.services.blockchain import CHAINS

    return {
        "verification": "on-chain",
        "contract_address": address,
        "chain": chain,
        "explorer_url": f"{CHAINS[chain]['explorer']}/address/{address}",
        "client": on_chain["client"],
        "freelancer": on_chain["freelancer"],
        "arbitrator": on_chain["arbitrator"],
        "total_funded_wei": on_chain["total_funded"],
        "total_released_wei": on_chain["total_released"],
        "milestones": on_chain["milestones"],
        "timeline": timeline,
        "note": (
            "All data on this page is read directly from the blockchain. "
            "It cannot be altered by any party. Verify independently using "
            "the explorer link above."
        ),
    }


@router.get("/explainer")
def escrow_explainer():
    """Explain why blockchain escrow matters for freelancers and clients."""
    return {
        "what_is_blockchain_escrow": (
            "A smart contract that holds client funds and releases them to the "
            "freelancer only when milestones are completed and approved. No bank, "
            "no PayPal, no trusted third party - just code enforcing the agreement."
        ),
        "why_blockchain": {
            "no_trusted_third_party": (
                "Traditional escrow requires trusting a company (Escrow.com, PayPal, "
                "Upwork) to hold and release funds fairly. With blockchain escrow, "
                "the smart contract IS the escrow agent. It follows the rules exactly "
                "as written, with no discretion, bias, or fees beyond gas costs."
            ),
            "why_milestones": (
                "Milestones create incremental trust. Instead of 'pay everything upfront' "
                "(risky for client) or 'deliver everything first' (risky for freelancer), "
                "work is broken into verifiable chunks. Each approved milestone releases "
                "only that portion of funds. Both parties build trust gradually."
            ),
            "why_deliverable_hashing": (
                "When a freelancer submits work, the SHA-256 hash of the deliverable file "
                "is stored on-chain. This proves WHAT was delivered and WHEN. If there's a "
                "dispute, the deliverable can be re-hashed to prove it matches what was "
                "submitted. The actual file stays off-chain for privacy; the hash is the "
                "cryptographic proof."
            ),
            "immutable_accountability_trail": (
                "Every action - milestone creation, funding, deliverable submission, "
                "approval, dispute - is recorded as an on-chain event with a timestamp "
                "and the actor's address. This creates an immutable accountability trail "
                "that neither party can edit or delete. Perfect for dispute resolution."
            ),
        },
        "how_disputes_work": (
            "Either party can dispute a milestone, which freezes the funds. An arbitrator "
            "(set when the project was created) reviews the deliverable hash, the timeline "
            "of events, and resolves the dispute on-chain. The arbitrator's decision is "
            "final and executed by the smart contract."
        ),
        "compared_to_traditional": {
            "upwork": "Takes 20% fee, controls dispute resolution, can freeze accounts",
            "paypal": "Can reverse payments, 2.9% + $0.30 fee, buyer-biased disputes",
            "bank_escrow": "Expensive ($500+), slow (weeks), requires lawyers",
            "blockchain_escrow": "Gas fees only (~$0.01 on L2), instant release, transparent rules",
        },
        "ideal_for": [
            "Freelance software development projects",
            "Design and creative work with defined deliverables",
            "Cross-border contracts where trust is limited",
            "High-value projects where accountability matters",
            "Repeat clients building a verifiable track record",
        ],
    }
