// Control de traducciones: abre el sitio en inglés y en francés, recorre todas las pestañas y
// lista dos problemas en lo que se ve en pantalla:
//   - "sin traducción": texto en español que no está en el catálogo (texto nuevo, o que cambió
//      con una actualización de datos);
//   - "no aplicada": el catálogo SÍ tiene la traducción pero la página siguió mostrando el español
//      (un error del motor de idioma; I18N.faltantes() no lo detecta).
// Lo que es contenido vivo y queda en su idioma a propósito (PubMed, Boletín Oficial, directorio de
// juntas) no se cuenta. Sale con código 1 si encuentra algo.
//
//   node scripts/i18n_extractor/revisar.mjs https://discapacidad.viny2030.com.ar informe.md
import fs from 'node:fs';
import { abrir, recorrer } from './recorrer.mjs';

const BASE = process.argv[2] || 'http://127.0.0.1:8011';
const OUT = process.argv[3] || '';
const IDIOMAS = (process.env.IDIOMAS || 'en,fr').split(',');
const VIVO = ['.list-item[data-busqueda]'];

const resultado = {};
for (const lang of IDIOMAS) {
  const { browser, page } = await abrir(BASE, lang);
  // no gastar la cuota diaria del servicio de traducción: el control no pide resúmenes en francés
  await page.route('**/api/traduccion/**', r => r.fulfill({ json: { texto: '' } }));
  await page.evaluate(async l => {
    const dic = await (await fetch('/i18n/' + l + '.json')).json();
    // cifras -> #, sin mayusculas ni espacio antes de %: la traduccion puede escribir cifras que el
    // original no tiene ("24 heures sur 24", "trisomie 21") o cambiar mayusculas ("loi" / "Loi")
    const norm = s => s.replace(/\s+/g, ' ').trim().replace(/\{\d+\}/g, '#')
      .replace(/(?<![<\/])\d+(?:[.,:\/]\d+)*(?!\/?>)/g, '#').replace(/ %/g, '%').toLowerCase();
    window.__rev = { origen: new Set(Object.keys(dic)), traducido: new Set(Object.values(dic).map(norm)), norm };
  }, lang);
  const faltan = new Map(), noAplicadas = new Map();
  const anotar = (m, clave, zona) => { if (!m.has(clave)) m.set(clave, new Set()); m.get(clave).add(zona); };

  await recorrer(page, async zona => {
    const items = await page.evaluate(([zona, VIVO]) => {
      const raiz = zona === 'global' ? document.body : document.getElementById('panel-' + zona);
      const out = [];
      if (!raiz) return out;
      const visible = e => !!(e && (e.offsetParent || e.getClientRects().length));
      I18N.unidades(raiz, (tipo, n) => {
        if (tipo === 'attr') return;
        const e = n.nodeType === 1 ? n : n.parentElement;
        if (!visible(e) || VIVO.some(v => e.closest(v))) return;
        const clave = tipo === 'el' ? I18N.serializar(n).clave : I18N.claveTexto(n.nodeValue).clave;
        if (!/\p{L}/u.test(clave.replace(/<\/?\d+\/?>|\{\d+\}/g, ''))) return;
        const p = e.closest('.panel');
        const z = p ? p.id.replace('panel-', '') : 'global';
        if (I18N.idiomaOrigen(n) === I18N.actual) return;           // escrito ya en este idioma
        if (window.__rev.traducido.has(window.__rev.norm(clave))) return;   // traducido
        out.push([window.__rev.origen.has(clave) ? 'no_aplicada' : 'falta', clave, z]);
      });
      return out;
    }, [zona, VIVO]);
    for (const [tipo, clave, z] of items) anotar(tipo === 'falta' ? faltan : noAplicadas, clave, z);
  });
  await browser.close();
  resultado[lang] = { faltan, noAplicadas };
}

let md = '# Control de traducciones\n\nSitio: ' + BASE + '\n';
let total = 0;
for (const [lang, { faltan, noAplicadas }] of Object.entries(resultado)) {
  total += faltan.size + noAplicadas.size;
  md += `\n## ${lang.toUpperCase()}: ${faltan.size} sin traducción, ${noAplicadas.size} con traducción no aplicada\n`;
  const lista = (titulo, m) => {
    if (!m.size) return;
    md += `\n### ${titulo}\n\n`;
    for (const [clave, zonas] of m) md += `- \`${[...zonas].join(', ')}\` ${clave.slice(0, 300).replace(/`/g, "'")}\n`;
  };
  lista('Traducción disponible pero no aplicada (error del motor de idioma)', noAplicadas);
  lista('Sin traducción (agregar al catálogo: ver docs/I18N_COORDINACION.md)', faltan);
}
md += total ? '' : '\nTodo traducido.\n';
if (OUT) fs.writeFileSync(OUT, md);
console.log(md);
process.exit(total ? 1 : 0);
