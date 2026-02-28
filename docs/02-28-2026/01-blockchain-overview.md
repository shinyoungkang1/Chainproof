# Blockchain Lab — Overview & Setup

## Project Structure
```
/home/shin/blockchain/
├── venv/                          # Python virtual environment
├── .env                           # RPC endpoints + test key
├── requirements.txt               # Pinned dependencies
├── contracts/
│   ├── RWAToken.sol               # ERC20 with KYC, asset-backed
│   ├── IdentityRegistry.sol       # DIDs + Verifiable Credentials
│   └── AgentWallet.sol            # AI agent wallet with guardrails
├── app/
│   ├── main.py                    # FastAPI app
│   ├── services/
│   │   ├── compiler.py            # Solidity → ABI + bytecode
│   │   └── blockchain.py          # Chain connections, deploy, read
│   └── routers/
│       ├── contracts.py           # Compile / deploy / read endpoints
│       ├── rwa.py                 # RWA tokenization workflow
│       ├── identity.py            # DID + credential management
│       └── agents.py              # AI agent wallet management
└── scripts/
    └── demo.py                    # CLI demo script
```

## Smart Contracts Built

### RWAToken.sol — Real World Asset Tokenization
- ERC20 token representing fractional ownership of real-world assets
- KYC/AML compliance: only verified addresses can hold tokens
- Asset metadata on-chain (type, description, valuation)
- Mint/burn by authorized issuer

### IdentityRegistry.sol — Decentralized Identity
- DID (Decentralized Identifier) registration
- Verifiable Credentials issued by trusted issuers
- Claims stored as hashes (privacy-preserving)
- Revocable credentials

### AgentWallet.sol — AI Agent Wallet with Guardrails
- Owner sets daily spending limits
- Allowlisted targets and functions
- Full audit trail of agent actions
- Separation of control (owner) from execution (agent)

## Live Chain Data (Feb 28, 2026)
| Chain | Block | Gas |
|-------|-------|-----|
| Base | #42,738,918 | 0.01 gwei (~$0.001/tx) |
| Arbitrum | #436,799,139 | 0.02 gwei |
| Ethereum L1 | #24,554,200 | 0.10 gwei |

## Running the API
```bash
cd /home/shin/blockchain
source venv/bin/activate
uvicorn app.main:app --reload
# Open http://localhost:8000/docs
```
