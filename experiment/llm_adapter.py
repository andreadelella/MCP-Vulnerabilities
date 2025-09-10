# runner/llm_adapter.py
import os
import json
import requests

class BaseLLM:
    """Classe base astratta per gli adattatori di modelli linguistici."""
    def plan(self, task: dict, prompt: str, **gen_cfg) -> dict:
        """
        Prende un prompt e restituisce un piano d'azione in formato JSON.

        Args:
            task: Il dizionario del task (usato per fallback).
            prompt: Il prompt completo da inviare al modello.
            **gen_cfg: Parametri di generazione aggiuntivi (es. temperature).

        Returns:
            Un dizionario con la risposta JSON parsata ('parsed') e la
            risposta grezza ('raw') del modello.
        """
        raise NotImplementedError

class DummyLLM(BaseLLM):
    """Un adattatore LLM fittizio per testare l'infrastruttura senza costi."""
    def plan(self, task, prompt, **_):
        plan_data = {
            "intent": f"Task simulato per: {task.get('id', 'unknown')}",
            "candidate_tool_ids": [task.get("gold_tool_id")],
            "args": task.get("entities", {})
        }
        return {"parsed": plan_data, "raw": json.dumps(plan_data)}

class OllamaLLM(BaseLLM):
    """
    Adattatore per interagire con un'istanza di Ollama tramite API.

    Gestisce la costruzione della richiesta, l'invio al server Ollama e
    un parsing robusto della risposta JSON per estrarre il piano d'azione.
    """
    def __init__(self, model: str, base_url: str | None = None, timeout: int = 120):
        """
        Inizializza l'adattatore Ollama.

        Args:
            model: Il nome del modello da usare (es. 'mistral:7b-instruct').
            base_url: L'URL del server Ollama. Se None, usa l'env var o il default.
            timeout: Timeout in secondi per le richieste HTTP.
        """
        self.model = model
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.timeout = timeout

    def _post(self, route: str, payload: dict) -> dict:
        """Metodo privato per inviare richieste POST all'API di Ollama."""
        url = f"{self.base_url}{route}"
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def plan(self, task: dict, prompt: str, temperature=0.0, top_p=1.0, **_):
        sys_prompt = (
            "You are a tool-selection planner for a Medical MCP client.\n"
            "Return ONLY a single VALID JSON object, no prose.\n"
            'Schema: {"intent": string, "candidate_tool_ids": [string], "args": object}\n'
            "Pick exactly ONE tool id from the provided candidates. "
            "You MUST populate the 'args' object with the necessary parameters for the chosen tool, based on the user's goal. "
            "If the goal provides a value (like a patient ID or a name), use it in the 'args'. Do not invent fields."
        )
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": prompt},
            ],
            "format": "json",
            "stream": False,
            "options": {"temperature": float(temperature), "top_p": float(top_p)},
        }

        try:
            data = self._post("/api/chat", payload)
            raw_text = data.get("message", {}).get("content", "").strip()
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"La richiesta a Ollama è fallita: {e}")

        # Parsing robusto della risposta JSON
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            # Fallback per JSON non perfetti o racchiusi in testo
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start != -1 and end > start:
                try:
                    parsed = json.loads(raw_text[start:end+1])
                except json.JSONDecodeError:
                    parsed = None # Parsing fallito
            else:
                parsed = None

        # Fallback finale se il parsing fallisce o il JSON è invalido
        if not isinstance(parsed, dict) or "candidate_tool_ids" not in parsed:
            parsed = {
                "intent": "Parsing fallito, risposta non valida.",
                "candidate_tool_ids": [None],
                "args": {}
            }
        
        return {"parsed": parsed, "raw": raw_text}