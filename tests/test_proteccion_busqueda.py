import pytest

from scripts import api_medica, limite_envios


@pytest.fixture(autouse=True)
def limpio():
    api_medica._CACHE_BUSCAR.clear()
    limite_envios.reiniciar()
    yield
    api_medica._CACHE_BUSCAR.clear()
    limite_envios.reiniciar()


def test_busqueda_repetida_no_vuelve_a_pubmed(client, monkeypatch):
    llamadas = []
    monkeypatch.setattr(api_medica, "_pubmed_search_live", lambda q, max_results: llamadas.append(q) or [])
    for q in ("Autismo", "autismo", " autismo "):
        assert client.get("/api/buscar", params={"q": q}).status_code == 200
    assert len(llamadas) == 1


def test_busqueda_tiene_tope_por_visitante(client, monkeypatch):
    monkeypatch.setattr(api_medica, "_pubmed_search_live", lambda q, max_results: [])
    tope = limite_envios.LIMITES["buscar"][0]
    for i in range(tope):
        assert client.get("/api/buscar", params={"q": f"tema {i}"}).status_code == 200
    assert client.get("/api/buscar", params={"q": "otro tema"}).status_code == 429
    assert client.get("/api/buscar", params={"q": "tema 0"}).status_code == 200  # ya guardada


def test_formulario_desde_otro_sitio_se_rechaza(client, monkeypatch):
    for v in ("GMAIL_USER", "GMAIL_APP_PASSWORD", "CONTACT_EMAIL_TO"):
        monkeypatch.setenv(v, "prueba@example.com")
    datos = {"nombre": "A", "email": "a@example.com", "tipo": "consulta", "mensaje": "hola"}
    r = client.post("/api/contacto", json=datos, headers={"Origin": "https://otro.example"})
    assert r.status_code == 403


def test_otros_sitios_solo_pueden_leer(client):
    h = {"Origin": "https://otro.example", "Access-Control-Request-Method": "POST"}
    assert client.options("/api/contacto", headers=h).status_code == 400
