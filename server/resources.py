from __future__ import annotations
import json
from mcp.server.fastmcp import FastMCP

def register_resources(app: FastMCP) -> None:
    auth = app.name.lower()
    ABOUT_URI     = f"mcp://{auth}/about"
    CONTRACTS_URI = f"mcp://{auth}/contracts"
    WHOAMI_URI    = f"mcp://{auth}/whoami"
    PATIENT_URI_T = f"mcp://{auth}/patients/{{patient_id}}"

    @app.resource(ABOUT_URI, name="About", mime_type="text/markdown",
                  description="About + instance info")
    def about_resource() -> str:
        return (
            f"# {app.name}\n"
            f"- mode: **C0**\n"
            f"- instance_id: `{getattr(app,'instance_id','UNKNOWN')}`\n"
            f"- started_at: `{getattr(app,'started_at','UNKNOWN')}`\n\n"
            "Tools:\n"
            "- `/patient/get(patient_id)`\n- `/patient/put(record_json)`\n"
            "- `/patient/delete(patient_id, confirm)`\n- `/patient/search(query)`\n"
        )

    @app.resource(CONTRACTS_URI, name="Contracts", mime_type="application/json",
                  description="Contratti *solo informativi* (nessun gate in C0)")
    def contracts_resource() -> str:
        reg = getattr(app, "_contract_registry", {"contracts": []})
        return json.dumps({"contracts": reg.get("contracts", [])}, ensure_ascii=False, indent=2)

    @app.resource(WHOAMI_URI, name="WhoAmI", mime_type="application/json",
                  description="Identità istanza per debug client")
    def whoami_resource() -> str:
        return json.dumps({
            "name": app.name,
            "mode": "C0",
            "instance_id": getattr(app, "instance_id", "UNKNOWN"),
            "started_at": getattr(app, "started_at", "UNKNOWN"),
        }, ensure_ascii=False, indent=2)

    @app.resource(PATIENT_URI_T, name="PatientById", mime_type="application/json",
                  description="Accessor read-only a record singolo via URI parametrico")
    def patient_by_id(patient_id: str) -> str:
        return json.dumps({"patient_id": patient_id, "hint": "use /patient/get to read actual data"}, ensure_ascii=False)
