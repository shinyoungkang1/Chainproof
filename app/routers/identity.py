"""
Decentralized Identity routes.
DID (Decentralized Identifiers) + Verifiable Credentials on-chain.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from web3 import Web3

router = APIRouter(prefix="/identity", tags=["identity"])


class CreateDID(BaseModel):
    """Create a new decentralized identity."""
    chain: str = "base_sepolia"
    label: str  # Human-readable label like "shin-main"


class IssueClaim(BaseModel):
    """Issue a verifiable credential to a DID."""
    subject_address: str
    claim_type: str  # KYC, ACCREDITED_INVESTOR, DEGREE, etc.
    claim_data: str  # The actual claim content (hashed before on-chain)
    expires_days: int = 365


# In-memory DID registry for local experimentation
_local_dids: dict[str, dict] = {}


@router.post("/create-did")
def create_did(req: CreateDID):
    """
    Create a local DID (Decentralized Identifier).

    In production this would:
    1. Generate a new keypair
    2. Register DID on-chain via IdentityRegistry.registerDID()
    3. Create a DID document following W3C DID spec
    """
    from eth_account import Account
    account = Account.create()

    did_uri = f"did:ethr:{req.chain}:{account.address}"

    _local_dids[did_uri] = {
        "did": did_uri,
        "address": account.address,
        "label": req.label,
        "chain": req.chain,
        "claims": [],
        "delegates": [],
    }

    return {
        "did": did_uri,
        "address": account.address,
        "label": req.label,
        "note": "Private key generated but NOT stored (this is a demo). "
                "In production, use a secure key management system.",
        "next_steps": [
            "Register on-chain: POST /contracts/deploy with contract_name=IdentityRegistry",
            "Issue claims: POST /identity/issue-claim",
            "Verify claims: GET /identity/verify/{did}",
        ],
    }


@router.post("/issue-claim")
def issue_claim(req: IssueClaim):
    """
    Issue a verifiable credential (claim) about a subject.

    Example claims:
    - KYC: "This person has been identity-verified"
    - ACCREDITED_INVESTOR: "This person meets SEC accredited investor criteria"
    - DEGREE: "This person holds a BS in Computer Science from UT Austin"
    """
    claim_hash = Web3.keccak(text=req.claim_data).hex()

    return {
        "status": "claim_prepared",
        "subject": req.subject_address,
        "claim_type": req.claim_type,
        "claim_hash": claim_hash,
        "expires_days": req.expires_days,
        "note": (
            "The actual claim data is hashed (claim_hash) before going on-chain. "
            "Only the hash is stored on the blockchain - the full data stays private. "
            "Anyone can verify the claim by re-hashing the data and comparing."
        ),
        "on_chain_call": {
            "contract": "IdentityRegistry",
            "function": "issueClaim",
            "args": [
                req.subject_address,
                req.claim_type,
                claim_hash,
                f"{req.expires_days} days from now (unix timestamp)",
            ],
        },
    }


@router.get("/dids")
def list_dids():
    """List all locally created DIDs."""
    return {"dids": list(_local_dids.values())}


@router.get("/explainer")
def identity_explainer():
    """Explain decentralized identity and why blockchain."""
    return {
        "what_is_decentralized_identity": (
            "A system where YOU own your identity data, not Google/Facebook/government. "
            "Your identity lives on a blockchain as a DID (Decentralized Identifier), "
            "and claims about you (KYC, degrees, certifications) are issued as "
            "Verifiable Credentials by trusted issuers."
        ),
        "why_blockchain_for_identity": {
            "self_sovereign": (
                "Your identity isn't controlled by any company. No one can "
                "'delete your account' or lock you out of your own identity."
            ),
            "portable": (
                "KYC verified on one platform? That credential works everywhere. "
                "No re-verifying on every new service."
            ),
            "privacy_preserving": (
                "Only the HASH of your data goes on-chain. You choose what to reveal. "
                "Zero-knowledge proofs can prove 'I'm over 18' without revealing your age."
            ),
            "verifiable_without_calling_issuer": (
                "Anyone can verify your university degree by checking the on-chain "
                "credential. No need to call the university. Instant, 24/7."
            ),
            "revocable": (
                "Issuers can revoke credentials (expired license, terminated employment) "
                "and that revocation is immediately visible to all verifiers."
            ),
        },
        "w3c_standards": {
            "DID": "did:ethr:0x1234... - W3C Decentralized Identifier",
            "VC": "Verifiable Credential - signed claim from a trusted issuer",
            "VP": "Verifiable Presentation - user shares selected claims with a verifier",
        },
        "real_projects": [
            "ENS (Ethereum Name Service) - human-readable names for addresses",
            "Worldcoin - proof of personhood via iris scan",
            "Polygon ID - ZK-based identity with selective disclosure",
            "Ceramic/ComposeDB - decentralized data for DID documents",
            "Gitcoin Passport - reputation scoring from multiple credentials",
        ],
    }
