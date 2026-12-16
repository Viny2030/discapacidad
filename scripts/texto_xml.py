"""Texto completo de un elemento XML de PubMed."""


def texto_xml(el) -> str:
    """Incluye lo que va dentro y después de <i>, <sub>…; `el.text` corta en la primera marca."""
    return "" if el is None else "".join(el.itertext()).strip()
