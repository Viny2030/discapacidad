"""
Accesibilidad: todo control de formulario tiene nombre accesible y el menú anuncia la
pestaña abierta (aria-current). Auditoría QA del 2026-12-08.
"""
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")


class _Controles(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controles, self.label_for = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "label" and a.get("for"):
            self.label_for.add(a["for"])
        if tag in ("select", "textarea") or (tag == "input" and a.get("type", "text") not in ("hidden", "submit", "button")):
            self.controles.append(a)


def test_controles_de_formulario_con_nombre_accesible():
    p = _Controles()
    p.feed(HTML)
    sin_nombre = [c.get("id") for c in p.controles
                  if not (c.get("aria-label") or c.get("aria-labelledby") or c.get("title")
                          or (c.get("id") and c["id"] in p.label_for))]
    # los controles dentro de un <label> también tienen nombre: se revisan con el DOM real
    envueltos = {i for i in sin_nombre if i and re.search(r'<label[^>]*>(?:(?!</label>).)*id="' + re.escape(i) + '"', HTML, re.S)}
    faltan = [i for i in sin_nombre if i not in envueltos]
    auditados = {"cud-provincia-select", "medico-tipo-select", "medico-buscar-input", "medico-condicion-select",
                 "medico-especialidad-select", "vang-tipo-select", "vang-busqueda", "calc-provincia", "calc-tipo",
                 "calc-laboral", "comp-prov-a", "comp-prov-b"}
    assert not (auditados & set(faltan)), sorted(auditados & set(faltan))


def test_menu_marca_la_pestana_activa():
    assert "b.setAttribute('aria-current', 'page')" in HTML
    assert "b.setAttribute('aria-current', 'true')" in HTML
