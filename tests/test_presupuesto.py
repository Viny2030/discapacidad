"""Ejecución presupuestaria en discapacidad: solo cifras leídas del archivo oficial."""
import pytest

from scripts import api_presupuesto, etl_presupuesto

CABECERA = ("ejercicio_presupuestario,entidad_desc,programa_desc,credito_vigente,credito_devengado,"
            "ultima_actualizacion_fecha")


def _csv(*filas):
    return "\n".join([CABECERA] + [f'2026,{e},{p},"{v}","{d}",hoy' for e, p, v, d in filas])


def test_suma_solo_los_programas_de_discapacidad():
    r = etl_presupuesto.resumir(_csv(
        ("Ministerio de Salud", "Pensiones no Contributivas por Invalidez Laborativa", "100,5", "50"),
        ("Ministerio de Salud", "Pensiones no Contributivas por Invalidez Laborativa", "99,5", "50"),
        ("Ministerio de Salud", "Actividades Comunes a  las Politicas de Discapacidad", "0", "0"),
        ("Ministerio de Salud", "Vacunación", "999", "999"),
        ("Otra entidad", "Prevencion y Control de Discapacidades", "999", "999"),
    ), 2026)
    assert (r["credito_vigente"], r["devengado"], r["ejecutado_pct"]) == (200.0, 100.0, 50.0)
    assert [p["ejecutado_pct"] for p in r["programas"]] == [50.0, None]


def test_si_falta_el_programa_de_pensiones_no_inventa():
    with pytest.raises(ValueError):
        etl_presupuesto.resumir(_csv(("Ministerio de Salud", "Vacunación", "1", "1")), 2026)


def test_si_falla_la_descarga_conserva_el_archivo(monkeypatch, tmp_path):
    ruta = tmp_path / "p.json"
    ruta.write_text("anterior", encoding="utf-8")
    monkeypatch.setattr(etl_presupuesto, "ARCHIVO", ruta)

    def falla(*a, **k):
        raise OSError("sin red")

    monkeypatch.setattr(etl_presupuesto.requests, "get", falla)
    assert etl_presupuesto.main() == 1
    assert ruta.read_text(encoding="utf-8") == "anterior"


def test_api_con_el_dato_del_repo(client):
    d = client.get("/api/presupuesto").json()
    assert d["disponible"] and d["unidad"] == "millones de pesos"
    assert 0 < d["devengado"] <= d["credito_vigente"] * 1.5
    assert d["fuente_url"].startswith("https://dgsiaf-repo.mecon.gob.ar/")


def test_api_sin_dato(client, monkeypatch, tmp_path):
    monkeypatch.setattr(api_presupuesto, "ARCHIVO", tmp_path / "no.json")
    assert client.get("/api/presupuesto").json() == {"disponible": False}
