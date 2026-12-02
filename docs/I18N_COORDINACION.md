# Idiomas del sitio (ES / EN / FR): cómo funciona y cómo mantenerlo sincronizado

## Cómo funciona

- **El HTML no se duplica.** `templates/index.html` está escrito en español (la pestaña
  *Acerca de* está en inglés y lleva `lang="en"`). Ese texto es el **origen**.
- **Las traducciones viven en `data/i18n/`**, con las mismas claves en los tres idiomas:
  - `fuente.json`: `{clave: {"texto": texto de origen, "lang": "es"|"en", "zonas": [pestañas]}}`
  - `es.json`, `en.json`, `fr.json`: `{clave: traducción}`
  - La clave es un hash del texto de origen. Si alguien cambia un texto en español, la
    clave cambia y la traducción vieja deja de usarse: el cambio no puede quedar
    "a medias" sin que se note.
- `GET /i18n/{es|en|fr}.json` (`scripts/api_i18n.py`) arma `{texto de origen: traducción}`.
- En el navegador, el bloque **IDIOMA** al final de `index.html` (`I18N`) traduce cada
  bloque de texto, los `title`, `aria-label`, `placeholder` y `alt`, y también lo que las
  pestañas cargan después desde la API (lo vigila con un `MutationObserver`).
- **Fallback a español automático:** si falta una traducción, se muestra el texto de
  origen y se le pone `lang="es"`, para que la voz y los lectores de pantalla lo
  pronuncien en español.
- **Números:** nunca se escriben en las traducciones. En el texto aparecen como `{0}`, `{1}`…
  y se completan con el valor que trae la página (que sale de su fuente única: la API y
  los archivos de `data/processed/`). Las etiquetas en línea (negrita, enlaces) aparecen
  como `<0>…</0>`; la traducción debe conservar las mismas marcas (puede reordenarlas).
- **Un solo selector:** los botones `ES | EN | FR` (encabezado, portada y Manual) llaman a
  `I18N.setIdioma(lang)`, que en un solo paso:
  1. traduce la interfaz, la portada y todas las pestañas;
  2. cambia `<html lang>`;
  3. emite el evento `idioma-cambiado`, que **corta la lectura en voz alta en curso** y
     hace que el Manual muestre su bloque del idioma elegido.
  El idioma se guarda en `localStorage['site-lang']`; también se puede forzar con `?lang=en`.
- **Voz:** «Escuchar esta página» lee cada bloque con una voz de **su** idioma (atributo
  `lang` más cercano). Lo traducido se lee con voz inglesa o francesa; lo que quedó en
  español (directorio de juntas, artículos de PubMed, Boletín Oficial del día, textos sin
  traducir) se lee con voz española. Preferencias de voz en `VOZ_PREFERIDA`.
- **Qué no se traduce a propósito** (contenido vivo o nombres propios, queda en su idioma y
  marcado): artículos de PubMed y ensayos, normas del Boletín Oficial del día, directorio
  oficial de juntas evaluadoras (nombres y direcciones).
- **El Manual** se genera con `scripts/gen_panel_manual.py`, que ya tiene un bloque por
  idioma (`TEXTOS`, `MANUAL_TABS`, `GRAPH_TEXT`). Los nombres de pestaña de cada idioma
  tienen que ser los mismos que el menú traducido en `en.json` / `fr.json`.

## Checklist: cada vez que se agrega o edita contenido

- [ ] **Texto nuevo o editado en el HTML** → `python -m scripts.i18n_catalogo estatico`
      (agrega las claves nuevas a los cuatro archivos, con EN y FR vacíos).
- [ ] **Texto que arma el JavaScript o que viene de la API** (no está escrito en el HTML) →
      correr el extractor del navegador (abajo) y `python -m scripts.i18n_catalogo importar catalogo.json`.
- [ ] **Traducir** lo pendiente:
      `python -m scripts.i18n_catalogo pendientes en > pend_en.json` (ídem `fr`), completar los
      valores y cargarlos con `python -m scripts.i18n_catalogo cargar en pend_en.json`.
      `cargar` rechaza las traducciones que pierden o inventan marcas `<0>` / `{0}`.
- [ ] **Francés:** lo revisan usuarios francófonos; ante la duda, preferir la forma más
      clara y registrar el término en el glosario de abajo para usarlo igual en todo el sitio.
- [ ] **Nombres propios, leyes y siglas** (ANDIS, CUD, SUBE, Ley 22.431, nombres de
      organismos) se mantienen; se explica entre paréntesis la primera vez si hace falta.
- [ ] **Ninguna cifra escrita a mano** en una traducción ni en la portada: los números
      salen de la API.
- [ ] **Manual:** si cambia una pestaña o una función, editar los tres bloques de
      `scripts/gen_panel_manual.py` y correr `python -m scripts.gen_panel_manual`.
- [ ] **Audio:** si se agrega una función de sonido nueva, que lea el idioma del atributo
      `lang` del bloque (como `segmentosDelPanelActivo`) y escuche `idioma-cambiado`.
- [ ] `python -m scripts.i18n_catalogo estado` debe dar `en: 0, fr: 0` pendientes, y `pytest` en verde
      (`tests/test_i18n.py` verifica que las tres listas tengan las mismas claves, que no haya
      vacíos, que las marcas coincidan y que todo texto del HTML esté en el catálogo).
- [ ] Probar en el navegador: cambiar ES → EN → FR en la portada y en la pestaña editada,
      y usar «Escuchar esta página» en los tres idiomas.

## Extractor del navegador (textos dinámicos)

Necesita Node y `playwright-core` (no es dependencia del sitio, solo una herramienta):

```bash
cd scripts/i18n_extractor && npm install && cd ../..
uvicorn main:app --port 8011 &           # el sitio corriendo en local
node scripts/i18n_extractor/extraer.mjs http://127.0.0.1:8011 catalogo.json
python -m scripts.i18n_catalogo importar catalogo.json
```

Abre cada pestaña y subpestaña, recorre sus selectores (provincia, tipo, etc.) y junta los
textos con la misma regla que usa el navegador para traducir. Si un texto nuevo no se
traduce, `I18N.faltantes()` en la consola del navegador lista lo que le faltó.

## Glosario (usar siempre la misma traducción)

| Español | English | Français |
|---|---|---|
| Certificado Único de Discapacidad (CUD) | Single Disability Certificate (CUD) | Certificat unique de handicap (CUD) |
| persona con discapacidad | person with a disability | personne handicapée |
| discapacidad | disability | handicap |
| junta evaluadora | assessment board | commission d'évaluation |
| obra social | union health insurer (obra social) | mutuelle syndicale (obra social) |
| prepaga | private health plan (prepaga) | assurance santé privée (prepaga) |
| Pensión No Contributiva (PNC) | non-contributory pension (PNC) | pension non contributive (PNC) |
| Boletín Oficial | Official Gazette | Bulletin officiel |
| Ley 22.431 | Law 22.431 | loi 22.431 |
| Ciudad de Buenos Aires (CABA) | Buenos Aires City (CABA) | ville de Buenos Aires (CABA) |
| cupo laboral | employment quota | quota d'emploi |
| prestaciones | benefits / services | prestations |
| trámite | procedure | démarche |
| Portada / Inicio | Welcome / Home | Bienvenue / Accueil |
| Calculadora | Calculator | Simulateur |
| Condiciones | Conditions | Conditions de santé |
| Hogares | Residential homes | Foyers d'hébergement |
| Inclusión Laboral | Employment | Inclusion professionnelle |
| Normativa | Regulations | Réglementation |
| Derechos y Trámites | Rights and procedures | Droits et démarches |
| Escuchar esta página | Listen to this page | Écouter cette page |
| Contenido pendiente de revisión profesional | Content pending professional review | Contenu en attente de relecture professionnelle |
