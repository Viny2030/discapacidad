"""El CUD en la SUBE es optativo (argentina.gob.ar): el portal no puede decir lo contrario."""
from pathlib import Path

from scripts.datos_cud import BENEFICIOS, FAQ, SUBE_INFO

ROOT = Path(__file__).resolve().parent.parent


def test_api_dice_que_es_optativo_y_su_alcance():
    assert "OPTATIVO" in SUBE_INFO["descripcion"]
    assert "jurisdicción nacional" in SUBE_INFO["beneficio"]["alcance"]
    todo = str(SUBE_INFO) + str(BENEFICIOS) + str(FAQ)
    assert "OBLIGATORIO" not in todo and "todo el país. Registrar CUD" not in todo


def test_documentos_no_exigen_la_sube():
    for nombre, frase in (("README.md", "optativo"), ("manual_usuario.md", "optativo"),
                          ("manual_usuario_en.md", "optional"), ("manual_usuario_fr.md", "facultatif")):
        texto = (ROOT / nombre).read_text(encoding="utf-8")
        assert f"**{frase}**" in texto, nombre
        assert "trámite obligatorio" not in texto and "OBLIGATORIO" not in texto, nombre


def test_canales_de_la_api(client):
    for canal in ("online", "terminal", "app", "colectivo"):
        r = client.get(f"/api/cud/sube?canal={canal}")
        assert r.status_code == 200 and len(r.json()["canales"]) == 1, canal
