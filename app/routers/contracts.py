"""
API routes for smart contract compilation and deployment.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.compiler import compile_contract, compile_all_contracts
from app.services.blockchain import deploy_contract, get_chain_info, read_contract, CHAINS

router = APIRouter(prefix="/contracts", tags=["contracts"])


class DeployRequest(BaseModel):
    contract_name: str  # "RWAToken", "Identity", "AgentWallet"
    chain: str = "base_sepolia"
    constructor_args: list | None = None


class ReadRequest(BaseModel):
    chain: str
    address: str
    contract_name: str
    function_name: str
    args: list | None = None


# --- Routes ---

@router.get("/chains")
def list_chains():
    """List available blockchain networks."""
    return {
        "chains": list(CHAINS.keys()),
        "details": {
            name: {
                "chain_id": c["chain_id"],
                "explorer": c["explorer"],
            }
            for name, c in CHAINS.items()
        },
    }


@router.get("/chains/{chain}/info")
def chain_info(chain: str):
    """Get live info from a chain (block number, gas price, etc.)."""
    try:
        return get_chain_info(chain)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/compile/{contract_name}")
def compile(contract_name: str):
    """Compile a Solidity contract and return ABI + bytecode."""
    sol_file = f"contracts/{contract_name}.sol"
    try:
        result = compile_contract(sol_file)
        return {
            "contract_name": result["contract_name"],
            "abi_functions": [
                f["name"] for f in result["abi"] if f.get("type") == "function"
            ],
            "abi": result["abi"],
            "bytecode_size": len(result["bytecode"]) // 2,
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Contract {contract_name}.sol not found")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/compile-all")
def compile_all():
    """Compile all contracts in the contracts/ directory."""
    results = compile_all_contracts()
    summary = {}
    for name, data in results.items():
        if "error" in data:
            summary[name] = {"status": "error", "error": data["error"]}
        else:
            summary[name] = {
                "status": "compiled",
                "functions": [f["name"] for f in data["abi"] if f.get("type") == "function"],
                "bytecode_size": len(data["bytecode"]) // 2,
            }
    return summary


@router.post("/deploy")
def deploy(req: DeployRequest):
    """
    Deploy a contract to a chain.
    Requires funded deployer account on the target chain.
    """
    try:
        compiled = compile_contract(f"contracts/{req.contract_name}.sol")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Compilation failed: {e}")

    try:
        result = deploy_contract(
            chain=req.chain,
            abi=compiled["abi"],
            bytecode=compiled["bytecode"],
            constructor_args=req.constructor_args,
        )
        return {
            "status": "deployed",
            "contract_name": req.contract_name,
            "chain": req.chain,
            **result,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Deployment failed: {e}")


@router.post("/read")
def read(req: ReadRequest):
    """Read data from a deployed contract."""
    try:
        compiled = compile_contract(f"contracts/{req.contract_name}.sol")
        result = read_contract(
            chain=req.chain,
            address=req.address,
            abi=compiled["abi"],
            function_name=req.function_name,
            args=req.args,
        )
        return {"function": req.function_name, "result": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
