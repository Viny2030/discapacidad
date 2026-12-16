"""Los formularios mandan correo desde la cuenta del proyecto: cantidad de envíos limitada."""
import json
from pathlib import Path

import pytest

from scripts import api_contacto, limite_envios

ROOT = Path(__file__).resolve().parent.parent
CONTACTO = {"nombre": "Ana", "email": "ana@example.com", "tipo": "Consulta", "mensaje": "Hola"}
ENCUESTA = {"nombre_apellido": "Ana", "correo": "", "respuestas": {}}
AVISO = "Se alcanzó el límite de envíos. Probá de nuevo más tarde."


class _SMTP:
    enviados = 0

    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, *a):
        pass

    def sendmail(self, *a):
        type(self).enviados += 1


@pytest.fixture
def reloj(monkeypatch):
    for v in ("GMAIL_USER", "GMAIL_APP_PASSWORD", "CONTACT_EMAIL_TO"):
        monkeypatch.setenv(v, "a@example.com")
    monkeypatch.setattr(api_contacto.smtplib, "SMTP", _SMTP)
    ahora = [1000.0]
    monkeypatch.setattr(limite_envios, "reloj", lambda: ahora[0])
    _SMTP.enviados = 0
    limite_envios.reiniciar()
    yield ahora
    limite_envios.reiniciar()


def _enviar(client, ip, ruta="/api/contacto", cuerpo=CONTACTO):
    return client.post(ruta, json=cuerpo, headers={"CF-Connecting-IP": ip})


def test_un_visitante_tiene_tope_por_hora(client, reloj):
    assert [_enviar(client, "1.1.1.1").status_code for _ in range(5)] == [200] * 5
    r = _enviar(client, "1.1.1.1")
    assert (r.status_code, r.json()["detail"], r.headers["retry-after"]) == (429, AVISO, "3601")
    assert _SMTP.enviados == 5
    assert _enviar(client, "2.2.2.2").status_code == 200   # otro visitante no se ve afectado
    reloj[0] += 3600
    assert _enviar(client, "1.1.1.1").status_code == 200


def test_la_encuesta_admite_mas_envios_desde_un_mismo_lugar(client, reloj):
    codigos = [_enviar(client, "1.1.1.1", "/api/encuesta-comuna07", ENCUESTA).status_code for _ in range(31)]
    assert codigos == [200] * 30 + [429]


def test_tope_diario_total_aunque_cambie_la_direccion(client, reloj):
    codigos = [_enviar(client, f"10.0.{i // 250}.{i % 250}").status_code for i in range(101)]
    assert codigos == [200] * 100 + [429]
    reloj[0] += 86400
    assert _enviar(client, "3.3.3.3").status_code == 200


def test_entradas_invalidas_no_gastan_cupo(client, reloj):
    for _ in range(8):
        assert _enviar(client, "1.1.1.1", cuerpo={**CONTACTO, "nombre": ""}).status_code == 422
    assert _enviar(client, "1.1.1.1").status_code == 200


def test_la_pagina_avisa_el_limite_en_tres_idiomas():
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    assert html.count("r.status === 429") == 2 and html.count(AVISO) == 2
    for lang in ("en", "fr"):
        fuente = json.loads((ROOT / "data" / "i18n" / "fuente.json").read_text(encoding="utf-8"))
        trad = json.loads((ROOT / "data" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        clave = next(k for k, m in fuente.items() if m["texto"] == AVISO)
        assert trad[clave] and trad[clave] != AVISO
