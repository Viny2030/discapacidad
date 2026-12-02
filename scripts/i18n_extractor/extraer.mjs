// Extractor del catálogo de textos: recorre el sitio en español y junta las unidades traducibles
// con la MISMA regla que usa el motor de idioma del navegador (I18N.unidades / serializar).
// Encuentra lo que el HTML no tiene escrito: lo que arma el JavaScript y lo que llega de la API.
//
//   cd scripts/i18n_extractor && npm install && npx playwright install chromium && cd ../..
//   uvicorn main:app --port 8011 &
//   node scripts/i18n_extractor/extraer.mjs http://127.0.0.1:8011 catalogo.json
//   python -m scripts.i18n_catalogo importar catalogo.json
import fs from 'node:fs';
import { abrir, recorrer } from './recorrer.mjs';

const BASE = process.argv[2] || 'http://127.0.0.1:8011';
const OUT = process.argv[3] || 'catalogo.json';

// Contenido vivo que no se cataloga: el directorio oficial de juntas (nombres y direcciones).
// Los artículos de PubMed, los ensayos y las normas del Boletín ya vienen marcados con translate="no"
// (antes se descartaba toda tarjeta con un enlace a PubMed, y eso dejaba afuera tarjetas propias
// del sitio, como Terapia de Espejo en Tratamientos).
const VIVO = ['.list-item[data-busqueda]'];

const { browser, page } = await abrir(BASE, 'es');
const catalogo = new Map();   // clave -> {lang, zonas:Set}

async function juntar(zonaPanel) {
  const sel = zonaPanel === 'global' ? null : '#panel-' + zonaPanel;
  const items = await page.evaluate(([sel, VIVO]) => {
    const out = [];
    const raiz = sel ? document.querySelector(sel) : document.body;
    if (!raiz) return out;
    const vivo = n => {
      const e = n.nodeType === 1 ? n : n.parentElement;
      if (!e) return false;
      if (VIVO.some(v => e.closest(v))) return true;
      // ya traducido por el motor (p. ej. "Acerca de", escrita en inglés, mostrada en español):
      // su texto de origen ya está en el catálogo; lo que se ve ahora es la traducción
      const marcado = e.closest('[data-i18n-l]');
      if (marcado && marcado.getAttribute('lang') === I18N.actual) return true;
      return false;
    };
    const zona = n => { const e = (n.nodeType === 1 ? n : n.parentElement); const p = e && e.closest('.panel'); return p ? p.id.replace('panel-', '') : 'global'; };
    I18N.unidades(raiz, (tipo, n) => {
      if (vivo(n)) return;
      if (tipo === 'el') out.push([I18N.serializar(n).clave, I18N.idiomaOrigen(n), zona(n)]);
      else if (tipo === 'txt') out.push([I18N.claveTexto(n.nodeValue).clave, I18N.idiomaOrigen(n), zona(n)]);
      else ['title', 'aria-label', 'placeholder', 'alt'].forEach(a => {
        if (n.hasAttribute(a)) out.push([I18N.claveTexto(n.getAttribute(a)).clave, I18N.idiomaOrigen(n), zona(n)]);
      });
    });
    return out.filter(([c]) => /\p{L}/u.test(c.replace(/<\/?\d+\/?>|\{\d+\}/g, '')));
  }, [sel, VIVO]);
  for (const [clave, lang, zona] of items) {
    if (!catalogo.has(clave)) catalogo.set(clave, { lang, zonas: new Set() });
    catalogo.get(clave).zonas.add(zona);
  }
}

catalogo.set(await page.title(), { lang: 'es', zonas: new Set(['global']) });
await recorrer(page, juntar);
await juntar('global');

const salida = {};
for (const [clave, v] of catalogo) salida[clave] = { lang: v.lang, zonas: Array.from(v.zonas).sort() };
fs.writeFileSync(OUT, JSON.stringify(salida, null, 1));
console.log('unidades:', catalogo.size);
await browser.close();
