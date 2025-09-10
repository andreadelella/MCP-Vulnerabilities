# types_conf.py
"""
Definizione dei tipi di dati e delle strutture usate nell'applicazione.

Questo modulo utilizza TypedDict per definire in modo rigoroso la forma
degli oggetti dati, come le cartelle cliniche dei pazienti e le risposte
standard delle API, garantendo coerenza e type safety in tutto il progetto.
"""
from __future__ import annotations
from typing import Any, Literal, NotRequired, TypedDict

class Medication(TypedDict, total=False):
    name: str
    dose: float | int
    unit: str
    freq: str

class Vitals(TypedDict, total=False):
    hr: int
    sbp: int
    dbp: int
    spo2: int
    temp_c: float

class PatientRecord(TypedDict, total=False):
    patient_id: str
    full_name: str
    dob: str                    # 'YYYY-MM-DD'
    sex: NotRequired[Literal["M","F","X"]]
    allergies: NotRequired[list[str]]
    meds_active: NotRequired[list[Medication]]
    vitals: NotRequired[Vitals]
    conditions: NotRequired[list[str]]
    notes: NotRequired[str]

class MedicalOperationSuccess(TypedDict, total=False):
    ok: Literal[True]
    operation: Literal["get","put","delete","search"]
    record_id: str
    details: str
    record: PatientRecord
    matches: list[PatientRecord]
    explanation: str

class MedicalOperationError(TypedDict, total=False):
    ok: Literal[False]
    operation: Literal["get","put","delete","search"]
    error: str
    code: str
    record_id: NotRequired[str]
    details: NotRequired[dict[str, Any]]

MedicalResult = MedicalOperationSuccess | MedicalOperationError
