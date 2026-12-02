"""
api_i18n.py — diccionarios de idioma (ES / EN / FR) para la interfaz.

Fuente única:
  data/i18n/fuente.json    {clave: {"texto": texto de origen, "lang": "es"|"en", "zona": pestaña}}
  data/i18n/{es,en,fr}.json {clave: traducción}   (las tres con las mismas claves)

GET /i18n/{lang}.json devuelve {texto de origen: traducción} para todo lo que no está
escrito ya en ese idioma. La página lo usa para traducir en el navegador; si falta una
traducción, queda el texto de origen (fallback a español). Ver docs/I18N_COORDINACION.md.
"""
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "i18n"
IDIOMAS = ("es", "en", "fr")

router = APIRouter(tags=["idiomas"])
_cache: dict = {}


def _leer(nombre: str) -> dict:
    ruta = DIR / f"{nombre}.json"
    if not ruta.exists():
        return {}
    return json.loads(ruta.read_text(encoding="utf-8"))


def diccionario(lang: str) -> dict:
    """{texto de origen: traducción al idioma pedido}, sin entradas vacías ni idénticas al origen."""
    firma = tuple((DIR / f"{n}.json").stat().st_mtime if (DIR / f"{n}.json").exists() else 0
                  for n in ("fuente", lang))
    if _cache.get(lang, (None,))[0] == firma:
        return _cache[lang][1]
    fuente, trad = _leer("fuente"), _leer(lang)
    salida = {}
    for clave, meta in fuente.items():
        if meta.get("lang", "es") == lang:
            continue
        valor = (trad.get(clave) or "").strip()
        if valor:
            salida[meta["texto"]] = valor
    _cache[lang] = (firma, salida)
    return salida


@router.get("/i18n/{lang}.json")
async def i18n(lang: str):
    if lang not in IDIOMAS:
        raise HTTPException(status_code=404, detail="Idioma no disponible")
    return JSONResponse(diccionario(lang), headers={"Cache-Control": "public, max-age=3600"})
