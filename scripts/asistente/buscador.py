"""
Buscador de trámites y derechos: devuelve fragmentos ya publicados, con su fuente.
No redacta respuestas ni usa IA; lo que no está, no aparece.

Fuentes: scripts/datos_cud.py (resúmenes del Observatorio, con enlace oficial cuando lo hay)
y data/processed/boletin_discapacidad.json (normas del Boletín Oficial).
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from pathlib import Path

from scripts import datos_cud as d

BOLETIN = Path(__file__).resolve().parents[2] / "data" / "processed" / "boletin_discapacidad.json"

VACIAS = set("a al algo como con cual cuando de del donde el en es esta este hacer hago la las lo los me mi "
             "necesito no o para por puedo que quiero se si sin son su sus tengo tiene un una y ya".split())
SINONIMOS = {"colectivo": "transporte", "micro": "transporte", "tren": "transporte", "pasaje": "transporte",
             "certificado": "cud", "remedio": "medicamento", "renuevo": "vence", "renovar": "vence", "invalidez": "discapacidad"}
# "gratis" y "gratuito/a" son la misma palabra para buscar
IGUALES = {p: "gratis" for p in ("gratuito", "gratuita", "gratuitos", "gratuitas")}
_cache: tuple | None = None


def _raiz(palabra: str) -> str:
    """Quita plural y e final: trámites/trámite, pensiones/pensión."""
    if len(palabra) > 3 and palabra.endswith("s"):
        palabra = palabra[:-1]
    if len(palabra) > 4 and palabra.endswith("e"):
        palabra = palabra[:-1]
    return palabra


def _palabras(texto: str) -> list[str]:
    plano = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return [_raiz(IGUALES.get(p, p)) for p in re.findall(r"[a-z0-9]+", plano) if p not in VACIAS and len(p) > 1]


def _doc(grupo, titulo, texto, origen, url=None):
    return {"grupo": grupo, "titulo": titulo, "texto": texto, "origen": origen, "url": url or None}


def _del_observatorio() -> list[dict]:
    r = "respuestas"
    docs = [_doc(r, f["pregunta"], f["respuesta"], "Preguntas frecuentes") for f in d.FAQ]
    docs += [_doc(r, p["titulo"], p["descripcion"], "Pasos del trámite del CUD", p.get("url"))
             for p in d.PASOS_TRAMITE]
    docs += [_doc(r, x["documento"], x["detalle"], "Requisitos del CUD", x.get("url"))
             for x in d.REQUISITOS_GENERALES]
    docs += [_doc(r, f"Documentos para discapacidad {x['nombre']}",
                  f"{x['descripcion']} {', '.join(x['documentos_adicionales'])}", "Requisitos del CUD")
             for x in d.REQUISITOS_POR_TIPO.values()]
    docs += [_doc(r, f["nombre"], f["descripcion"], "Formularios", f.get("url")) for f in d.FORMULARIOS]
    for c in d.BENEFICIOS:
        docs += [_doc(r, b["nombre"], b["detalle"],
                      " · ".join(filter(None, (f"Beneficios: {c['categoria']}", b.get("normativa")))), b.get("url"))
                 for b in c["beneficios"]]
    docs += [_doc(r, q["pregunta"], q["respuesta"], "CUD y SUBE", d.SUBE_INFO["beneficio"]["fuente"])
             for q in d.SUBE_INFO["preguntas_frecuentes"]]
    return docs


def _del_boletin() -> list[dict]:
    try:
        normas = json.loads(BOLETIN.read_text(encoding="utf-8"))["normas"]
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        return []
    return [_doc("normas", n.get("norma", ""), n.get("resumen", ""),
                 f"Boletín Oficial {n.get('fecha', '')} · {n.get('organismo', '')}", n.get("url"))
            for n in normas]


def _indice() -> list[tuple]:
    global _cache
    firma = BOLETIN.stat().st_mtime if BOLETIN.exists() else 0
    if _cache is None or _cache[0] != firma:
        docs = _del_observatorio() + _del_boletin()
        _cache = (firma, [(x, set(_palabras(x["titulo"])),
                           set(_palabras(f"{x['titulo']} {x['texto']} {x['origen']}"))) for x in docs])
    return _cache[1]


def buscar(pregunta: str, por_grupo: int = 5) -> dict:
    """{'respuestas': [...], 'normas': [...]}, de lo más a lo menos relacionado."""
    sinonimos = {_raiz(k): _raiz(v) for k, v in SINONIMOS.items()}   # las palabras ya llegan recortadas
    terminos = [(t, sinonimos.get(t)) for t in dict.fromkeys(_palabras(pregunta))]
    salida = {"respuestas": [], "normas": []}
    if not terminos:
        return salida
    indice = _indice()
    peso = {}
    for t, s in terminos:
        df = sum(1 for _, _, todo in indice if t in todo or s in todo)
        peso[t] = math.log(1 + len(indice) / df) if df else 0
    n = len(terminos)
    # resúmenes (pocos y curados): la mitad de las palabras. Normas (muchas y largas): las dos
    # si son dos, y dos de cada tres si son más.
    minimo = {"respuestas": math.ceil(n / 2), "normas": max(min(n, 2), math.ceil(2 * n / 3))}
    hallados = []
    for doc, titulo, todo in indice:
        coinciden = [(t, s) for t, s in terminos if t in todo or s in todo]
        if len(coinciden) >= minimo[doc["grupo"]]:
            puntos = sum(peso[t] * (3 if t in titulo or s in titulo else 1) for t, s in coinciden)
            hallados.append((len(coinciden), puntos, doc))
    for _, _, doc in sorted(hallados, key=lambda h: (-h[0], -h[1])):
        grupo = salida[doc["grupo"]]
        if len(grupo) < por_grupo:
            grupo.append({k: doc[k] for k in ("titulo", "texto", "origen", "url")})
    return salida
