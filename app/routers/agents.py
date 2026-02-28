"""
AI Agent + Blockchain routes.
Demonstrates why AI agents need blockchain technology.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from web3 import Web3

router = APIRouter(prefix="/agents", tags=["ai-agents"])


class AgentWalletConfig(BaseModel):
    """Configure an AI agent's on-chain wallet."""
    agent_label: str        # e.g., "research-agent", "trading-agent"
    daily_limit_eth: float  # Max ETH the agent can spend per day
    allowed_actions: list[str] = []  # What the agent is permitted to do


# In-memory agent registry
_agents: dict[str, dict] = {}


@router.post("/create-agent-wallet")
def create_agent_wallet(config: AgentWalletConfig):
    """
    Create a wallet configuration for an AI agent.

    The AgentWallet smart contract enforces:
    - Daily spending limits (agent can't drain the wallet)
    - Allowlisted targets (agent can only interact with approved contracts)
    - Allowlisted functions (agent can only call specific functions)
    - Full audit trail (every action is logged on-chain)
    """
    from eth_account import Account
    agent_account = Account.create()

    _agents[config.agent_label] = {
        "label": config.agent_label,
        "agent_address": agent_account.address,
        "daily_limit_eth": config.daily_limit_eth,
        "daily_limit_wei": Web3.to_wei(config.daily_limit_eth, "ether"),
        "allowed_actions": config.allowed_actions,
        "transactions": [],
    }

    return {
        "agent_label": config.agent_label,
        "agent_address": agent_account.address,
        "daily_limit_eth": config.daily_limit_eth,
        "deploy_wallet": {
            "contract_name": "AgentWallet",
            "constructor_args": [
                agent_account.address,
                Web3.to_wei(config.daily_limit_eth, "ether"),
            ],
            "note": "Deploy this contract, then fund it with ETH for the agent to use.",
        },
        "guardrails": (
            "The smart contract enforces spending limits and allowed actions. "
            "The AI agent holds a private key but the CONTRACT controls what "
            "that key can actually do. Trustless guardrails."
        ),
    }


@router.get("/agents")
def list_agents():
    """List all configured AI agent wallets."""
    return {"agents": list(_agents.values())}


@router.get("/explainer")
def agents_explainer():
    """
    WHY DO AI AGENTS NEED BLOCKCHAIN?
    The comprehensive explanation.
    """
    return {
        "core_thesis": (
            "AI agents need to ACT autonomously in the world - pay for things, "
            "get paid, prove identity, make commitments. Traditional finance "
            "requires human intermediaries for all of this. Blockchain removes "
            "the intermediary, enabling truly autonomous AI agents."
        ),
        "five_reasons": {
            "1_autonomous_payments": {
                "problem": (
                    "An AI agent needs to pay for an API call, buy compute time, "
                    "or purchase data. It can't open a bank account or get a credit card."
                ),
                "blockchain_solution": (
                    "The agent holds a crypto wallet. It can send payments instantly, "
                    "globally, 24/7, without a bank. The AgentWallet contract adds "
                    "guardrails (spending limits, allowed targets) so the agent "
                    "can't go rogue."
                ),
                "example": "Agent pays 0.001 ETH to call another agent's API on Base",
            },
            "2_verifiable_identity_and_reputation": {
                "problem": (
                    "How do you trust an AI agent? Anyone can claim their bot is "
                    "'reliable' or 'accurate'. There's no accountability."
                ),
                "blockchain_solution": (
                    "The agent's on-chain history IS its reputation. Every transaction, "
                    "every fulfilled commitment, every service delivered is recorded. "
                    "Reputation is earned, not claimed. Think Uber driver ratings, "
                    "but for AI agents, and impossible to fake."
                ),
                "example": "Agent has 500 successful API calls on-chain, 0 failures → trustworthy",
            },
            "3_composable_agent_to_agent_economy": {
                "problem": (
                    "Agent A needs research data. Agent B has it. How do they transact? "
                    "Today: complex API integrations, billing systems, contracts."
                ),
                "blockchain_solution": (
                    "Agent A calls Agent B's smart contract, pays in the same transaction, "
                    "receives data. All atomic - if any step fails, nothing happens. "
                    "No invoices, no accounts receivable, no disputes."
                ),
                "example": (
                    "Research agent pays data agent 0.01 ETH → receives dataset → "
                    "uses it to answer user query. All in one transaction."
                ),
            },
            "4_trustless_commitments": {
                "problem": (
                    "Agent promises to deliver a service. How do you guarantee it "
                    "follows through? What if it takes payment and disappears?"
                ),
                "blockchain_solution": (
                    "Escrow smart contracts. Payment is locked in the contract. "
                    "Released to the agent only when the service is verified as delivered. "
                    "If not delivered, funds return to the buyer. No trust needed."
                ),
                "example": "User deposits 1 ETH in escrow → agent completes task → oracle verifies → agent gets paid",
            },
            "5_decentralized_governance": {
                "problem": (
                    "Who controls the AI agent? Who decides its parameters? "
                    "What if the operator is malicious?"
                ),
                "blockchain_solution": (
                    "DAO governance. Token holders vote on agent parameters, spending "
                    "limits, and allowed actions. The agent's behavior is governed by "
                    "code (smart contracts), not by trusting an operator."
                ),
                "example": "Token holders vote to increase agent's daily budget from 0.1 to 0.5 ETH",
            },
        },
        "why_not_just_traditional_apis": {
            "apis_require_accounts": "AI agents can't open bank accounts or sign ToS",
            "apis_are_siloed": "Each platform has its own auth, billing, rules",
            "apis_require_trust": "You trust the API provider won't cheat/censor",
            "apis_are_reversible": "Chargebacks, frozen accounts, deplatforming",
            "blockchain_is_neutral": "Permissionless, censorship-resistant, always-on",
        },
        "real_projects_2024_2025": [
            {
                "name": "Virtuals Protocol",
                "chain": "Base",
                "what": "AI agent launchpad - agents with on-chain wallets and revenue sharing",
            },
            {
                "name": "Autonolas (OLAS)",
                "chain": "Ethereum/Gnosis",
                "what": "Framework for autonomous AI agent services with on-chain coordination",
            },
            {
                "name": "Fetch.ai (FET)",
                "chain": "Cosmos/Ethereum",
                "what": "Decentralized agent economy - agents discover and transact with each other",
            },
            {
                "name": "NEAR AI",
                "chain": "NEAR",
                "what": "AI agents with on-chain identity and payment rails",
            },
            {
                "name": "Coinbase AgentKit",
                "chain": "Base",
                "what": "SDK for building AI agents that can transact on Base",
            },
        ],
        "l1_vs_l2_for_agents": {
            "ethereum_l1": {
                "pros": "Maximum security, largest ecosystem, most liquidity",
                "cons": "Expensive ($5-50 per tx), slow (12s blocks)",
                "best_for": "High-value settlements, governance votes",
            },
            "base_l2": {
                "pros": "Cheap ($0.001-0.01 per tx), fast (2s blocks), Coinbase ecosystem",
                "cons": "Less decentralized than L1, newer ecosystem",
                "best_for": "Agent micro-transactions, frequent interactions, AI agent economy",
            },
            "arbitrum_l2": {
                "pros": "Cheap, fast, largest L2 DeFi ecosystem, Stylus (Rust contracts)",
                "cons": "Sequencer centralization risk",
                "best_for": "DeFi agent strategies, complex contract interactions",
            },
            "recommendation": (
                "Use Base or Arbitrum for agent-to-agent transactions (cheap + fast). "
                "Settle high-value outcomes on Ethereum L1. This mirrors how Visa "
                "processes millions of transactions but settles with banks daily."
            ),
        },
    }
