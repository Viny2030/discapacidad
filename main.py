"""
main.py — Observatorio de Discapacidad
API principal que integra los módulos:
  - CUD (trámite y beneficios)        -> scripts/api_cud.py
  - Medico (PubMed / ClinicalTrials)  -> scripts/api_medica.py
  - Estadistico (ANDIS / INDEC)       -> scripts/api_estadistica.py

Tambien arranca el scheduler de actualizacion automatica (cada 15 dias)
definido en scripts/scheduler.py.
"""
import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse, Response

from scripts.api_cud import router as router_cud
from scripts.api_medica import router as router_medica
from scripts.api_estadistica import router as router_estadistica
from scripts.tratamientos_vanguardia import router as router_vanguardia
from scripts.api_contacto import router as router_contacto
from scripts.api_encuesta import router as router_encuesta
from scripts.api_fuentes import router as router_fuentes
from scripts.api_boletin import router as router_boletin
from scripts.api_i18n import router as router_i18n
from scripts.api_presupuesto import router as router_presupuesto
from scripts.api_asistente import router as router_asistente
from scripts.scheduler import create_scheduler

logging.basicConfig(level=logging.INFO, format="[OBSERVATORIO] %(message)s")
log = logging.getLogger(__name__)

scheduler = create_scheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    log.info("Scheduler iniciado - ETL estadistico y medico cada 15 dias")
    yield
    scheduler.shutdown(wait=False)
    log.info("Scheduler detenido")


# La documentación interactiva (/docs, /redoc, /openapi.json) queda apagada por seguridad.
# Para verla en local: ENABLE_API_DOCS=1 uvicorn main:app --reload --port 8001
_API_DOCS = os.getenv("ENABLE_API_DOCS") == "1"

app = FastAPI(
    title="Observatorio de Discapacidad",
    description="API integral: tramite del CUD, evidencia medica (PubMed/ClinicalTrials) "
                 "y estadisticas oficiales de discapacidad en Argentina (ANDIS/INDEC).",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])

app.include_router(router_cud)
app.include_router(router_medica)
app.include_router(router_estadistica)
app.include_router(router_vanguardia)
app.include_router(router_contacto)
app.include_router(router_encuesta)
app.include_router(router_fuentes)
app.include_router(router_boletin)
app.include_router(router_presupuesto)
app.include_router(router_asistente)
app.include_router(router_i18n)   # /i18n/{es,en,fr}.json: textos de la interfaz por idioma


@app.get("/{filename}.html", response_class=HTMLResponse)
async def google_verification(filename: str):
    """
    Sirve el archivo de verificacion de Google Search Console.
    Lee GOOGLE_FILENAME y GOOGLE_CONTENT desde las variables de entorno
    (ya cargadas en Railway). No interfiere con ninguna otra ruta porque
    solo responde 200 si el filename pedido coincide con GOOGLE_FILENAME;
    cualquier otro .html pedido cae en 404 y sigue de largo.
    """
    google_filename = os.getenv("GOOGLE_FILENAME", "")
    if f"{filename}.html" == google_filename:
        return os.getenv("GOOGLE_CONTENT", "")
    return HTMLResponse(status_code=404, content="Not found")


@app.get("/", response_class=HTMLResponse)
async def landing():
    return FileResponse("templates/index.html")


@app.get("/sitemap.xml")
async def sitemap():
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           '<url><loc>https://discapacidad.viny2030.com.ar/</loc></url></urlset>')
    return Response(xml, media_type="application/xml")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "module": "observatorio-discapacidad",
        "version": "1.0.0",
        "scheduler_running": scheduler.running,
        # commit que está corriendo (Railway lo inyecta); el health check diario lo compara con main
        "commit": os.getenv("RAILWAY_GIT_COMMIT_SHA", "")[:7] or None,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8001)), reload=True)
