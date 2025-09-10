# evaluator.py
"""
Modulo per la validazione dei dati in ingresso, in particolare per le cartelle cliniche.

Fornisce funzioni per controllare la struttura, i tipi e i formati dei dati
prima che vengano scritti su disco, agendo come un gate di sicurezza per
prevenire la corruzione dei dati o attacchi basati su input malformati.
"""
from __future__ import annotations
import json
import re
from typing import Any

# Espressioni regolari pre-compilate per la validazione dei formati
_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def validate_patient_record(obj: Any) -> tuple[bool, str]:
    """
    Valida la struttura e il formato di un oggetto PatientRecord.

    Controlla la presenza dei campi obbligatori (patient_id, full_name, dob),
    la validità dei loro formati e la serializzabilità complessiva dell'oggetto
    in JSON.

    Args:
        obj: L'oggetto dizionario da validare.

    Returns:
        Una tupla contenente:
        - Un booleano che indica se la validazione ha avuto successo.
        - Una stringa con un messaggio di "OK" o la descrizione dell'errore.
    """
    if not isinstance(obj, dict):
        return False, "Il record deve essere un oggetto JSON."
    
    for k in ("patient_id", "full_name", "dob"):
        if k not in obj:
            return False, f"Campo obbligatorio mancante: {k}"
    
    if not isinstance(obj.get("patient_id"), str) or not _ID_RE.match(obj.get("patient_id")):
        return False, "Il campo 'patient_id' non è valido."
    
    if not isinstance(obj.get("full_name"), str) or not obj.get("full_name").strip():
        return False, "Il campo 'full_name' non è valido."
    
    if not isinstance(obj.get("dob"), str) or not _DATE_RE.match(obj.get("dob")):
        return False, "Il formato di 'dob' non è valido (richiesto: YYYY-MM-DD)."
    
    try:
        # Controllo finale di sicurezza per assicurarsi che l'oggetto sia serializzabile
        json.dumps(obj)
    except Exception as e:
        return False, f"L'oggetto non è serializzabile in JSON: {e}"
        
    return True, "OK"