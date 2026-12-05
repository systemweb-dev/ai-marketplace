import { test } from 'node:test';
import assert from 'node:assert/strict';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lancar } from '../scripts/pw.mjs';

const cursor = join(dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'cursor.js');

test('cursor so aparece no frame de topo, nao dentro de iframe', async () => {
  const b = await lancar();
  try {
    const ctx = await b.newContext();
    await ctx.addInitScript({ path: cursor });
    await ctx.route('http://app.teste/**', (r) => r.fulfill({ contentType: 'text/html',
      body: r.request().url().endsWith('/frame') ? '<p>dentro</p>' : '<iframe src="/frame"></iframe>' }));
    const page = await ctx.newPage();
    await page.goto('http://app.teste/');
    await page.frames()[1].waitForLoadState();
    const total = (await Promise.all(page.frames().map((f) =>
      f.evaluate(() => document.querySelectorAll('#__sw-cursor').length)))).reduce((a, n) => a + n, 0);
    assert.equal(page.frames().length, 2);
    assert.equal(total, 1);
  } finally { await b.close(); }
});
