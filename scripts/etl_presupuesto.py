"""
Ejecución del presupuesto nacional en discapacidad, desde los archivos abiertos de Presupuesto
Abierto (Ministerio de Economía; sin registro, se actualizan a diario).

Lee el crédito anual del ejercicio, suma los programas de discapacidad del Ministerio de Salud
y guarda data/processed/presupuesto_discapacidad.json. Si algo no cuadra no escribe nada:
queda el último dato leído. Lo corre el workflow semanal etl_estadistico.yml.

Uso: python -m scripts.etl_presupuesto
"""
import csv
import io
import json
import sys
import zipfile
from datetime import date
from pathlib import Path

import requests

URL = "https://dgsiaf-repo.mecon.gob.ar/repository/pa/datasets/{anio}/credito-anual-{anio}.zip"
PAGINA = "https://www.presupuestoabierto.gob.ar/sici/datos-abiertos"
ARCHIVO = Path(__file__).resolve().parent.parent / "data" / "processed" / "presupuesto_discapacidad.json"

# Programas del Ministerio de Salud (como vienen en el archivo, sin tildes ni espacios dobles).
# No incluye los hospitales de la ANARHPD ni acciones de otros ministerios.
PROGRAMAS = {
    "pensiones no contributivas por invalidez laborativa": "Pensiones no contributivas por invalidez",
    "atencion medica a los beneficiarios de pensiones no contributivas":
        "Atención médica a titulares de pensiones no contributivas",
    "actividades comunes a las politicas de discapacidad": "Actividades comunes de las políticas de discapacidad",
    "acciones de integracion de personas con discapacidad": "Integración de personas con discapacidad",
    "promocion del modelo social de la discapacidad en municipios": "Modelo social de la discapacidad en municipios",
    "prevencion y control de discapacidades": "Prevención y control de discapacidades",
}
PRINCIPAL = "pensiones no contributivas por invalidez laborativa"


def _numero(s: str) -> float:
    return float((s or "0").replace(",", "."))


def _pct(devengado: float, vigente: float) -> float | None:
    return round(devengado / vigente * 100, 1) if vigente > 0 else None


def resumir(csv_texto: str, anio: int) -> dict:
    """Suma crédito vigente y devengado (millones de pesos) de los programas de discapacidad."""
    sumas: dict = {}
    actualizado = ""
    for f in csv.DictReader(io.StringIO(csv_texto)):
        if f["entidad_desc"] != "Ministerio de Salud" or f["ejercicio_presupuestario"] != str(anio):
            continue
        clave = " ".join(f["programa_desc"].split()).lower()
        if clave in PROGRAMAS:
            s = sumas.setdefault(clave, [0.0, 0.0])
            s[0] += _numero(f["credito_vigente"])
            s[1] += _numero(f["credito_devengado"])
            actualizado = f["ultima_actualizacion_fecha"]
    if PRINCIPAL not in sumas:
        raise ValueError("no se encontró el programa de pensiones: ¿cambió el archivo oficial?")
    vigente = sum(s[0] for s in sumas.values())
    devengado = sum(s[1] for s in sumas.values())
    return {
        "anio": anio,
        "unidad": "millones de pesos",
        "credito_vigente": round(vigente, 1),
        "devengado": round(devengado, 1),
        "ejecutado_pct": _pct(devengado, vigente),
        "programas": [
            {"nombre": PROGRAMAS[c], "credito_vigente": round(v, 1), "devengado": round(d, 1),
             "ejecutado_pct": _pct(d, v)}
            for c, (v, d) in sorted(sumas.items(), key=lambda x: -x[1][0])
        ],
        "alcance": "Programas de discapacidad del Ministerio de Salud; no incluye los hospitales de la "
                   "ANARHPD ni acciones de otros ministerios.",
        "fuente": "Presupuesto Abierto, Ministerio de Economía",
        "fuente_url": URL.format(anio=anio),
        "fuente_pagina": PAGINA,
        "actualizado_fuente": actualizado,
    }


def leer_oficial(anio: int) -> dict:
    r = requests.get(URL.format(anio=anio), timeout=120)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        texto = z.read(f"credito-anual-{anio}.csv").decode("utf-8-sig")
    return resumir(texto, anio)


def main() -> int:
    try:
        datos = leer_oficial(date.today().year)
    except Exception as e:
        print(f"ERROR: no se actualizó presupuesto_discapacidad.json — {e}", file=sys.stderr)
        return 1
    datos["fecha_lectura"] = date.today().isoformat()
    ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Presupuesto {datos['anio']}: {datos['ejecutado_pct']}% ejecutado. {datos['actualizado_fuente']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
