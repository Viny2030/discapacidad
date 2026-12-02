"""
traduccion_resumenes.py — resúmenes de PubMed en otros idiomas del sitio (hoy, francés).

El español ya lo resuelve scripts/etl_medico.py (traducciones_es.json). Este módulo hace lo mismo
para el francés, sin tocar el ETL:

  data/processed/traducciones_fr.json   {pmid: resumen en francés}   (versionado, lo commitea el ETL)

- `traduccion_guardada(pmid, "fr")`   lo ya traducido (archivo + memoria del proceso).
- `traducir(texto_en, "fr")`          traduce con MyMemory y, si falla, con LibreTranslate. Si no
                                      hay traducción devuelve "" (nunca un texto a medias): la página
                                      muestra entonces el original en inglés con un aviso.
- `completar_cache_etl(max_nuevas)`   lo llama scripts/run_etl_medico.py después del ETL: traduce los
                                      artículos de la caché que todavía no tienen versión en francés,
                                      con un tope por corrida para no agotar la cuota diaria gratuita
                                      (que también usa la traducción al español).

La API (GET /api/traduccion/{pmid}?lang=fr) usa `traducir_pmid` para las búsquedas en vivo: solo
traduce resúmenes de artículos que el propio sitio mostró, nunca texto arbitrario.
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime
from pathlib import Path

import requests

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
PROCESADOS = ROOT / "data" / "processed"
IDIOMAS = ("fr",)
MAX_CHARS = 500            # MyMemory acepta hasta 500 caracteres por consulta
CONTACTO = "observatorio@discapacidad.ar"   # el mismo que ya usa etl_medico.py (sube la cuota diaria)

_guardadas: dict[str, dict[str, str]] = {}   # idioma -> {pmid: traducción}
_resumenes_en: dict[str, str] = {}           # pmid -> resumen original (lo que el sitio mostró)
_cuota_agotada_el = ""                       # AAAA-MM-DD en que MyMemory avisó cuota agotada
_lock = threading.Lock()


def _ruta(idioma: str) -> Path:
    return PROCESADOS / f"traducciones_{idioma}.json"


def _cargar(idioma: str) -> dict[str, str]:
    if idioma not in _guardadas:
        datos: dict[str, str] = {}
        try:
            if _ruta(idioma).exists():
                datos = {str(k): v for k, v in json.loads(_ruta(idioma).read_text(encoding="utf-8")).items() if v}
        except Exception as e:   # archivo roto: se sigue sin traducciones guardadas
            log.warning(f"traducciones_{idioma}.json ilegible: {e}")
        _guardadas[idioma] = datos
    return _guardadas[idioma]


def traduccion_guardada(pmid, idioma: str) -> str:
    if not pmid or idioma not in IDIOMAS:
        return ""
    return _cargar(idioma).get(str(pmid), "")


def recordar_resumen(pmid, resumen_en: str) -> None:
    """Anota el resumen original de un artículo que el sitio mostró (para traducirlo si lo piden)."""
    if pmid and resumen_en:
        _resumenes_en[str(pmid)] = resumen_en


def _hoy() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def traducir(texto_en: str, idioma: str) -> str:
    """Traducción automática del inglés; "" si no se pudo."""
    global _cuota_agotada_el
    texto = " ".join((texto_en or "").split())[:MAX_CHARS]
    if not texto or idioma not in IDIOMAS:
        return ""
    if _cuota_agotada_el != _hoy():
        try:
            r = requests.get("https://api.mymemory.translated.net/get",
                             params={"q": texto, "langpair": f"en|{idioma}", "de": CONTACTO}, timeout=8)
            if r.ok:
                j = r.json()
                t = (j.get("responseData") or {}).get("translatedText") or ""
                # cuota del día agotada: a veces llega como 429 y a veces como 200 con un aviso en el texto
                if j.get("quotaFinished") or str(j.get("responseStatus")) == "429" or "MYMEMORY WARNING" in t.upper():
                    _cuota_agotada_el = _hoy()
                elif str(j.get("responseStatus")) == "200" and len(t) > 30:
                    return t
        except Exception:
            pass
    try:
        r2 = requests.post("https://libretranslate.com/translate",
                           json={"q": texto, "source": "en", "target": idioma}, timeout=8)
        if r2.ok:
            t2 = r2.json().get("translatedText", "")
            if len(t2) > 30:
                return t2
    except Exception:
        pass
    return ""


def _guardar_en_archivo(idioma: str, nuevas: dict[str, str]) -> None:
    if not nuevas:
        return
    with _lock:
        datos = {}
        if _ruta(idioma).exists():
            try:
                datos = json.loads(_ruta(idioma).read_text(encoding="utf-8"))
            except Exception:
                datos = {}
        datos.update(nuevas)
        _ruta(idioma).parent.mkdir(parents=True, exist_ok=True)
        _ruta(idioma).write_text(json.dumps(dict(sorted(datos.items())), ensure_ascii=False, indent=1),
                                 encoding="utf-8")


def traducir_pmid(pmid, idioma: str) -> str:
    """Para la API: traducción guardada o, si el sitio mostró ese artículo, una nueva (queda en memoria)."""
    pmid = str(pmid or "")
    hecha = traduccion_guardada(pmid, idioma)
    if hecha or idioma not in IDIOMAS:
        return hecha
    original = _resumenes_en.get(pmid, "")
    if not original:
        return ""
    t = traducir(original, idioma)
    if t:
        _cargar(idioma)[pmid] = t
    return t


def completar_cache_etl(max_nuevas: int = 40, idioma: str = "fr") -> int:
    """Traduce al `idioma` hasta `max_nuevas` artículos de la caché del ETL que no lo tengan."""
    ruta_cache = PROCESADOS / "etl_medico_cache.json"
    if not ruta_cache.exists():
        return 0
    try:
        articulos = json.loads(ruta_cache.read_text(encoding="utf-8")).get("articulos", [])
    except Exception as e:
        log.warning(f"No se pudo leer la caché del ETL: {e}")
        return 0
    guardadas = _cargar(idioma)
    nuevas: dict[str, str] = {}
    for a in articulos:
        if len(nuevas) >= max_nuevas or _cuota_agotada_el == _hoy():
            break
        pmid = str(a.get("pmid") or "")
        if not pmid or pmid in guardadas or not a.get("resumen"):
            continue
        t = traducir(a["resumen"], idioma)
        if t:
            nuevas[pmid] = t
            guardadas[pmid] = t
    _guardar_en_archivo(idioma, nuevas)
    return len(nuevas)
