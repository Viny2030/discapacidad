"""
i18n_catalogo.py — mantiene el catálogo de textos en tres idiomas (ES / EN / FR).

Archivos (data/i18n/):
  fuente.json   {clave: {"texto": texto de origen, "lang": "es"|"en", "zonas": [pestañas]}}
  es.json, en.json, fr.json   {clave: traducción}   — siempre con las MISMAS claves

La clave es un hash del texto de origen: si el texto cambia, cambia la clave y las tres
traducciones quedan pendientes (así ningún idioma queda desactualizado sin que se note).

Formato de los textos: las etiquetas en línea van como <0>…</0> (o <1/> si no tienen
contenido) y los números como {0}, {1}…; la traducción debe conservar las mismas marcas
(puede cambiarlas de orden). Ej.: "Ley {0} de <0>cupo laboral</0>" → "Law {0} on <0>job quotas</0>".

Uso:
  python -m scripts.i18n_catalogo estado                 # cuántas traducciones faltan por idioma
  python -m scripts.i18n_catalogo estatico               # agrega los textos nuevos del HTML
  python -m scripts.i18n_catalogo importar catalogo.json # agrega lo que juntó el extractor del navegador
  python -m scripts.i18n_catalogo pendientes fr > p.json # exporta lo que falta traducir a un idioma
  python -m scripts.i18n_catalogo cargar fr p.json       # carga esas traducciones ya hechas
Guía completa: docs/I18N_COORDINACION.md
"""
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "i18n"
INDEX = ROOT / "templates" / "index.html"
IDIOMAS = ("es", "en", "fr")

# ── Misma regla que el motor del navegador (templates/index.html, bloque IDIOMA) ──
INLINE = {"a", "abbr", "b", "bdi", "bdo", "br", "cite", "code", "data", "dfn", "em", "i", "kbd", "mark", "q",
          "s", "samp", "small", "span", "strong", "sub", "sup", "time", "u", "var", "wbr", "img"}
SALTAR = {"script", "style", "noscript", "textarea", "svg", "canvas", "template", "iframe"}
ATRIBUTOS = ("title", "aria-label", "placeholder", "alt")
VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
NUM = re.compile(r"\d+(?:[.,:/]\d+)*")
MARCA = re.compile(r"<(\d+)/>|<(\d+)>|</(\d+)>|\{(\d+)\}")


def clave_de(texto: str, lang: str) -> str:
    return hashlib.sha1(f"{lang}\n{texto}".encode("utf-8")).hexdigest()[:12]


def tiene_letra(s: str) -> bool:
    return any(c.isalpha() for c in MARCA.sub("", s))


def marcas(s: str) -> list:
    """Marcas de etiqueta y número de un texto, ordenadas (para comparar origen y traducción)."""
    return sorted(m.group(0) for m in MARCA.finditer(s))


def marcas_validas(s: str) -> bool:
    pila = []
    for m in MARCA.finditer(s):
        if m.group(2) is not None:
            pila.append(m.group(2))
        elif m.group(3) is not None:
            if not pila or pila.pop() != m.group(3):
                return False
    return not pila


# ── Extractor estático (HTML tal como está en el archivo) ──
class _Nodo:
    __slots__ = ("tag", "attrs", "hijos", "padre")

    def __init__(self, tag, attrs, padre):
        self.tag, self.attrs, self.hijos, self.padre = tag, dict(attrs), [], padre


class _Arbol(HTMLParser):
    # cierres implícitos más comunes del HTML (el navegador los aplica al armar el DOM)
    CIERRA = {"p": {"p"}, "li": {"li"}, "dt": {"dt", "dd"}, "dd": {"dt", "dd"}, "tr": {"tr", "td", "th"},
              "td": {"td", "th"}, "th": {"td", "th"}, "option": {"option"}}
    BLOQUES_QUE_CIERRAN_P = {"div", "ul", "ol", "table", "h1", "h2", "h3", "h4", "h5", "h6", "section",
                             "header", "footer", "nav", "form", "details", "dl", "blockquote", "pre", "hr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = _Nodo("#root", [], None)
        self.actual = self.raiz

    def handle_starttag(self, tag, attrs):
        cierra = self.CIERRA.get(tag, set()) | ({"p"} if tag in self.BLOQUES_QUE_CIERRAN_P else set())
        if self.actual.tag in cierra:
            self.actual = self.actual.padre
        n = _Nodo(tag, attrs, self.actual)
        self.actual.hijos.append(n)
        if tag not in VACIOS:
            self.actual = n

    def handle_startendtag(self, tag, attrs):
        self.actual.hijos.append(_Nodo(tag, attrs, self.actual))

    def handle_endtag(self, tag):
        n = self.actual
        while n is not None and n.tag != tag:
            n = n.padre
        if n is not None and n.padre is not None:
            self.actual = n.padre

    def handle_data(self, data):
        if self.actual.hijos and isinstance(self.actual.hijos[-1], str):
            self.actual.hijos[-1] += data
        else:
            self.actual.hijos.append(data)


def _saltar(n) -> bool:
    return (n.tag in SALTAR or "data-i18n-skip" in n.attrs or n.attrs.get("translate") == "no")


def _solo_en_linea(n) -> bool:
    return all(isinstance(c, str) or (c.tag in INLINE and not _saltar(c) and _solo_en_linea(c)) for c in n.hijos)


def _texto(n) -> str:
    return "".join(c if isinstance(c, str) else _texto(c) for c in n.hijos)


def _clave_texto(s: str, nums: list) -> str:
    s = s.replace("<", "&lt;").replace("{", "&lbrace;")
    return NUM.sub(lambda m: "{%d}" % (nums.append(m.group(0)) or len(nums) - 1), s)


def _serializar(n) -> str:
    tags, nums = [], []

    def rec(x):
        out = ""
        for c in x.hijos:
            if isinstance(c, str):
                out += _clave_texto(c, nums)
            else:
                tags.append(c)
                i = len(tags) - 1
                out += f"<{i}>{rec(c)}</{i}>" if c.hijos else f"<{i}/>"
        return out

    return re.sub(r"\s+", " ", rec(n)).strip()


def _lang(n, heredado):
    return n.attrs.get("lang", heredado)[:2] if "lang" in n.attrs and n.tag != "html" else heredado


def unidades_estaticas(html: str) -> dict:
    """{texto de origen: lang} de todo lo traducible que está escrito en el HTML."""
    arbol = _Arbol()
    arbol.feed(html)
    body = next((c for c in _recorrer(arbol.raiz) if c.tag == "body"), arbol.raiz)
    out = {}

    def attrs(n, lang):
        for a in ATRIBUTOS:
            v = n.attrs.get(a)
            if v:
                k = re.sub(r"\s+", " ", _clave_texto(v, [])).strip()
                if tiene_letra(k):
                    out.setdefault(k, lang)

    def visitar(n, lang):
        if _saltar(n):
            return
        lang = _lang(n, lang)
        attrs(n, lang)
        if _solo_en_linea(n):
            if any(ch.isalpha() for ch in _texto(n)):
                k = _serializar(n)
                if tiene_letra(k):
                    out.setdefault(k, lang)
            for d in _recorrer(n):
                if d is not n:
                    attrs(d, _lang(d, lang))
            return
        for c in n.hijos:
            if isinstance(c, str):
                if any(ch.isalpha() for ch in c):
                    k = re.sub(r"\s+", " ", _clave_texto(c, [])).strip()
                    if tiene_letra(k):
                        out.setdefault(k, lang)
            else:
                visitar(c, lang)

    visitar(body, "es")
    return out


def _recorrer(n):
    yield n
    for c in n.hijos:
        if not isinstance(c, str):
            yield from _recorrer(c)


# ── Archivos ──
def leer(nombre: str) -> dict:
    ruta = DIR / f"{nombre}.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def guardar(nombre: str, datos: dict) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    (DIR / f"{nombre}.json").write_text(
        json.dumps(dict(sorted(datos.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def agregar(textos: dict) -> int:
    """textos: {texto: {"lang": .., "zonas": [..]}}. Agrega lo nuevo a los 4 archivos."""
    fuente = leer("fuente")
    trad = {l: leer(l) for l in IDIOMAS}
    nuevos = 0
    for texto, meta in textos.items():
        lang = meta.get("lang", "es")
        k = clave_de(texto, lang)
        if k not in fuente:
            fuente[k] = {"texto": texto, "lang": lang, "zonas": sorted(meta.get("zonas", []))}
            nuevos += 1
        else:
            fuente[k]["zonas"] = sorted(set(fuente[k].get("zonas", [])) | set(meta.get("zonas", [])))
        for l in IDIOMAS:
            trad[l].setdefault(k, texto if l == lang else "")
    guardar("fuente", fuente)
    for l in IDIOMAS:
        guardar(l, trad[l])
    return nuevos


def estado() -> dict:
    fuente = leer("fuente")
    return {l: sum(1 for k in fuente if not (leer(l).get(k) or "").strip()) for l in IDIOMAS} | {"total": len(fuente)}


def main(argv):
    if not argv or argv[0] == "estado":
        print(json.dumps(estado(), ensure_ascii=False))
    elif argv[0] == "estatico":
        est = unidades_estaticas(INDEX.read_text(encoding="utf-8"))
        n = agregar({t: {"lang": l, "zonas": []} for t, l in est.items()})
        print(f"{len(est)} textos en el HTML; {n} nuevos agregados. Pendientes: {estado()}")
    elif argv[0] == "importar":
        datos = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        n = agregar(datos)
        print(f"{len(datos)} textos del extractor; {n} nuevos agregados. Pendientes: {estado()}")
    elif argv[0] == "pendientes":
        lang = argv[1]
        fuente, trad = leer("fuente"), leer(lang)
        print(json.dumps({k: fuente[k]["texto"] for k in sorted(fuente) if not (trad.get(k) or "").strip()},
                         ensure_ascii=False, indent=1))
    elif argv[0] == "cargar":
        lang, datos = argv[1], json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        fuente, trad = leer("fuente"), leer(lang)
        malos = [k for k, v in datos.items() if k not in fuente or marcas(v) != marcas(fuente[k]["texto"])
                 or not marcas_validas(v)]
        for k, v in datos.items():
            if k not in malos:
                trad[k] = v
        guardar(lang, trad)
        print(f"{len(datos) - len(malos)} traducciones cargadas en {lang}; {len(malos)} rechazadas: {malos[:20]}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
