"""
Idiomas frente a las actualizaciones de datos (ver docs/I18N_COORDINACION.md, "Fechas y cifras"):
- meses, antigüedad y cifras los escribe el código en el idioma elegido (no dependen del catálogo);
- lo que viene del Boletín y de PubMed queda marcado con su idioma y no se manda a traducir;
- el contenido nuevo dentro de un contenedor con aria-label traducido se vuelve a traducir;
- resúmenes de PubMed en francés: traducción guardada o a pedido, nunca texto arbitrario;
- la herramienta del navegador y el control semanal están en el repo.
"""
import json
from pathlib import Path

from scripts import traduccion_resumenes as tr

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")


def test_meses_y_antiguedad_no_quedan_escritos_en_espanol():
    # ya no hay meses ni "hace N años" armados a mano en español
    assert "MESES_ES" not in HTML and "function mesAnio(" not in HTML
    assert "function textoAntiguedad(" not in HTML
    # el formateador escribe en el idioma elegido y se actualiza al cambiarlo
    assert "const LOCALES = { es: 'es-AR', en: 'en-GB', fr: 'fr-FR' };" in HTML
    assert "new Intl.DateTimeFormat(LOCALES[L], { month: 'long', year: 'numeric' })" in HTML
    assert "data-i18n-skip lang=\"' + L + '\">'" in HTML
    assert "document.querySelectorAll('[data-fmt]').forEach(el => {" in HTML
    for uso in ("fmt('mes', oficial.fecha)", "fmt('hace', oficial.antiguedad)", "fmt('mes', f.fecha)",
                "fmt('mes', data.fecha_datos)", "fmt('num', String(reciente.valor))"):
        assert uso in HTML, uso


def test_contenido_nuevo_bajo_un_aria_label_traducido_se_traduce():
    motor = HTML[HTML.index("function alMutar(lista)"):HTML.index("async function cargar(lang)")]
    assert "soloAtributos.add(m.target);" in motor
    # ya no se corta el recorrido en un contenedor que solo tenía un atributo traducido
    assert "porNodo.get(n).tipo === 'host'" not in motor


def test_boletin_queda_en_espanol_marcado_y_sus_etiquetas_se_traducen():
    assert 'rel="noopener" translate="no" lang="es">\' + escapeHtml(n.norma)' in HTML
    assert "<span translate=\"no\" lang=\"es\">' + escapeHtml(n.resumen) + '</span>'" in HTML
    assert "', <span>' + escapeHtml((BO_CAT[n.categoria] || BO_CAT.otras)[0].toLowerCase()) + '</span>)'" in HTML


def test_articulos_de_pubmed_en_tres_idiomas():
    assert 'translate="no" lang="en">\' + escapeHtml(a.titulo' in HTML      # título en inglés, sin traducir
    assert "const texto = trad || recortar(a.resumen || '', L === 'en' ? 600 : 300);" in HTML
    assert "fetchJSON('/api/traduccion/' + encodeURIComponent(a.pmid) + '?lang=fr')" in HTML
    assert "document.addEventListener('idioma-cambiado', () => document.querySelectorAll('.article-card[data-art]').forEach(pintarResumen));" in HTML
    assert "Résumé original en anglais" in HTML


def test_traduccion_a_pedido_solo_de_articulos_conocidos(client, monkeypatch):
    llamadas = []
    monkeypatch.setattr(tr, "traducir", lambda texto, idioma: llamadas.append(texto) or "Résumé traduit en français, assez long.")
    # un PMID que el sitio nunca mostró: no se traduce nada
    r = client.get("/api/traduccion/999999991?lang=fr")
    assert r.status_code == 200 and r.json()["texto"] == "" and not llamadas
    # uno que el sitio mostró: se traduce una vez y queda en memoria
    tr.recordar_resumen("999999992", "An abstract long enough to be translated by the service.")
    assert client.get("/api/traduccion/999999992?lang=fr").json()["texto"].startswith("Résumé")
    assert client.get("/api/traduccion/999999992?lang=fr").json()["texto"].startswith("Résumé")
    assert len(llamadas) == 1
    # validaciones
    assert client.get("/api/traduccion/abc?lang=fr").status_code == 422
    assert client.get("/api/traduccion/123?lang=de").status_code == 422


def test_completar_cache_respeta_el_tope_y_guarda(tmp_path, monkeypatch):
    cache = {"articulos": [{"pmid": str(i), "resumen": "Abstract number %d of the cache." % i} for i in range(5)]}
    (tmp_path / "etl_medico_cache.json").write_text(json.dumps(cache), encoding="utf-8")
    (tmp_path / "traducciones_fr.json").write_text(json.dumps({"0": "déjà traduit"}), encoding="utf-8")
    monkeypatch.setattr(tr, "PROCESADOS", tmp_path)
    monkeypatch.setattr(tr, "_guardadas", {})
    monkeypatch.setattr(tr, "traducir", lambda texto, idioma: "FR: " + texto)
    assert tr.completar_cache_etl(max_nuevas=2) == 2
    guardado = json.loads((tmp_path / "traducciones_fr.json").read_text(encoding="utf-8"))
    assert guardado == {"0": "déjà traduit", "1": "FR: Abstract number 1 of the cache.",
                        "2": "FR: Abstract number 2 of the cache."}


def test_cuota_agotada_corta_las_consultas_del_dia(monkeypatch):
    class Resp:
        ok = True
        def __init__(self, j): self._j = j
        def json(self): return self._j
    aviso = {"responseStatus": 200, "quotaFinished": None,
             "responseData": {"translatedText": "MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS FOR TODAY."}}
    consultas = []
    monkeypatch.setattr(tr, "_cuota_agotada_el", "")
    monkeypatch.setattr(tr.requests, "get", lambda *a, **k: consultas.append(1) or Resp(aviso))
    monkeypatch.setattr(tr.requests, "post", lambda *a, **k: Resp({}))
    assert tr.traducir("A long enough abstract to translate.", "fr") == ""   # nunca el aviso como traducción
    assert tr.traducir("Another abstract to translate today.", "fr") == ""
    assert len(consultas) == 1                                               # no vuelve a consultar ese día


def test_herramientas_de_idioma_en_el_repo():
    ext = ROOT / "scripts" / "i18n_extractor"
    for f in ("package.json", "package-lock.json", "recorrer.mjs", "extraer.mjs", "revisar.mjs"):
        assert (ext / f).exists(), f
    flujo = (ROOT / ".github" / "workflows" / "control_traducciones.yml").read_text(encoding="utf-8")
    assert "node scripts/i18n_extractor/revisar.mjs" in flujo and "gh issue create" in flujo
    guia = (ROOT / "docs" / "I18N_COORDINACION.md").read_text(encoding="utf-8")
    assert "scripts/i18n_extractor/revisar.mjs" in guia and "Fechas y cifras" in guia


def test_cifras_de_mapas_y_tablas_en_el_idioma_activo():
    # popups: Leaflet queda fuera del motor de idioma, se arman al abrirse en el idioma activo
    assert "function popupMapa(nombre, stat, cud, tasa, tipo)" in HTML
    assert HTML.count("bindPopup(() => popupMapa(") == 4
    for L in ("es:", "en:", "fr:"):
        assert L in HTML[HTML.index("const POPUP_MAPA = {"):HTML.index("function popupMapa(")]
    # tablas de provincias y comunas: cifra con fmt('num'), que se reescribe al cambiar de idioma
    assert "fmt('num', String(p.cud_vigentes))" in HTML
    assert "fmt('num', String(c.cud))" in HTML
    # solo queda es-AR fijo en la nota de "millones" (su clave del catalogo depende del texto plano)
    assert HTML.count(".toLocaleString('es-AR')") == 2
