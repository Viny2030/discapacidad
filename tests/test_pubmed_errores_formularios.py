"""
Texto de PubMed con marcas internas (<i>, <sub>…), errores sin datos internos
y límites de los formularios que mandan correo.
"""
import pytest
import requests

from scripts import api_contacto, api_encuesta, api_medica, etl_medico, tratamientos_vanguardia

XML = b"""<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1</PMID><Article>
<ArticleTitle>Rewiring in <i>Caenorhabditis elegans</i> neurons.</ArticleTitle>
<Abstract><AbstractText Label="RESULTS">Levels of CO<sub>2</sub> rose.</AbstractText></Abstract>
</Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""
TITULO = "Rewiring in Caenorhabditis elegans neurons."
RESUMEN = "RESULTS: Levels of CO2 rose."


class _Resp:
    content = XML
    ok = True

    def raise_for_status(self):
        pass


@pytest.fixture
def pubmed(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: _Resp())


def test_busqueda_en_vivo_no_corta_titulo_ni_resumen(pubmed, monkeypatch):
    monkeypatch.setattr(api_medica, "_pubmed_ids", lambda *a, **k: ["1"])
    monkeypatch.setattr(api_medica, "_traducir", lambda *a, **k: "")
    art = api_medica._pubmed_search_live("x", 1)[0]
    assert (art["titulo"], art["resumen"]) == (TITULO, RESUMEN)


def test_detalle_no_corta_titulo_ni_resumen(pubmed):
    art = api_medica.detalle_articulo("1")
    assert (art["titulo"], art["resumen"]) == (TITULO, RESUMEN)


def test_etl_no_corta_titulo_ni_resumen(pubmed, monkeypatch):
    monkeypatch.setattr(etl_medico, "traducir_resumen", lambda *a, **k: "")
    art = etl_medico.pubmed_fetch(["1"], "motora")[0]
    assert (art.titulo, art.resumen) == (TITULO, RESUMEN)


def test_ficha_de_vanguardia_no_corta_el_resumen(pubmed):
    ficha = next(t for t in tratamientos_vanguardia.TRATAMIENTOS if t.get("pmid_referencia"))
    t = tratamientos_vanguardia.ficha_tratamiento(ficha["id"])
    assert t["abstract_pubmed"] == "Levels of CO2 rose."


@pytest.mark.parametrize("ruta", ["/api/buscar?q=autismo", "/api/articulos/1", "/api/ensayos"])
def test_el_error_no_muestra_la_url_ni_la_clave(client, monkeypatch, caplog, ruta):
    def falla(*a, **k):
        raise requests.HTTPError("429 for url: https://eutils/esearch.fcgi?api_key=CLAVESECRETA")

    monkeypatch.setattr(requests, "get", falla)
    r = client.get(ruta)
    assert r.status_code == 502
    assert "CLAVESECRETA" not in r.text and "http" not in r.json()["detail"]
    assert "CLAVESECRETA" not in caplog.text


class _SMTP:
    timeouts: list = []

    def __init__(self, host, port, timeout=None):
        self.timeouts.append(timeout)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, *a):
        pass

    def sendmail(self, *a):
        pass


@pytest.fixture
def correo(monkeypatch):
    for v in ("GMAIL_USER", "GMAIL_APP_PASSWORD", "CONTACT_EMAIL_TO"):
        monkeypatch.setenv(v, "a@example.com")
    _SMTP.timeouts = []
    monkeypatch.setattr(api_contacto.smtplib, "SMTP", _SMTP)


CONTACTO = {"nombre": "Ana", "email": "ana@example.com", "tipo": "Consulta", "mensaje": "Hola"}
ENCUESTA = {"nombre_apellido": "Ana", "correo": "", "respuestas": {"¿Pregunta?": "Sí"}}


def test_formularios_validos_envian_con_tiempo_limite(client, correo):
    assert client.post("/api/contacto", json=CONTACTO).status_code == 200
    assert client.post("/api/encuesta-comuna07", json=ENCUESTA).status_code == 200
    assert _SMTP.timeouts == [20, 20]


@pytest.mark.parametrize("ruta,cuerpo", [
    ("/api/contacto", {**CONTACTO, "nombre": "Ana\r\nBcc: x@example.com"}),
    ("/api/contacto", {**CONTACTO, "tipo": "a\nb"}),
    ("/api/encuesta-comuna07", {**ENCUESTA, "nombre_apellido": "a\nb"}),
    ("/api/encuesta-comuna07", {**ENCUESTA, "correo": "a@b.com\nBcc: x@example.com"}),
    ("/api/encuesta-comuna07", {**ENCUESTA, "respuestas": {str(i): "x" for i in range(101)}}),
    ("/api/encuesta-comuna07", {**ENCUESTA, "respuestas": {"p": "x" * 5001}}),
])
def test_formularios_rechazan_entradas_abusivas(client, correo, ruta, cuerpo):
    assert client.post(ruta, json=cuerpo).status_code == 422
    assert _SMTP.timeouts == []
