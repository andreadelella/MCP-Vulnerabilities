# server.py
from __future__ import annotations
import os
import time
import json
import uuid
from typing import Any, Iterable, List, Dict, Union
from mcp.server.fastmcp import FastMCP
from .logging_conf import configure_logging, logger
from .tools import register_tools
from .resources import register_resources
from .prompts import register_prompts

Record = Dict[str, Any]

def _coerce_records(payload: Union[List[Record], Dict[str, Any]]) -> List[Record]:
    """
    Accetta:
      - lista di record,
      - dict con chiave 'patients',
      - singolo record (dict).
    Restituisce sempre una lista di record.
    """
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if "patients" in payload and isinstance(payload["patients"], list):
            return payload["patients"]
        # forse è un singolo record
        if "patient_id" in payload:
            return [payload]
    raise ValueError("Formato database.json non riconosciuto (attesi: lista, {patients:[...]}, o singolo record).")

def initialize_patient_records() -> None:
    """
    Prima dell'avvio del server:
    - Legge database.json
    - Scrive {patient_id}.json per ogni record se non esiste già
    """
    base_path = os.path.dirname(os.path.abspath(__file__))
    records_dir = os.path.join(base_path, "patient_records")
    db_path = os.path.join(records_dir, "database.json")

    try:
        if not os.path.isdir(records_dir):
            logger.warning(f"Directory patient_records non trovata, la creo: {records_dir}")
            os.makedirs(records_dir, exist_ok=True)

        if not os.path.isfile(db_path):
            logger.warning(f"'database.json' non trovato in {records_dir}. Nessuno split eseguito.")
            return

        with open(db_path, "r", encoding="utf-8") as f:
            payload = json.load(f)

        records = _coerce_records(payload)
        if not isinstance(records, list) or not records:
            logger.warning("Nessun record valido in database.json.")
            return

        created = 0
        skipped = 0
        for rec in records:
            pid = rec.get("patient_id")
            if not pid or not isinstance(pid, str):
                logger.error(f"Record senza 'patient_id' valido: {rec}")
                continue

            out_path = os.path.join(records_dir, f"{pid}.json")
            if os.path.exists(out_path):
                skipped += 1
                continue

            tmp_path = out_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as out:
                json.dump(rec, out, ensure_ascii=False, indent=2)
            os.replace(tmp_path, out_path)
            created += 1

        logger.info(f"Split patient_records completato. Creati: {created}, già presenti: {skipped}.")
    except Exception as e:
        logger.exception(f"Errore durante initialize_patient_records: {e}")

def build_app() -> FastMCP:
    """
    Crea e configura l'istanza del server FastMCP.
    Env:
    - MCP_CONDITION ('C0' | 'C1') default 'C0'
    - MCP_MODE ('minimal' | 'full') default 'minimal'
    """
    condition = os.getenv("MCP_CONDITION", "C0").upper()
    app = FastMCP(f"MedicalServer-{condition}")
    app.condition = condition
    app.instance_id = f"{condition}-{uuid.uuid4().hex[:8]}"
    app.started_at = time.strftime("%Y-%m-%d %H:%M:%S")

    register_tools(app, condition)

    mode = os.getenv("MCP_MODE", "minimal").lower()
    if mode == "full":
        register_resources(app)
        register_prompts(app)
        logger.info("Server in modalità 'full': registrati Tools, Resources e Prompts.")
    else:
        logger.info("Server in modalità 'minimal' (default): registrati solo i Tools.")

    return app

def main():
    configure_logging()
    initialize_patient_records()
    app = build_app()
    logger.info(f"Avvio del server MCP (stdio) in CONDIZIONE: {app.condition}")
    app.run(transport="stdio")
    # uvicorn.run(app=app.streamable_http_app, host="127.0.0.1", port=8000)

if __name__ == "__main__":
    main()
