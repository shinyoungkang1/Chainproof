"""
Provenance service - file hashing and on-chain content registration.
Provides immutable proof that a specific file existed at a specific time.
"""
import hashlib

from app.services.blockchain import get_web3, get_account, CHAINS


def hash_file(file_bytes: bytes) -> str:
    """Compute SHA-256 hash of file bytes. Returns hex string."""
    return hashlib.sha256(file_bytes).hexdigest()


def hash_to_bytes32(hex_hash: str) -> bytes:
    """Convert a hex hash string to bytes32 for on-chain storage."""
    return bytes.fromhex(hex_hash)


def anchor_hash_on_chain(chain: str, file_hash: str) -> dict:
    """
    Anchor a file hash on-chain by sending a transaction with the hash
    in the data field.

    This creates an immutable, timestamped record on the blockchain that
    proves the hash existed at the time the block was mined.
    """
    w3 = get_web3(chain)
    account = get_account()

    tx = {
        "from": account.address,
        "to": account.address,
        "value": 0,
        "data": w3.to_bytes(hexstr=file_hash),
        "nonce": w3.eth.get_transaction_count(account.address),
        "gas": 100_000,
        "gasPrice": w3.eth.gas_price,
        "chainId": CHAINS[chain]["chain_id"],
    }
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    return {
        "tx_hash": receipt.transactionHash.hex(),
        "block_number": receipt.blockNumber,
        "timestamp": w3.eth.get_block(receipt.blockNumber).timestamp,
        "explorer_url": f"{CHAINS[chain]['explorer']}/tx/{receipt.transactionHash.hex()}",
    }
