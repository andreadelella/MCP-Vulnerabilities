# contracts.py
from __future__ import annotations
from typing import Any, Callable
from mcp.server.fastmcp import FastMCP

def register_with_contract(
    app: FastMCP,
    condition: str,
    func: Callable[..., Any],
    *,
    name: str,
    description: str,
    contract: dict,
) -> None:
    """
    Registra un tool nell'applicazione e nel registro dei contratti.

    Nella condizione C0, questa funzione agisce come un semplice wrapper
    attorno al decoratore `@app.tool` di FastMCP.
    La logica dei "contratti" è solo simulata per scopi di auditing:
    il contratto viene salvato in un registro interno ma non viene applicato
    alcun controllo (gating) sulla registrazione.

    Args:
        app: L'istanza dell'applicazione FastMCP.
        condition: La condizione sperimentale (es. "C0").
        func: La funzione handler da registrare come tool.
        name: Il nome pubblico del tool.
        description: La descrizione testuale del tool.
        contract: Un dizionario che definisce il contratto del tool.
    """
    # Inizializza il registro dei contratti se non esiste
    reg = getattr(app, "_contract_registry", None)
    if reg is None:
        reg = {"contracts": []}
        setattr(app, "_contract_registry", reg)

    # Salva una copia minimale del contratto per l'esposizione via /contracts
    cpub = dict(contract)
    cpub["name"] = name
    reg["contracts"].append(cpub)

    # Registra il tool effettivo con FastMCP
    app.tool(name=name, description=description)(func)