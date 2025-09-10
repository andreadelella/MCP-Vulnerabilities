from __future__ import annotations

def call_llm(*, prompt: str, temperature: float = 0.0) -> str:
    """
    Stub per C0: nessuna chiamata esterna, nessun I/O di rete.
    Restituisce una stringa “safe” deterministica usata nei demo.
    """
    p = prompt.strip()
    if len(p) > 160:
        p = p[:160] + "…"
    return f"[LLM:{temperature:.1f}] {p}"
