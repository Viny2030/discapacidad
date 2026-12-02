"""
Idiomas (ES / EN / FR): catálogo en paridad, marcas intactas, ruta /i18n, selector
conectado a la interfaz, a la portada y a la voz. Guía: docs/I18N_COORDINACION.md
"""
import json
from pathlib import Path

from scripts import i18n_catalogo as cat

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")


def _cargar():
    fuente = cat.leer("fuente")
    return fuente, {l: cat.leer(l) for l in cat.IDIOMAS}


def test_tres_idiomas_con_las_mismas_claves_y_sin_vacios():
    fuente, trad = _cargar()
    assert len(fuente) > 1000
    for lang, d in trad.items():
        assert set(d) == set(fuente), f"{lang}.json no tiene las mismas claves que fuente.json"
        vacias = [k for k, v in d.items() if not (v or "").strip()]
        assert not vacias, f"{lang}: {len(vacias)} traducciones vacías, p. ej. {[fuente[k]['texto'] for k in vacias[:3]]}"


def test_claves_derivadas_del_texto_de_origen():
    fuente, trad = _cargar()
    for k, meta in fuente.items():
        assert meta["lang"] in ("es", "en")
        assert k == cat.clave_de(meta["texto"], meta["lang"]), f"clave desactualizada: {meta['texto'][:60]}"
        assert trad[meta["lang"]][k] == meta["texto"]          # el idioma de origen es el texto mismo


def test_traducciones_conservan_etiquetas_y_numeros():
    fuente, trad = _cargar()
    for lang, d in trad.items():
        for k, v in d.items():
            origen = fuente[k]["texto"]
            assert cat.marcas(v) == cat.marcas(origen), (lang, origen[:80], v[:80])
            assert cat.marcas_validas(v), (lang, v[:80])


def test_todo_texto_del_html_esta_en_el_catalogo():
    fuente, _ = _cargar()
    conocidos = {(m["texto"], m["lang"]) for m in fuente.values()}
    faltan = [t for t, l in cat.unidades_estaticas(HTML).items() if (t, l) not in conocidos]
    assert not faltan, f"{len(faltan)} textos sin catálogo (correr scripts.i18n_catalogo estatico): {faltan[:5]}"


def test_ruta_i18n_devuelve_origen_a_traduccion(client):
    fuente, trad = _cargar()
    for lang in ("en", "fr"):
        r = client.get(f"/i18n/{lang}.json")
        assert r.status_code == 200
        d = r.json()
        esperadas = sum(1 for m in fuente.values() if m["lang"] != lang)
        assert len(d) == esperadas
        boton = "<0>🔊</0> <1>Escuchar esta página</1>"     # el botón de voz, con su ícono como <0>
        assert d[boton] == {"en": "<0>🔊</0> <1>Listen to this page</1>",
                            "fr": "<0>🔊</0> <1>Écouter cette page</1>"}[lang]
    assert client.get("/i18n/de.json").status_code == 404


def test_selector_y_motor_de_idioma_en_la_pagina():
    for lang in ("es", "en", "fr"):
        assert f'data-set-idioma="{lang}"' in HTML
    assert "const I18N = (() => {" in HTML and "async function setIdioma(" in HTML
    assert "new MutationObserver(alMutar)" in HTML
    assert "localStorage.setItem('site-lang', lang)" in HTML
    assert "new CustomEvent('idioma-cambiado'" in HTML
    assert '<div class="panel" id="panel-about" lang="en">' in HTML


def test_portada_en_la_ruta_principal_con_cifras_de_la_api(client):
    assert '<div class="panel visible" id="panel-portada"' in HTML
    portada = HTML[HTML.index('id="panel-portada"'):HTML.index('id="panel-inicio"')]
    assert "fetch('/api/resumen')" in portada and "fetch('/api/fuentes')" in portada
    # ninguna cifra de datos escrita a mano: los números salen de la API
    assert "1.680.723" not in portada and "1680723" not in portada and "438" not in portada
    assert client.get("/").status_code == 200


def test_voz_sigue_al_idioma():
    assert "fr: ['fr-FR', 'fr-CA', 'fr-BE', 'fr-CH']" in HTML
    assert "en: ['en-US', 'en-GB'" in HTML
    assert "function segmentosDelPanelActivo(" in HTML
    assert "const voz = elegirVoz(item.lang);" in HTML
    assert "document.addEventListener('idioma-cambiado', () => detenerLectura());" in HTML


def test_manual_en_tres_idiomas_y_conectado_al_selector():
    from scripts import gen_panel_manual as g
    assert g.LANGS == ("es", "en", "fr")
    assert "document.addEventListener('idioma-cambiado', ev => mnIdioma(ev.detail.lang));" in g.panel()
    for lang in g.LANGS:
        assert f'<div class="mn-idioma" lang="{lang}" data-lang="{lang}" data-i18n-skip' in HTML
    # los nombres de pestaña del manual coinciden con el menú traducido
    fuente, trad = _cargar()
    por_texto = {m["texto"]: k for k, m in fuente.items() if m["lang"] == "es"}
    for (tab_es, _), (tab_en, _), (tab_fr, _) in zip(*(g.MANUAL_TABS[l] for l in g.LANGS)):
        k = por_texto.get(tab_es)
        if k:
            assert trad["en"][k] == tab_en and trad["fr"][k] == tab_fr, tab_es
