"""
Blockchain Experimentation API

A FastAPI backend for experimenting with:
- Smart contract compilation & deployment (Ethereum, Base, Arbitrum)
- RWA (Real World Asset) tokenization
- Decentralized Identity (DIDs + Verifiable Credentials)
- AI Agent wallets with on-chain guardrails
- Freelancer Escrow with milestone-based payments
- Content Provenance (file hash anchoring on-chain)
- SLA Accountability tracking with on-chain timestamps

Run: cd /home/shin/blockchain && source venv/bin/activate && uvicorn app.main:app --reload
Docs: http://localhost:8000/docs
"""
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()

from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    await init_db()
    yield


app = FastAPI(
    title="Blockchain Lab",
    description=(
        "Experiment with smart contracts, RWA tokenization, "
        "decentralized identity, AI agent wallets, freelancer escrow, "
        "content provenance, and SLA accountability on "
        "Ethereum L1, Base, and Arbitrum."
    ),
    version="0.2.0",
    lifespan=lifespan,
)

# Import and register routers
from app.routers import contracts, rwa, identity, agents, escrow, provenance, accountability

app.include_router(contracts.router)
app.include_router(rwa.router)
app.include_router(identity.router)
app.include_router(agents.router)
app.include_router(escrow.router)
app.include_router(provenance.router)
app.include_router(accountability.router)


@app.get("/")
def root():
    return {
        "name": "Blockchain Lab",
        "endpoints": {
            "docs": "/docs (Swagger UI - try everything here)",
            "contracts": {
                "/contracts/chains": "List available blockchains",
                "/contracts/chains/{chain}/info": "Live chain info (block number, gas)",
                "/contracts/compile/{name}": "Compile a Solidity contract",
                "/contracts/compile-all": "Compile all contracts",
                "/contracts/deploy": "Deploy a contract to a chain",
                "/contracts/read": "Read data from a deployed contract",
            },
            "rwa": {
                "/rwa/explainer": "What is RWA tokenization & why blockchain?",
                "/rwa/define-asset": "Define a real-world asset to tokenize",
                "/rwa/assets": "List defined assets",
            },
            "identity": {
                "/identity/explainer": "What is decentralized identity?",
                "/identity/create-did": "Create a Decentralized Identifier",
                "/identity/issue-claim": "Issue a verifiable credential",
                "/identity/dids": "List created DIDs",
            },
            "agents": {
                "/agents/explainer": "Why do AI agents need blockchain?",
                "/agents/create-agent-wallet": "Create an AI agent wallet",
                "/agents/agents": "List agent wallets",
            },
            "escrow": {
                "/escrow/explainer": "Why freelancer escrow on blockchain?",
                "/escrow/create-project": "Create escrow project with milestones",
                "/escrow/fund": "Fund an escrow project",
                "/escrow/submit-deliverable": "Submit deliverable (hash on-chain)",
                "/escrow/approve/{milestone_id}": "Approve milestone, release funds",
                "/escrow/dispute/{milestone_id}": "Dispute a milestone",
                "/escrow/project/{address}": "Full project status + timeline",
                "/escrow/verify/{address}": "Public verification page",
            },
            "provenance": {
                "/provenance/register": "Upload file, anchor hash on-chain",
                "/provenance/verify/{hash}": "Verify file hash exists on-chain",
                "/provenance/certificate/{hash}": "Get verification certificate",
            },
            "accountability": {
                "/accountability/explainer": "Why SLA tracking on blockchain?",
                "/accountability/create-tracker": "Deploy SLA tracker for a company",
                "/accountability/webhook": "Receive helpdesk webhook events",
                "/accountability/ticket/{ticket_id}": "Public ticket timeline",
                "/accountability/sla-report/{tracker_address}": "SLA compliance report",
                "/accountability/verify/{ticket_id}": "Customer verification page",
            },
        },
    }
