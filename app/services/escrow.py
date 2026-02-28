"""
Escrow service - handles freelancer escrow contract interactions.
Compiles, deploys, and interacts with the Escrow smart contract.
"""
from app.services.compiler import compile_contract
from app.services.blockchain import deploy_contract, read_contract, get_web3, get_account, CHAINS

ESCROW_SOL = "contracts/Escrow.sol"


def compile_escrow() -> dict:
    """Compile the Escrow contract, return ABI + bytecode."""
    return compile_contract(ESCROW_SOL)


def create_project(chain: str, freelancer_address: str, arbitrator_address: str) -> dict:
    """Compile and deploy a new Escrow contract. Returns deployment info."""
    compiled = compile_escrow()
    result = deploy_contract(
        chain=chain,
        abi=compiled["abi"],
        bytecode=compiled["bytecode"],
        constructor_args=[freelancer_address, arbitrator_address],
    )
    return {**result, "abi": compiled["abi"]}


def add_milestone(
    chain: str,
    contract_address: str,
    abi: list,
    description_hash: bytes,
    amount_wei: int,
    deadline: int,
) -> dict:
    """Add a milestone to the escrow contract. Returns tx hash."""
    w3 = get_web3(chain)
    account = get_account()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address), abi=abi
    )
    tx = contract.functions.addMilestone(
        description_hash, amount_wei, deadline
    ).build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 3_000_000,
            "gasPrice": w3.eth.gas_price,
            "chainId": CHAINS[chain]["chain_id"],
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return {
        "tx_hash": receipt.transactionHash.hex(),
        "block": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
    }


def fund_project(
    chain: str, contract_address: str, abi: list, amount_wei: int
) -> dict:
    """Fund the escrow project. Client sends ETH to the contract."""
    w3 = get_web3(chain)
    account = get_account()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address), abi=abi
    )
    tx = contract.functions.fundProject().build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 3_000_000,
            "gasPrice": w3.eth.gas_price,
            "chainId": CHAINS[chain]["chain_id"],
            "value": amount_wei,
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return {
        "tx_hash": receipt.transactionHash.hex(),
        "block": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
    }


def submit_deliverable(
    chain: str,
    contract_address: str,
    abi: list,
    milestone_id: int,
    file_hash: bytes,
) -> dict:
    """Freelancer submits a deliverable hash for a milestone."""
    w3 = get_web3(chain)
    account = get_account()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address), abi=abi
    )
    tx = contract.functions.submitDeliverable(
        milestone_id, file_hash
    ).build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 3_000_000,
            "gasPrice": w3.eth.gas_price,
            "chainId": CHAINS[chain]["chain_id"],
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return {
        "tx_hash": receipt.transactionHash.hex(),
        "block": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
    }


def approve_milestone(
    chain: str, contract_address: str, abi: list, milestone_id: int
) -> dict:
    """Client approves a milestone, triggering fund release."""
    w3 = get_web3(chain)
    account = get_account()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address), abi=abi
    )
    tx = contract.functions.approveMilestone(milestone_id).build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 3_000_000,
            "gasPrice": w3.eth.gas_price,
            "chainId": CHAINS[chain]["chain_id"],
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return {
        "tx_hash": receipt.transactionHash.hex(),
        "block": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
    }


def dispute_milestone(
    chain: str, contract_address: str, abi: list, milestone_id: int
) -> dict:
    """Either party disputes a milestone, freezing funds for arbitration."""
    w3 = get_web3(chain)
    account = get_account()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address), abi=abi
    )
    tx = contract.functions.disputeMilestone(milestone_id).build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 3_000_000,
            "gasPrice": w3.eth.gas_price,
            "chainId": CHAINS[chain]["chain_id"],
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return {
        "tx_hash": receipt.transactionHash.hex(),
        "block": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
    }


def get_project_status(chain: str, contract_address: str, abi: list) -> dict:
    """Read all milestone states from the contract."""
    client = read_contract(chain, contract_address, abi, "client")
    freelancer = read_contract(chain, contract_address, abi, "freelancer")
    arbitrator = read_contract(chain, contract_address, abi, "arbitrator")
    milestone_count = read_contract(chain, contract_address, abi, "milestoneCount")
    total_funded = read_contract(chain, contract_address, abi, "totalFunded")
    total_released = read_contract(chain, contract_address, abi, "totalReleased")

    milestones = []
    for i in range(milestone_count):
        ms = read_contract(chain, contract_address, abi, "milestones", [i])
        milestones.append(
            {
                "id": i,
                "description_hash": ms[0].hex() if isinstance(ms[0], bytes) else ms[0],
                "amount": ms[1],
                "deadline": ms[2],
                "status": ms[3],
                "deliverable_hash": ms[4].hex() if isinstance(ms[4], bytes) else ms[4],
            }
        )

    return {
        "client": client,
        "freelancer": freelancer,
        "arbitrator": arbitrator,
        "milestone_count": milestone_count,
        "total_funded": total_funded,
        "total_released": total_released,
        "milestones": milestones,
    }


def get_timeline(chain: str, contract_address: str, abi: list) -> list:
    """Read all events from the contract for an accountability trail."""
    w3 = get_web3(chain)
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address), abi=abi
    )

    events = []
    event_names = [
        "MilestoneAdded",
        "ProjectFunded",
        "DeliverableSubmitted",
        "MilestoneApproved",
        "MilestoneDisputed",
        "FundsReleased",
    ]

    for event_name in event_names:
        try:
            event_filter = getattr(contract.events, event_name)
            logs = event_filter.get_logs(from_block=0)
            for log in logs:
                events.append(
                    {
                        "event": event_name,
                        "block": log.blockNumber,
                        "tx_hash": log.transactionHash.hex(),
                        "args": {
                            k: v.hex() if isinstance(v, bytes) else v
                            for k, v in dict(log.args).items()
                        },
                    }
                )
        except Exception:
            pass  # Event may not exist in this contract version

    events.sort(key=lambda e: e["block"])
    return events
