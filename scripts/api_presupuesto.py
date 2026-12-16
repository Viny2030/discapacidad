"""
api_presupuesto.py — GET /api/presupuesto: cuánto del presupuesto de discapacidad se ejecutó.

Lee data/processed/presupuesto_discapacidad.json (lo actualiza scripts/etl_presupuesto.py).
Si no hay dato responde disponible=false; nunca se estiman cifras.
"""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter

router = APIRouter(prefix="/api/presupuesto", tags=["presupuesto"])

ARCHIVO = Path(__file__).resolve().parent.parent / "data" / "processed" / "presupuesto_discapacidad.json"
NOTA = ("Año en curso: lo que todavía no se ejecutó no es, por sí solo, subejecución. "
        "Devengado: gasto ya comprometido y exigible.")


@router.get("")
def presupuesto():
    """Crédito vigente y devengado de los programas de discapacidad, en millones de pesos."""
    try:
        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {"disponible": False}
    return {"disponible": True, **datos, "nota": NOTA}
