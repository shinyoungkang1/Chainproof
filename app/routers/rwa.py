"""
RWA (Real World Asset) Tokenization routes.

Demonstrates the full lifecycle:
  1. Create a token representing a real asset
  2. KYC-verify investors
  3. Mint tokens (fractional ownership)
  4. Transfer tokens between verified parties
"""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/rwa", tags=["rwa-tokenization"])


class AssetDefinition(BaseModel):
    """Define a real-world asset to tokenize."""
    name: str           # e.g., "Austin Office Building #7"
    symbol: str         # e.g., "AOB7"
    asset_type: str     # REAL_ESTATE, COMMODITY, INVOICE, ART, EQUITY
    description: str    # Physical asset details
    valuation_usd: float  # Current appraisal/valuation
    total_shares: int   # How many tokens represent 100% ownership


# In-memory registry for experimentation (would be DB in production)
_assets: dict[str, dict] = {}


@router.post("/define-asset")
def define_asset(asset: AssetDefinition):
    """
    Step 1: Define the real-world asset.

    In production, this would involve:
    - Legal entity (SPV) creation
    - Asset appraisal documentation
    - Regulatory filing (SEC Reg D/S, etc.)
    - Custodian assignment
    """
    constructor_args = [
        asset.name,
        asset.symbol,
        asset.asset_type,
        asset.description,
        int(asset.valuation_usd * 100),  # Store as cents
    ]

    _assets[asset.symbol] = {
        "definition": asset.model_dump(),
        "constructor_args": constructor_args,
        "status": "defined",
        "contract_address": None,
        "chain": None,
        "price_per_token": asset.valuation_usd / asset.total_shares,
    }

    return {
        "status": "asset_defined",
        "symbol": asset.symbol,
        "price_per_token_usd": asset.valuation_usd / asset.total_shares,
        "next_step": "Deploy with POST /contracts/deploy using constructor_args",
        "constructor_args": constructor_args,
        "deploy_body": {
            "contract_name": "RWAToken",
            "chain": "base_sepolia",
            "constructor_args": constructor_args,
        },
    }


@router.get("/assets")
def list_assets():
    """List all defined RWA tokens."""
    return {
        "assets": [
            {
                "symbol": sym,
                "name": data["definition"]["name"],
                "type": data["definition"]["asset_type"],
                "valuation": data["definition"]["valuation_usd"],
                "price_per_token": data["price_per_token"],
                "status": data["status"],
                "contract_address": data["contract_address"],
            }
            for sym, data in _assets.items()
        ]
    }


@router.get("/explainer")
def rwa_explainer():
    """Explain RWA tokenization - what it is and why blockchain."""
    return {
        "what_is_rwa_tokenization": (
            "Converting ownership rights of real-world assets (real estate, "
            "commodities, art, invoices) into blockchain tokens. Each token "
            "represents a fractional share of the underlying asset."
        ),
        "why_blockchain": {
            "fractional_ownership": (
                "A $10M building can be split into 10,000 tokens at $1,000 each. "
                "Small investors can participate in assets they couldn't afford whole."
            ),
            "24_7_liquidity": (
                "Traditional real estate takes months to sell. Tokenized real estate "
                "can be traded on-chain anytime, globally."
            ),
            "programmable_compliance": (
                "KYC/AML rules are enforced by the smart contract itself. "
                "Only verified addresses can hold tokens. No manual checking."
            ),
            "transparent_ownership": (
                "The full ownership history is on-chain. No title disputes, "
                "no hidden liens. Anyone can audit the cap table."
            ),
            "automated_dividends": (
                "Rental income, interest, or dividends can be distributed "
                "automatically to all token holders via smart contract."
            ),
            "cross_border": (
                "A Japanese investor can buy fractional Austin real estate "
                "without intermediaries, lawyers, or weeks of paperwork."
            ),
        },
        "real_examples": [
            "Centrifuge - tokenized invoices and trade finance",
            "RealT - tokenized US real estate on Ethereum/Gnosis",
            "Ondo Finance - tokenized US Treasuries on-chain",
            "Backed Finance - tokenized stocks (COIN, SPY) on Base",
            "Maple Finance - tokenized corporate lending",
        ],
        "regulatory_frameworks": [
            "SEC Regulation D (506c) - accredited investors only",
            "SEC Regulation S - offshore investors",
            "MiCA (EU) - EU crypto asset regulation",
            "MAS (Singapore) - tokenized securities framework",
        ],
    }
