# 🟣 Observatorio de Discapacidad — Argentina

**Versión 1.0 · 2026**

API integral sobre discapacidad en Argentina: trámite del CUD (incluida la vinculación optativa con la tarjeta SUBE para transporte gratuito), evidencia médica actualizada desde PubMed y ClinicalTrials, estadísticas oficiales de la Secretaría Nacional de Discapacidad/INDEC, la Pensión No Contributiva por Discapacidad para Protección Social (Ley 27.793 / Decreto 84/2026), el Plan Nacional del Trastorno del Espectro Autista — TEA (Resolución 1115/2026) y tratamientos de vanguardia con disclaimers clínicos.

Deployado en [Railway](https://railway.app). Frontend incluido como Single Page Application en `templates/index.html`.

---

## 📁 Estructura del repositorio

```
discapacidad/
├── main.py                  # App FastAPI: une los routers y sirve la página
├── requirements.txt · Dockerfile · railway.toml · .env.example
├── templates/index.html     # SPA con todas las pestañas
├── scripts/
│   ├── api_*.py             # Un router por tema (ver Módulos)
│   ├── datos_cud.py         # Datos curados: CUD, beneficios, juntas, SUBE, TEA
│   ├── tratamientos_vanguardia.py
│   ├── etl_*.py             # ETL estadístico, médico y de presupuesto
│   ├── scraper_*.py         # Informe ANDIS, juntas y Boletín Oficial
│   ├── control_frescura.py  # Compara la fuente oficial con lo publicado
│   ├── i18n_catalogo.py · i18n_extractor/   # Traducciones ES / EN / FR
│   ├── gen_panel_*.py       # Generan bloques de index.html (no editarlos a mano)
│   └── asistente/           # Buscador de trámites y derechos (sin IA)
├── data/
│   ├── fuentes.json         # De dónde sale cada dato
│   ├── i18n/                # Catálogo de textos en tres idiomas
│   ├── processed/           # Datos que escriben los ETL y scrapers
│   └── raw/                 # Mapas (Georef)
├── manual_usuario*.md       # Manual en español, inglés y francés
├── docs/I18N_COORDINACION.md
├── tests/                   # pytest
└── .github/workflows/       # CI, ETL y controles
```

---

## 🧩 Módulos

### 1. CUD — Certificado Único de Discapacidad (`/api/cud`)

Fuente estática curada desde ANDIS, Ley 22.431, Ley 24.901 y Resolución ANDIS 2520/2024.

| Endpoint | Descripción |
|---|---|
| `GET /api/cud` | Info general del trámite (gratuito, vencimiento y excepciones, normativa) |
| `GET /api/cud/formularios` | Formularios oficiales ANDIS para descargar |
| `GET /api/cud/requisitos` | Requisitos generales |
| `GET /api/cud/requisitos?tipo=motora` | Requisitos por tipo de discapacidad |
| `GET /api/cud/pasos` | 6 pasos del trámite con tiempos estimados |
| `GET /api/cud/beneficios` | Beneficios por categoría (salud, transporte, trabajo…) |
| `GET /api/cud/juntas` | Juntas evaluadoras en las 24 provincias |
| `GET /api/cud/juntas?provincia=CABA` | Junta de una provincia específica |
| `GET /api/cud/faq` | FAQ completo |
| `GET /api/cud/faq?q=vence` | Búsqueda en FAQ por palabra clave |
| `GET /api/cud/consulta-estado` | Cómo consultar el estado del trámite |
| `GET /api/cud/sube` | **Guía completa CUD → SUBE (4 canales, requisitos, FAQ)** |
| `GET /api/cud/sube?canal=online` | Pasos para el canal específico: `online` / `terminal` / `andis` |
| `GET /api/cud/obras-sociales` | Derechos frente a obras sociales (Ley 24.901) |
| `GET /api/cud/tea` | **Plan Nacional del TEA (Resolución 1115/2026): ejes, marco normativo, relación con el CUD** |
| `GET /api/cud/credenciales-tea` | **Credenciales TEA emitidas por municipios/provincias (distintas del CUD nacional)** |
| `GET /api/cud/credenciales-tea?provincia=Buenos Aires` | Credenciales TEA filtradas por provincia |
| `GET /api/cud/credenciales-tea?jurisdiccion=Lanús` | Credenciales TEA filtradas por municipio/jurisdicción (búsqueda parcial) |

---

### 🚌 CUD → SUBE: transporte gratuito

> Vincular el CUD a la SUBE es **optativo**: se puede seguir viajando sin costo mostrando el CUD.

Con la SUBE vinculada hay 100% de descuento en trenes y colectivos de **jurisdicción nacional**, sin mostrar el certificado. Si el CUD incluye acompañante, su pasaje va en la misma tarjeta.

Pasos: registrar la tarjeta a nombre del titular, cargar los 10 dígitos del CUD en «Beneficios» de la cuenta SUBE y activarlo en una terminal automática, la app SUBE o la validadora del colectivo.

Fuente: [Beneficio para personas con CUD](https://www.argentina.gob.ar/sube/terminos-y-condiciones-sitio-oficial-sube/beneficio-para-personas-con-cud). Línea SUBE: 0800-777-7823.

El endpoint `GET /api/cud/sube` devuelve la guía completa.

---

### 🧩 Plan Nacional del Trastorno del Espectro Autista (TEA)

> El Ministerio de Salud aprobó el **Plan Nacional del TEA** mediante la **Resolución 1115/2026** (BO 24/08/2026), en el marco de la Ley 27.043 (Interés Nacional del abordaje del autismo) y su Decreto Reglamentario 777/2019.

**Autoridad de aplicación:** Dirección Nacional de Abordaje Integral de Salud Mental (Ministerio de Salud).

**6 ejes estratégicos:** promoción y prevención · formación de recursos humanos · apoyo integral a personas y familias · investigación e innovación · coordinación intersectorial · diagnóstico epidemiológico.

**Relación con el CUD:** el TEA no es un tipo de discapacidad aparte en el trámite del CUD — se evalúa dentro de la categoría `intelectual` (`GET /api/cud/requisitos?tipo=intelectual`). El plan no modifica esos requisitos; establece lineamientos de política sanitaria (formación, detección temprana, investigación) sobre la base del Consenso de Diagnóstico y Tratamiento aprobado por la Resolución 2641/2019.

El endpoint `GET /api/cud/tea` devuelve el detalle completo: ejes, marco normativo con enlaces oficiales, autoridad de aplicación y su vínculo con el trámite del CUD.

---

### 🪪 Credenciales TEA de municipios y gobiernos provinciales

> Distintas e independientes del CUD nacional (aunque en general lo piden como requisito): son credenciales o carnets locales que suelen otorgar **atención prioritaria en dependencias municipales/provinciales**.

No existe todavía en Argentina un registro nacional único de estas credenciales — cada municipio o provincia que las ofrece define su propio circuito. El endpoint `GET /api/cud/credenciales-tea` reúne una lista **curada y no exhaustiva** de los programas confirmados en una fuente oficial, entre ellos:

| Programa | Jurisdicción | Fuente oficial |
|---|---|---|
| Tarjeta Azul (Programa "Lanús TEAbraza") | Municipio de Lanús (Buenos Aires) | [lanus.gob.ar/TEAbraza](https://www.lanus.gob.ar/TEAbraza) |
| Mi Muni Azul | Municipio de Moreno (Buenos Aires) | Dirección de Políticas Inclusivas |
| Oficina de trámites accesibles TEA/CEA (no es una credencial; circuito adaptado de DNI/pasaporte) | CABA | [buenosaires.gob.ar](https://buenosaires.gob.ar/tramites/oficina-de-tramites-accesibles-personas-con-diversidad-cognitiva-y-autismo-teacea) |

Se puede filtrar por `provincia` y/o `jurisdiccion` (búsqueda parcial). Si tu municipio o provincia tiene un programa similar que no aparece listado, se puede sumar agregando una entrada a `CREDENCIALES_TEA` en `scripts/datos_cud.py` con el mismo formato (requisitos, beneficios, trámite y fuente oficial).

---

### 2. Estadístico — ANDIS / INDEC (`/api`)

ETL automático que descarga datos de ANDIS y Georef (API del Estado).

| Endpoint | Descripción |
|---|---|
| `GET /api/resumen` | Totales nacionales (CUD vigentes, tipos, cobertura) |
| `GET /api/provincias` | Datos de todas las provincias |
| `GET /api/provincias/{nombre}` | Detalle de una provincia |
| `GET /api/evolucion` | Serie temporal de CUD emitidos |
| `GET /api/tipos` | Distribución por tipo de discapacidad |
| `GET /api/caba/comunas` | Datos por comuna de CABA |
| `GET /api/mapa/provincias` | GeoJSON para mapa de prevalencia provincial |
| `GET /api/mapa/caba` | GeoJSON para mapa de comunas CABA |

---

### 3. Médico — PubMed / ClinicalTrials (`/api`)

ETL que consulta PubMed y ClinicalTrials.gov con queries por tipo de discapacidad.

| Endpoint | Descripción |
|---|---|
| `GET /api/articulos` | Artículos científicos recientes |
| `GET /api/articulos/{pmid}` | Detalle de un artículo por PMID |
| `GET /api/ensayos` | Ensayos clínicos activos |
| `GET /api/tratamientos/{tipo}` | Tratamientos por tipo de discapacidad |
| `GET /api/buscar` | Búsqueda libre en PubMed |

#### Búsqueda curada por condición específica (incluye Tourette)

Capa adicional y opcional a los 6 tipos generales de arriba, para buscar evidencia médica por diagnóstico puntual en vez de por categoría amplia.

| Endpoint | Descripción |
|---|---|
| `GET /api/condiciones` | Lista las condiciones específicas disponibles (Tourette, TDAH, síndrome de Down, ELA, esclerosis múltiple, Parkinson, parálisis cerebral, TEA, retinosis pigmentaria, glaucoma, hipoacusia, esquizofrenia, trastorno bipolar, TOC, diabetes tipo 1, fibrosis quística, insuficiencia renal crónica) |
| `GET /api/condiciones/tourette` | Evidencia médica (PubMed en vivo) específica sobre síndrome de Tourette |
| `GET /api/condiciones/{condicion}` | Evidencia médica para cualquier otra condición de la lista |

#### Especialidades médicas (taxonomía en paralelo)

Agrupa las condiciones anteriores por especialidad médica (a qué profesional consultar): neurología, psiquiatría, genética médica, fisiatría, oftalmología, otorrinolaringología, endocrinología, neumología y nefrología.

| Endpoint | Descripción |
|---|---|
| `GET /api/especialidades` | Lista las especialidades médicas disponibles |
| `GET /api/especialidades/neurologia` | Detalle de una especialidad (descripción + condiciones relacionadas, incluye Tourette) |
| `GET /api/especialidades/{especialidad}` | Detalle de cualquier otra especialidad de la lista |

Ninguno de estos endpoints nuevos modifica el comportamiento de `/api/articulos`, `/api/ensayos`, `/api/tratamientos/{tipo}` ni `/api/buscar`.

---

### 4. Vanguardia (`/api/vanguardia`)

Tratamientos de vanguardia con fichas clínicas, estado de aprobación y disclaimers.

| Endpoint | Descripción |
|---|---|
| `GET /api/vanguardia` | Lista todos los tratamientos |
| `GET /api/vanguardia/estados` | Categorías por estado (aprobado / experimental) |
| `GET /api/vanguardia/tipo/{tipo}` | Tratamientos por tipo de discapacidad |
| `GET /api/vanguardia/ficha/{id}` | Ficha completa de un tratamiento |
| `GET /api/vanguardia/resumen` | Resumen estadístico |

---

### 5. Normativa, fuentes y presupuesto

| Endpoint | Descripción |
|---|---|
| `GET /api/boletin` | Normas sobre discapacidad del Boletín Oficial (`q`, `categoria`, `desde`, `hasta`) |
| `GET /api/boletin/novedades` | Normas recientes de aranceles, pensiones y CUD |
| `GET /api/fuentes` | Fuente y antigüedad de cada dato del sitio |
| `GET /api/presupuesto` | Crédito vigente y ejecutado en los programas de discapacidad (Presupuesto Abierto) |
| `POST /api/asistente` | Buscador de trámites y derechos: fragmentos publicados, con su fuente |

### 6. Formularios e idiomas

| Endpoint | Descripción |
|---|---|
| `POST /api/contacto` | Envía el mensaje por correo (5 por visitante y hora, 100 por día) |
| `POST /api/encuesta-comuna07` | Envía la encuesta de la Comuna 7 (30 y 200) |
| `GET /i18n/{es,en,fr}.json` | Textos de la interfaz; ver `docs/I18N_COORDINACION.md` |

---

## 🚀 Correr en local

### 1. Clonar y crear entorno

```bash
git clone https://github.com/Viny2030/discapacidad.git
cd discapacidad
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configurar variables de entorno

```bash
cp .env.example .env
# Editar .env si necesitás la API key de PubMed
```

### 3. Levantar el servidor

```bash
uvicorn main:app --reload --port 8001
```

- **Sitio:** `http://localhost:8001`
- **Docs interactivas (Swagger):** apagadas por seguridad; para verlas en local, arrancar con
  `ENABLE_API_DOCS=1 uvicorn main:app --reload --port 8001` y abrir `http://localhost:8001/docs`
- **Health check:** `http://localhost:8001/health`

### 4. Correr tests

```bash
pytest tests/ -v
```

---

## 🔑 Variables de entorno

| Variable | Requerida | Descripción |
|---|---|---|
| `PORT` | No (default `8001`) | Puerto del servidor |
| `PUBMED_API_KEY` | No | API key de NCBI — aumenta el rate limit de 3 a 10 req/s. Gratis en [ncbi.nlm.nih.gov/account](https://www.ncbi.nlm.nih.gov/account/) |
| `ENVIRONMENT` | No (default `production`) | `production` o `development` |
| `GMAIL_USER` / `GMAIL_APP_PASSWORD` | Para los formularios | Cuenta de Gmail que envía y su contraseña de aplicación |
| `CONTACT_EMAIL_TO` | Para el contacto | Dirección que recibe las consultas |
| `GOOGLE_FILENAME` / `GOOGLE_CONTENT` | No | Verificación de Google Search Console |
| `ENABLE_API_DOCS` | No | `1` muestra `/docs` (solo en local) |
| `RAILWAY_URL` | Solo en producción | URL pública para el health check automático (secret en GitHub Actions) |

---

## ⚙️ Workflows — GitHub Actions

| Workflow | Archivo | Frecuencia | Qué hace |
|---|---|---|---|
| **CI** | `ci.yml` | Cada push y PR a `main` | Instala dependencias, corre pytest, verifica imports críticos |
| **ETL Estadístico** | `etl_estadistico.yml` | Lunes 06:00 UTC | Lee ANDIS, juntas y presupuesto, genera los CSV y hace commit automático a `data/` |
| **ETL Médico** | `etl_medico.yml` | Miércoles 06:00 UTC | Descarga artículos PubMed y ensayos ClinicalTrials, hace commit automático |
| **Boletín Oficial** | `boletin_diario.yml` | Días hábiles 11:30 UTC | Lee el PDF oficial de la sección primera y guarda las normas sobre discapacidad |
| **Frescura de datos** | `frescura_datos.yml` | Día 1 de cada mes | Compara el informe de ANDIS y producción con el repositorio; abre un issue si no coinciden |
| **Traducciones** | `control_traducciones.yml` | Miércoles 13:00 UTC | Recorre el sitio en EN y FR y abre un issue si queda texto sin traducir |
| **Health Check** | `health_check.yml` | Diario 10:00 UTC | Verifica `/health`, el commit desplegado y 5 endpoints críticos en producción |

Los workflows de ETL también se pueden disparar manualmente desde la pestaña **Actions** de GitHub (`workflow_dispatch`).

Para el health check, configurar el secret `RAILWAY_URL` en **Settings → Secrets → Actions**.

---

## 🔧 Deploy en Railway

El repositorio incluye `railway.toml` con la configuración necesaria. El `Dockerfile` corre el ETL estadístico durante el build para que los datos estén disponibles desde el primer request.

---

## 📄 Normativa y fuentes

- Ley 22.431 — Sistema de Protección Integral de los Discapacitados
- Ley 24.901 — Sistema de Prestaciones Básicas
- Ley 27.793 — Emergencia Nacional en Discapacidad
- Decreto 84/2026 (Anexo I y Anexo II) — Reglamentación de la Ley 27.793 y nuevas normas de la Pensión No Contributiva por Discapacidad para Protección Social
- Resolución ANDIS 2520/2024 — prórroga única de los CUD con vencimiento en 2025
- Resolución CNRT 1018/2018 — Beneficio SUBE para personas con discapacidad
- Ley 27.043 y Decreto Reglamentario 777/2019 — Interés Nacional del abordaje integral e interdisciplinario del TEA
- Resolución 2641/2019 (Ministerio de Salud) — Consenso sobre Diagnóstico y Tratamiento de Personas con TEA
- Resolución 1115/2026 (Ministerio de Salud) — Plan Nacional del Trastorno del Espectro Autista (TEA)
- [Municipio de Lanús — Programa TEAbraza / Tarjeta Azul](https://www.lanus.gob.ar/TEAbraza)
- Municipio de Moreno — Dirección de Políticas Inclusivas (Mi Muni Azul)
- [GCBA — Oficina de trámites accesibles TEA/CEA](https://buenosaires.gob.ar/tramites/oficina-de-tramites-accesibles-personas-con-diversidad-cognitiva-y-autismo-teacea)
- [Secretaría Nacional de Discapacidad](https://www.argentina.gob.ar/andis) (ex ANDIS, Ministerio de Salud) — datos estadísticos y tramitación
- [SUBE](https://www.sube.gob.ar) — registro del beneficio de transporte
- [PubMed](https://pubmed.ncbi.nlm.nih.gov) / [ClinicalTrials.gov](https://clinicaltrials.gov) — evidencia médica
- [API Georef](https://georef-ar-api.readthedocs.io) — polígonos provinciales

---

## 👤 Autor

**Vicente Humberto Monteverde**
Investigador en políticas públicas y transparencia — Argentina

---

*Proyecto de acceso libre. Los datos médicos son informativos y no reemplazan consulta profesional.*
