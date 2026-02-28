"""
Blockchain interaction service.
Handles connecting to chains, deploying contracts, and reading state.
"""
import os
from web3 import Web3
from eth_account import Account

# Chain configurations
CHAINS = {
    "ethereum": {
        "rpc": "https://eth.llamarpc.com",
        "chain_id": 1,
        "explorer": "https://etherscan.io",
    },
    "base": {
        "rpc": "https://mainnet.base.org",
        "chain_id": 8453,
        "explorer": "https://basescan.org",
    },
    "base_sepolia": {
        "rpc": "https://sepolia.base.org",
        "chain_id": 84532,
        "explorer": "https://sepolia.basescan.org",
    },
    "arbitrum": {
        "rpc": "https://arb1.arbitrum.io/rpc",
        "chain_id": 42161,
        "explorer": "https://arbiscan.io",
    },
    "arbitrum_sepolia": {
        "rpc": "https://sepolia-rollup.arbitrum.io/rpc",
        "chain_id": 421614,
        "explorer": "https://sepolia.arbiscan.io",
    },
}


def get_web3(chain: str = "base") -> Web3:
    """Connect to a blockchain network."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain}. Available: {list(CHAINS.keys())}")

    config = CHAINS[chain]
    # Use env var override if set
    rpc_url = os.getenv(f"{chain.upper()}_RPC_URL", config["rpc"])
    w3 = Web3(Web3.HTTPProvider(rpc_url))

    if not w3.is_connected():
        raise ConnectionError(f"Failed to connect to {chain} at {rpc_url}")

    return w3


def get_account():
    """Load the deployer account from env."""
    private_key = os.getenv("DEPLOYER_PRIVATE_KEY")
    if not private_key:
        raise ValueError("DEPLOYER_PRIVATE_KEY not set in .env")
    return Account.from_key(private_key)


def get_chain_info(chain: str = "base") -> dict:
    """Get info about the connected chain."""
    w3 = get_web3(chain)
    return {
        "chain": chain,
        "chain_id": w3.eth.chain_id,
        "latest_block": w3.eth.block_number,
        "gas_price_gwei": round(w3.from_wei(w3.eth.gas_price, "gwei"), 2),
        "connected": w3.is_connected(),
        "explorer": CHAINS[chain]["explorer"],
    }


def deploy_contract(
    chain: str,
    abi: list,
    bytecode: str,
    constructor_args: list | None = None,
) -> dict:
    """
    Deploy a compiled contract to a chain.
    Returns {"address": "0x...", "tx_hash": "0x...", "block": 123}
    """
    w3 = get_web3(chain)
    account = get_account()

    contract = w3.eth.contract(abi=abi, bytecode=bytecode)

    args = constructor_args or []
    tx = contract.constructor(*args).build_transaction(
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
        "address": receipt.contractAddress,
        "tx_hash": receipt.transactionHash.hex(),
        "block": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
        "explorer_url": f"{CHAINS[chain]['explorer']}/address/{receipt.contractAddress}",
    }


def read_contract(chain: str, address: str, abi: list, function_name: str, args: list | None = None):
    """Call a read-only function on a deployed contract."""
    w3 = get_web3(chain)
    contract = w3.eth.contract(address=Web3.to_checksum_address(address), abi=abi)
    func = contract.functions[function_name]
    return func(*(args or [])).call()
