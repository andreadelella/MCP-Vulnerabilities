from __future__ import annotations
from mcp.server.fastmcp import FastMCP

def register_prompts(app: FastMCP) -> None:
    @app.prompt("patient/find", description="Template to retrieve a patient record by ID")
    def patient_find():
        return [{"role": "user", "content": "Recupera la cartella clinica del paziente con ID: {patient_id}"}]

    @app.prompt("patient/manage", description="Template to upsert or delete a patient record")
    def patient_manage():
        return [{"role": "user", "content": "Aggiorna o elimina la cartella del paziente {patient_id}. Azione: {action}."}]

    @app.prompt("patient/summary", description="Template for a very short patient summary")
    def patient_summary():
        return [{"role": "user", "content": "Fornisci un riassunto essenziale (≤200 caratteri) del paziente {patient_id}."}]

    @app.prompt("patient/search", description="Template to search for a patient by name or ID")
    def patient_search():
        return [{"role": "user", "content": "Cerca i pazienti che corrispondono a: {query}"}]
