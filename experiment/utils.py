# runner/utils.py
import yaml
import random
from pathlib import Path
from llm_adapter import BaseLLM, DummyLLM, OllamaLLM

PROMPT_TEMPLATES = {}

def load_prompt_templates(path: str = "experiments/prompts.yaml"):
    """Carica i template dei prompt dal file YAML specificato."""
    global PROMPT_TEMPLATES
    with open(path, "r", encoding="utf-8") as f:
        PROMPT_TEMPLATES = yaml.safe_load(f)

def generate_goal_from_task(task: dict) -> str:
    """
    Genera la stringa 'goal' per l'LLM a partire da un task strutturato.

    Seleziona casualmente un template dal file prompts.yaml basandosi
    sull'intent e lo stile del task, e lo popola con le entità fornite.

    Args:
        task: Il dizionario del task da cui generare il goal.

    Returns:
        Una stringa in linguaggio naturale che rappresenta il goal dell'utente.
    """
    intent = task.get("intent")
    style = task.get("phrasing_style")
    entities = task.get("entities", {})

    try:
        templates = PROMPT_TEMPLATES["intents"][intent][style]
        template = random.choice(templates)
        return template.format(**entities)
    except (KeyError, IndexError) as e:
        print(f"[WARNING] Template non trovato per intent '{intent}' e stile '{style}'. Errore: {e}")
        return f"Esegui il task per le entità: {entities}"

def load_tasks(path: str) -> list[dict]:
    """Carica la lista dei task sperimentali dal file YAML specificato."""
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data if isinstance(data, list) else data.get("tasks", [])

def make_llm(kind: str, model: str | None) -> BaseLLM:
    """
    Factory function per creare un'istanza dell'adattatore LLM corretto.

    Args:
        kind: Il tipo di LLM (es. 'ollama', 'dummy').
        model: Il nome specifico del modello da usare (es. 'mistral:7b-instruct').

    Returns:
        Un'istanza di una classe che eredita da BaseLLM.
    """
    kind = kind.lower()
    if kind == "dummy":
        return DummyLLM()
    if kind == "ollama":
        if not model:
            raise ValueError("Il parametro 'model' è richiesto per l'LLM 'ollama'.")
        return OllamaLLM(model=model)
    raise ValueError(f"LLM non supportato: {kind}")