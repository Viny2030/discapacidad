"""Buscador de trámites y derechos: solo fragmentos publicados, con su fuente."""
import json
from pathlib import Path

from scripts import datos_cud
from scripts.asistente import buscador

ROOT = Path(__file__).resolve().parent.parent


def _preguntar(client, pregunta):
    r = client.post("/api/asistente", json={"pregunta": pregunta})
    assert r.status_code == 200
    return r.json()


def test_encuentra_la_pregunta_frecuente_de_la_sube(client):
    r = _preguntar(client, "¿Cómo registro el CUD en la SUBE?")["respuestas"]
    assert any("SUBE" in x["titulo"] for x in r[:3])


def test_colectivo_lleva_a_transporte(client):
    r = _preguntar(client, "colectivo gratis")["respuestas"]
    assert any("transporte" in x["titulo"].lower() for x in r)


def test_sinonimos_con_palabras_recortadas(client):
    assert any("vence" in x["titulo"].lower() for x in _preguntar(client, "renuevo")["respuestas"])
    assert any("transporte" in x["titulo"].lower() for x in _preguntar(client, "pasaje")["respuestas"])


def test_no_inventa_cuando_no_hay_nada(client):
    assert _preguntar(client, "xyzzy plugh") == {"respuestas": [], "normas": []}


def test_cada_texto_es_uno_ya_publicado(client):
    publicados = str(datos_cud.FAQ) + str(datos_cud.BENEFICIOS) + str(datos_cud.PASOS_TRAMITE)
    publicados += str(datos_cud.REQUISITOS_GENERALES) + str(datos_cud.SUBE_INFO)
    for x in _preguntar(client, "renovar certificado")["respuestas"]:
        if not x["origen"].startswith(("Formularios", "Requisitos")):
            assert x["texto"] in publicados


def test_las_normas_salen_del_boletin_con_enlace(client, monkeypatch, tmp_path):
    ruta = tmp_path / "bo.json"
    ruta.write_text(json.dumps({"normas": [{"norma": "Resolución 1/2026", "resumen": "Actualiza los aranceles.",
                                            "fecha": "2026-01-02", "organismo": "ANDIS",
                                            "url": "https://www.boletinoficial.gob.ar/x"}]}), encoding="utf-8")
    monkeypatch.setattr(buscador, "BOLETIN", ruta)
    monkeypatch.setattr(buscador, "_cache", None)
    n = _preguntar(client, "arancel")["normas"]
    assert [(x["titulo"], x["url"]) for x in n] == [("Resolución 1/2026", "https://www.boletinoficial.gob.ar/x")]
    monkeypatch.setattr(buscador, "_cache", None)


def test_las_normas_piden_las_dos_palabras(client, monkeypatch, tmp_path):
    ruta = tmp_path / "bo.json"
    normas = [("Resolución 1/2026", "Convenio Colectivo de Trabajo del personal."),
              ("Resolución 2/2026", "Transporte gratuita para personas con discapacidad.")]
    ruta.write_text(json.dumps({"normas": [{"norma": n, "resumen": r} for n, r in normas]}), encoding="utf-8")
    monkeypatch.setattr(buscador, "BOLETIN", ruta)
    monkeypatch.setattr(buscador, "_cache", None)
    assert [x["titulo"] for x in _preguntar(client, "colectivo gratis")["normas"]] == ["Resolución 2/2026"]
    monkeypatch.setattr(buscador, "_cache", None)


def test_limita_el_largo_de_la_pregunta(client):
    for pregunta in ("ab", "x" * 201):
        assert client.post("/api/asistente", json={"pregunta": pregunta}).status_code == 422


def test_la_pagina_tiene_el_buscador_y_escapa_lo_que_muestra():
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    assert 'id="as-q"' in html and "fetch('/api/asistente'" in html
    funcion = html[html.index("async function asBuscar"):html.index("/* fin buscador */")]
    for campo in ("x.titulo", "x.texto", "x.origen", "x.url"):
        assert f"escapeHtml({campo})" in funcion
