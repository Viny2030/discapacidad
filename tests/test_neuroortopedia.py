"""Pestaña Neuroortopedia: menú, dos bloques, avisos, manual en tres idiomas y fuentes."""
import json
from pathlib import Path

from scripts import gen_panel_manual as g

ROOT = Path(__file__).resolve().parents[1]


def _html():
    return (ROOT / "templates" / "index.html").read_text(encoding="utf-8")


def _panel():
    html = _html()
    a = html.index('<div class="panel" id="panel-neuroortopedia"')
    return html[a:html.index("<!-- /neuroortopedia -->", a)]


def test_menu_y_estructura_accesible():
    nav = _html().split("<nav>")[1].split("</nav>")[0]
    assert 'data-panel="neuroortopedia">Neuroortopedia</button>' in nav
    p = _panel()
    assert 'aria-labelledby="no-titulo"' in p and '<h2 id="no-titulo">' in p
    for texto in ("22.431", "24.901", "24.314", "Mi Argentina", "428/1999",
                  "Evaluaci&oacute;n y planificaci&oacute;n funcional", "Abordaje farmacol&oacute;gico",
                  "neuroquir&uacute;rgica"):
        assert texto in p, texto


def test_aviso_orientativo():
    p = _panel()
    assert "<strong>* Contenido pendiente de revisi&oacute;n profesional.</strong>" in p
    assert "solo de servicio y orientaci&oacute;n" in p and "m&eacute;dico/a personal" in p
    assert "asesoramiento legal ni previsional" in p


def test_manual_en_tres_idiomas():
    nombres = {"es": "Neuroortopedia", "en": "Neuro-orthopaedics", "fr": "Neuro-orthopédie"}
    for lang in g.LANGS:
        assert nombres[lang] in [n for n, _ in g.MANUAL_TABS[lang]], lang
        assert "neuro" in g.GRAPH_TEXT[lang]["uso"], lang
    assert "Neuroortopedia" in (ROOT / "manual_usuario.md").read_text(encoding="utf-8")


def test_registrada_en_fuentes():
    fuentes = json.loads((ROOT / "data" / "fuentes.json").read_text(encoding="utf-8"))["fuentes"]
    assert any(f["pestana"] == "neuroortopedia" for f in fuentes)


def test_notas_de_hogares_traducidas():
    for lang in ("en", "fr"):
        d = json.loads((ROOT / "data" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        for v in d.values():
            if "Directions</6>" in v or "Itinéraire</6>" in v:
                assert "Sede más grande del país" not in v and "Asociación que acompaña" not in v, v[-200:]
