"""
api_asistente.py — POST /api/asistente: buscador de trámites y derechos con fuentes.

Es POST para que las preguntas (pueden hablar de salud) no queden en los registros de acceso.
"""
from fastapi import APIRouter
from pydantic import BaseModel, Field

from scripts.asistente.buscador import buscar

router = APIRouter(prefix="/api/asistente", tags=["asistente"])


class Consulta(BaseModel):
    pregunta: str = Field(..., min_length=3, max_length=200)


@router.post("")
def consultar(c: Consulta):
    """Fragmentos publicados que coinciden con la pregunta. No redacta respuestas."""
    return buscar(c.pregunta)
