"""
Content Provenance routes.

Provides immutable proof-of-existence for files:
  1. Upload a file and anchor its SHA-256 hash on-chain
  2. Verify a file's hash against the on-chain record
  3. Get a verification certificate for a registered file
"""
from datetime import datetime, timezone

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.provenance import hash_file, anchor_hash_on_chain

router = APIRouter(prefix="/provenance", tags=["provenance"])


# In-memory registry for experimentation (would be DB in production)
_provenance_records: dict[str, dict] = {}


@router.post("/register")
async def register_file(
    file: UploadFile = File(...),
    chain: str = "base_sepolia",
):
    """
    Upload a file and anchor its SHA-256 hash on-chain as proof of existence.

    The file content is hashed locally - only the hash goes on-chain,
    so the file itself remains private.
    """
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    file_hash = hash_file(file_bytes)

    # Check if this exact hash is already registered
    if file_hash in _provenance_records:
        existing = _provenance_records[file_hash]
        return {
            "status": "already_registered",
            "file_hash": file_hash,
            "file_name": existing["file_name"],
            "registered_at": existing["registered_at"],
            "tx_hash": existing["tx_hash"],
            "block_number": existing["block_number"],
            "chain": existing["chain"],
            "explorer_url": existing["explorer_url"],
        }

    try:
        result = anchor_hash_on_chain(chain, file_hash)
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to anchor hash on-chain: {e}",
        )

    record = {
        "file_hash": file_hash,
        "file_name": file.filename,
        "file_size": len(file_bytes),
        "registered_at": datetime.now(timezone.utc).isoformat(),
        "tx_hash": result["tx_hash"],
        "block_number": result["block_number"],
        "timestamp": result["timestamp"],
        "chain": chain,
        "explorer_url": result["explorer_url"],
    }
    _provenance_records[file_hash] = record

    return {
        "status": "registered",
        **record,
    }


@router.get("/verify/{file_hash}")
async def verify_file(file_hash: str):
    """
    Verify whether a file hash has been registered on-chain.

    Provide the SHA-256 hash of a file to check if it was previously
    registered through this service.
    """
    if file_hash not in _provenance_records:
        raise HTTPException(
            status_code=404,
            detail=f"No registration found for hash: {file_hash}",
        )

    record = _provenance_records[file_hash]
    return {
        "verified": True,
        "file_hash": record["file_hash"],
        "file_name": record["file_name"],
        "file_size": record["file_size"],
        "registered_at": record["registered_at"],
        "tx_hash": record["tx_hash"],
        "block_number": record["block_number"],
        "chain": record["chain"],
        "explorer_url": record["explorer_url"],
    }


@router.get("/certificate/{file_hash}")
async def get_certificate(file_hash: str):
    """
    Get a verification certificate for a registered file.

    Returns structured data a frontend would use to render
    a visual provenance certificate.
    """
    if file_hash not in _provenance_records:
        raise HTTPException(
            status_code=404,
            detail=f"No registration found for hash: {file_hash}",
        )

    record = _provenance_records[file_hash]
    return {
        "certificate": {
            "title": "Content Provenance Certificate",
            "file_hash": record["file_hash"],
            "file_name": record["file_name"],
            "file_size": record["file_size"],
            "registration_timestamp": record["registered_at"],
            "blockchain": record["chain"],
            "tx_hash": record["tx_hash"],
            "block_number": record["block_number"],
            "verification_url": record["explorer_url"],
            "statement": (
                f"This certifies that the file '{record['file_name']}' "
                f"(SHA-256: {record['file_hash'][:16]}...) was registered "
                f"on {record['chain']} at block {record['block_number']}. "
                f"The on-chain transaction serves as immutable proof that "
                f"this content existed at the time of registration."
            ),
        },
    }


@router.get("/explainer")
async def provenance_explainer():
    """Explain content provenance - what it is and why blockchain."""
    return {
        "what_is_content_provenance": (
            "Content provenance is cryptographic proof that a specific file "
            "existed at a specific time. By hashing a file and anchoring that "
            "hash on a blockchain, you create an immutable, publicly verifiable "
            "timestamp that cannot be forged or backdated."
        ),
        "why_blockchain": {
            "immutable_timestamp": (
                "Once a hash is recorded in a block, it cannot be altered or "
                "deleted. The block's timestamp proves the file existed at that "
                "moment - no central authority needed."
            ),
            "tamper_detection": (
                "Any change to the original file - even a single byte - produces "
                "a completely different hash. If the hash doesn't match, the file "
                "has been modified."
            ),
            "public_verifiability": (
                "Anyone can independently verify the proof by checking the "
                "transaction on a block explorer. No account or special access required."
            ),
            "privacy_preserving": (
                "Only the hash goes on-chain, not the file itself. The file content "
                "remains completely private while still being provable."
            ),
        },
        "use_cases": [
            "Intellectual property - prove you created something before a specific date",
            "Deliverable proof - verify a file was delivered at a certain time",
            "Document verification - confirm a contract or agreement hasn't been altered",
            "Research data integrity - prove experimental data wasn't modified after collection",
            "Digital art provenance - establish creation date and authenticity",
            "Legal evidence - timestamped proof for dispute resolution",
        ],
        "how_it_works": [
            "1. Upload your file to the /provenance/register endpoint",
            "2. The file is hashed locally using SHA-256 (the file never leaves the server)",
            "3. The hash is anchored on-chain in a transaction's data field",
            "4. You receive a tx_hash and block number as your proof",
            "5. Anyone can verify by calling /provenance/verify/{file_hash}",
            "6. The on-chain record is permanent and publicly auditable",
        ],
    }
