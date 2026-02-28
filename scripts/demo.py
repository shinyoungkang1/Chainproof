#!/usr/bin/env python3
"""
Quick demo - compile contracts and query live chain data.
Run: cd /home/shin/blockchain && source venv/bin/activate && python scripts/demo.py
"""
import sys
sys.path.insert(0, "/home/shin/blockchain")

from app.services.compiler import compile_all_contracts
from app.services.blockchain import get_chain_info

print("=" * 60)
print("BLOCKCHAIN LAB - Quick Demo")
print("=" * 60)

# 1. Compile all contracts
print("\n--- Compiling Solidity Contracts ---")
results = compile_all_contracts("contracts")
for name, data in results.items():
    if "error" in data:
        print(f"  {name}: ERROR - {data['error']}")
    else:
        funcs = [f["name"] for f in data["abi"] if f.get("type") == "function"]
        print(f"  {name}: {len(funcs)} functions, {len(data['bytecode'])//2} bytes")
        print(f"    Functions: {', '.join(funcs)}")

# 2. Query live chains
print("\n--- Live Chain Status ---")
for chain in ["base", "arbitrum", "ethereum"]:
    try:
        info = get_chain_info(chain)
        print(f"  {chain}: block #{info['latest_block']:,}, gas {info['gas_price_gwei']} gwei")
    except Exception as e:
        print(f"  {chain}: {e}")

print("\n--- What We Built ---")
print("""
  3 Smart Contracts:
    - RWAToken.sol    → Tokenize real-world assets with KYC compliance
    - Identity.sol    → Decentralized identity with verifiable credentials
    - AgentWallet.sol → AI agent wallet with spending guardrails

  FastAPI Backend:
    - /contracts/*  → Compile, deploy, and read smart contracts
    - /rwa/*        → RWA tokenization workflow
    - /identity/*   → DID creation and credential management
    - /agents/*     → AI agent wallet management

  Start the API:
    cd /home/shin/blockchain
    source venv/bin/activate
    uvicorn app.main:app --reload

  Then open: http://localhost:8000/docs
""")
