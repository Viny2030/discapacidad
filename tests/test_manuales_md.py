"""Los tres manuales en Markdown nombran todas las pestañas del manual del sitio."""
from pathlib import Path

import pytest

from scripts.gen_panel_manual import MANUAL_TABS

ROOT = Path(__file__).resolve().parents[1]
ARCHIVOS = {"es": "manual_usuario.md", "en": "manual_usuario_en.md", "fr": "manual_usuario_fr.md"}


@pytest.mark.parametrize("lang", ARCHIVOS)
def test_manual_md_al_dia(lang):
    texto = (ROOT / ARCHIVOS[lang]).read_text(encoding="utf-8")
    faltan = [n for n, _ in MANUAL_TABS[lang] if f"| **{n}** |" not in texto]
    assert not faltan, faltan
    assert "Donaciones" not in texto   # sección que el sitio no tiene
