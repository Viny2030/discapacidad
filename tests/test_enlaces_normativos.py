"""Cada enlace a una ley tiene que abrir esa ley (16-dic-2026: varios abrían otra norma)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Direcciones que respondían 200 pero mostraban otro documento.
EQUIVOCADAS = (
    "ley-22431-23752", "ley-24901-141332", "ley-24314-703", "ley-24714-40030", "ley-20628-2348",
    "ley-18910-27727", "ley-27043-239095", "resoluci%C3%B3n-428-2019-325001", "resoluci%C3%B3n-310-2004-97081",
)


def _publicado():
    rutas = [ROOT / "templates" / "index.html", *sorted((ROOT / "scripts").glob("*.py"))]
    return {r.name: r.read_text(encoding="utf-8") for r in rutas}


def test_sin_enlaces_a_la_norma_equivocada():
    malos = [(n, u) for n, t in _publicado().items() for u in EQUIVOCADAS if u in t]
    assert not malos, malos


def test_mapa_de_normativa_apunta_a_cada_ley():
    html = _publicado()["index.html"]
    for ley, url in (
        ("Ley 22.431", "ley-22431-20620/actualizacion"),
        ("Ley 24.901", "ley-24901-47677/actualizacion"),
        ("Ley 24.314", "ley-24314-713/texto"),
        ("Ley 24.714", "ley-24714-39880/texto"),
        ("Ley 18.910", "ley-18910-158845/texto"),
        ("Ley 20.628", "verNorma.do?id=17699"),
    ):
        linea = next(l for l in html.splitlines() if l.strip().startswith(f'"{ley}":'))
        assert url in linea, linea
