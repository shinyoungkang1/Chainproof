"""
Solidity compiler service using py-solc-x.
Compiles .sol files and returns ABI + bytecode for deployment.
"""
import json
from pathlib import Path
from solcx import compile_standard, install_solc

SOLC_VERSION = "0.8.20"


def ensure_solc():
    """Install the Solidity compiler if not present."""
    try:
        install_solc(SOLC_VERSION)
    except Exception:
        pass  # Already installed


def compile_contract(sol_file: str) -> dict:
    """
    Compile a Solidity contract file.
    Returns {"abi": [...], "bytecode": "0x...", "contract_name": "..."}
    """
    ensure_solc()

    source_path = Path(sol_file)
    source_code = source_path.read_text()
    contract_name = source_path.stem

    compiled = compile_standard(
        {
            "language": "Solidity",
            "sources": {
                source_path.name: {"content": source_code}
            },
            "settings": {
                "outputSelection": {
                    "*": {
                        "*": ["abi", "evm.bytecode"]
                    }
                },
                "optimizer": {"enabled": True, "runs": 200},
            },
        },
        solc_version=SOLC_VERSION,
    )

    contract_data = compiled["contracts"][source_path.name][contract_name]
    abi = contract_data["abi"]
    bytecode = contract_data["evm"]["bytecode"]["object"]

    return {
        "contract_name": contract_name,
        "abi": abi,
        "bytecode": f"0x{bytecode}",
    }


def compile_all_contracts(contracts_dir: str = "contracts") -> dict[str, dict]:
    """Compile all .sol files in a directory."""
    results = {}
    for sol_file in Path(contracts_dir).glob("*.sol"):
        try:
            results[sol_file.stem] = compile_contract(str(sol_file))
        except Exception as e:
            results[sol_file.stem] = {"error": str(e)}
    return results
