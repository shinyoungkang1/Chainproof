"""
Accountability service - SLA tracking with on-chain timestamps.
Deploys and interacts with the AccountabilityTracker smart contract.
"""
from app.services.compiler import compile_contract
from app.services.blockchain import deploy_contract, read_contract, get_web3, get_account, CHAINS

TRACKER_SOL = "contracts/AccountabilityTracker.sol"


def compile_tracker() -> dict:
    """Compile the AccountabilityTracker contract."""
    return compile_contract(TRACKER_SOL)


def create_tracker(chain: str, company_name: str, response_time_limit: int, resolution_time_limit: int) -> dict:
    """Deploy a new AccountabilityTracker contract. Time limits in seconds."""
    compiled = compile_tracker()
    result = deploy_contract(
        chain=chain,
        abi=compiled["abi"],
        bytecode=compiled["bytecode"],
        constructor_args=[company_name, response_time_limit, resolution_time_limit],
    )
    return {**result, "abi": compiled["abi"]}


def record_event(chain: str, contract_address: str, abi: list, ticket_id: str, event_type: str, event_hash: bytes) -> dict:
    """Record a ticket event on-chain."""
    w3 = get_web3(chain)
    account = get_account()
    contract = w3.eth.contract(address=w3.to_checksum_address(contract_address), abi=abi)
    tx = contract.functions.recordEvent(ticket_id, event_type, event_hash).build_transaction({
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address),
        "gas": 3_000_000,
        "gasPrice": w3.eth.gas_price,
        "chainId": CHAINS[chain]["chain_id"],
    })
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return {"tx_hash": receipt.transactionHash.hex(), "block": receipt.blockNumber, "gas_used": receipt.gasUsed}


def check_sla_compliance(chain: str, contract_address: str, abi: list, ticket_id: str) -> dict:
    """Check SLA compliance for a ticket."""
    result = read_contract(chain, contract_address, abi, "checkSLACompliance", [ticket_id])
    return {
        "responded": result[0],
        "resolved": result[1],
        "response_time_seconds": result[2],
        "resolution_time_seconds": result[3],
        "response_compliant": result[4],
        "resolution_compliant": result[5],
    }


def get_event_timeline(chain: str, contract_address: str, abi: list, ticket_id: str) -> list:
    """Get full event timeline for a ticket."""
    count = read_contract(chain, contract_address, abi, "getTicketEventCount", [ticket_id])
    events = []
    for i in range(count):
        event = read_contract(chain, contract_address, abi, "getTicketEvent", [ticket_id, i])
        events.append({
            "event_type": event[0],
            "event_hash": event[1].hex() if isinstance(event[1], bytes) else event[1],
            "timestamp": event[2],
            "reporter": event[3],
        })
    return events


def generate_sla_report(chain: str, contract_address: str, abi: list, ticket_ids: list[str]) -> dict:
    """Generate SLA compliance report across multiple tickets."""
    results = []
    compliant_count = 0
    for ticket_id in ticket_ids:
        compliance = check_sla_compliance(chain, contract_address, abi, ticket_id)
        compliance["ticket_id"] = ticket_id
        results.append(compliance)
        if compliance["response_compliant"] and compliance["resolution_compliant"]:
            compliant_count += 1

    total = len(ticket_ids)
    return {
        "total_tickets": total,
        "fully_compliant": compliant_count,
        "compliance_rate": round(compliant_count / total * 100, 1) if total > 0 else 0,
        "tickets": results,
    }
