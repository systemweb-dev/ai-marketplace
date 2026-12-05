import { test } from 'node:test';
import assert from 'node:assert/strict';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lancar } from '../scripts/pw.mjs';

const aqui = dirname(fileURLToPath(import.meta.url));

test('holofote escurece em volta do elemento, mostra o balao e some depois', async () => {
  const b = await lancar();
  try {
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.setContent('<main style="padding:200px"><button id="salvar">Salvar</button></main>');
  await p.addScriptTag({ path: join(aqui, '..', 'scripts', 'holofote.js') });

  await p.evaluate(() => window.__swHolofote(document.getElementById('salvar'), 'Salve aqui', 600));
  const durante = await p.evaluate(() => ({
    overlay: !!document.getElementById('__sw-holofote'),
    balao: document.querySelector('#__sw-holofote .__sw-balao')?.textContent,
  }));
  await p.waitForTimeout(1100);
  const depois = await p.evaluate(() => !!document.getElementById('__sw-holofote'));

  assert.deepEqual(durante, { overlay: true, balao: 'Salve aqui' });
  assert.equal(depois, false);
  } finally { await b.close(); }
});

test('holofote fica abaixo do cursor e o furo acompanha o elemento quando a pagina rola', async () => {
  const b = await lancar();
  try {
    const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
    await p.route('http://holofote.test/', (rota) => rota.fulfill({ contentType: 'text/html',
      body: '<main style="padding:1500px 200px"><button id="salvar">Salvar</button></main>' }));
    await p.goto('http://holofote.test/');
    await p.addScriptTag({ path: join(aqui, '..', 'scripts', 'cursor.js') });
    await p.addScriptTag({ path: join(aqui, '..', 'scripts', 'holofote.js') });

    await p.evaluate(() => window.__swHolofote(document.getElementById('salvar'), 'Salve aqui', 3000));
    await p.evaluate(() => window.scrollBy(0, 150));
    await p.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
    const r = await p.evaluate(() => {
      const el = document.getElementById('salvar').getBoundingClientRect();
      const furo = document.querySelector('#__sw-holofote .__sw-furo').getBoundingClientRect();
      const z = (id) => Number(getComputedStyle(document.getElementById(id)).zIndex);
      return { dx: furo.left - (el.left - 8), dy: furo.top - (el.top - 8), dw: furo.width - (el.width + 16),
        dh: furo.height - (el.height + 16), holofote: z('__sw-holofote'), cursor: z('__sw-cursor') };
    });

    for (const k of ['dx', 'dy', 'dw', 'dh']) assert.ok(Math.abs(r[k]) <= 1, `${k}=${r[k]}`);
    assert.ok(r.holofote < r.cursor, `holofote ${r.holofote} >= cursor ${r.cursor}`);
  } finally { await b.close(); }
});
