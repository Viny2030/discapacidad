// Recorrido común del sitio para las herramientas de idioma (extraer.mjs y revisar.mjs):
// abre el sitio en un navegador sin ventana, muestra cada pestaña y subpestaña, aprieta sus
// botones internos (píldoras de Tratamientos, subpestañas) y recorre sus selectores.
// En cada estado llama a `alVisitar(nombreDelPanel)`.
import { chromium } from 'playwright';

export async function abrir(base, lang) {
  const opciones = { headless: true };
  if (process.env.CHROME) opciones.executablePath = process.env.CHROME;   // un Chrome ya instalado
  const browser = await chromium.launch(opciones);
  const page = await browser.newPage({ locale: 'es-AR' });
  await page.addInitScript(l => {
    window.__enVuelo = 0;
    const f = window.fetch;
    window.fetch = (...a) => { window.__enVuelo++; return f(...a).finally(() => { window.__enVuelo--; }); };
    try { localStorage.setItem('site-lang', l); } catch (e) {}
  }, lang);
  page.on('dialog', d => d.dismiss());
  await page.goto(base + '/?lang=' + lang, { waitUntil: 'load' });
  await quieto(page, 1500);
  return { browser, page };
}

// Espera a que no queden pedidos a la API en curso.
export async function quieto(page, ms = 400) {
  await page.waitForTimeout(ms);
  for (let i = 0; i < 80; i++) {
    if (await page.evaluate(() => window.__enVuelo === 0)) break;
    await page.waitForTimeout(250);
  }
  await page.waitForTimeout(200);
}

// Botones que cambian el contenido dentro de un panel (no navegan ni cambian de idioma).
const INTERNOS = '[data-trat], [data-tab], [data-am-sub], .trat-pill';

export async function recorrer(page, alVisitar, { selectores = true } = {}) {
  await alVisitar('global');
  const paneles = await page.evaluate(() => Array.from(document.querySelectorAll('.panel')).map(p => p.id.replace('panel-', '')));
  for (const nombre of paneles) {
    await page.evaluate(n => mostrarPanel(n), nombre);
    await quieto(page, 1200);
    await page.evaluate(n => document.querySelectorAll('#panel-' + n + ' details').forEach(d => { d.open = true; }), nombre);
    await alVisitar(nombre);

    const internos = await page.evaluate(([n, sel]) => document.querySelectorAll('#panel-' + n + ' ' + sel.split(', ').join(', #panel-' + n + ' ')).length, [nombre, INTERNOS]);
    for (let i = 0; i < internos; i++) {
      await page.evaluate(([n, sel, i]) => {
        const b = document.querySelectorAll('#panel-' + n + ' ' + sel.split(', ').join(', #panel-' + n + ' '))[i];
        if (b) b.click();
      }, [nombre, INTERNOS, i]);
      await quieto(page, 400);
      await alVisitar(nombre);
    }

    if (!selectores) continue;
    const selects = await page.evaluate(n => Array.from(document.querySelectorAll('#panel-' + n + ' select'))
      .filter(s => !s.multiple && s.id).map(s => [s.id, Array.from(s.options).map(o => o.value)]), nombre);
    for (const [id, valores] of selects) {
      for (const v of valores.slice(0, 40)) {
        await page.evaluate(([id, v]) => {
          const s = document.getElementById(id);
          s.value = v;
          s.dispatchEvent(new Event('change', { bubbles: true }));
          s.dispatchEvent(new Event('input', { bubbles: true }));
        }, [id, v]);
        await quieto(page, 250);
        // botones de cálculo / comparación de esta pestaña
        await page.evaluate(n => {
          document.querySelectorAll('#panel-' + n + ' button[onclick]').forEach(b => {
            if (/calcular|comparar/i.test(b.getAttribute('onclick'))) b.click();
          });
        }, nombre);
        await quieto(page, 250);
        await alVisitar(nombre);
      }
    }
    process.stderr.write('.');
  }
  process.stderr.write('\n');
}
