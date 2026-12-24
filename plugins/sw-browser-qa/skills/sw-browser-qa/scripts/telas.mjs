// Abre cada rota sem janela e conta o que a tela tem, para o agente escrever o mapa do sistema.
import { limpar } from './deps.mjs';
import { TELAS } from './executor.mjs';

// status da página aberta. Erro depois de a resposta chegar (4xx/5xx sem corpo, ou imagem que estoura o tempo) não
// apaga a resposta: vale o status que chegou; sem resposta nenhuma, relança
async function ir(page, url) {
  let status = null;
  const ouvir = (r) => { if (r.request().isNavigationRequest() && r.frame() === page.mainFrame()) status = r.status(); };
  page.on('response', ouvir);
  try {
    await page.goto(url);
  } catch (e) {
    if (status === null) throw e;
  } finally {
    page.off('response', ouvir);
  }
  return status;
}

// /clientes/{id}: abre /clientes e segue o primeiro link do mesmo site que casa com /clientes/<algo>
async function resolver(page, rota, alvo) {
  if (!rota.includes('{')) return new URL(rota, alvo).href;
  const lista = rota.slice(0, rota.indexOf('{')).replace(/\/$/, '') || '/';
  const padrao = new RegExp(`^${rota.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/\{[^}]+\}/g, '[^/]+')}/?$`);
  if ((await ir(page, new URL(lista, alvo).href)) >= 400) return null;
  const origem = new URL(alvo).origin;
  const hrefs = await page.$$eval('a[href]', (as) => as.map((a) => a.href));
  return hrefs.find((h) => new URL(h).origin === origem && padrao.test(new URL(h).pathname)) ?? null;
}

export const ler = (page) => page.evaluate(() => {
  const unicos = (xs, n) => [...new Set(xs.map((x) => (x || '').trim()).filter(Boolean))].slice(0, n);
  const rotulo = (el) => (el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"]`)?.textContent) || el.name || el.placeholder || el.id;
  return {
    titulo: document.title || document.querySelector('h1')?.textContent.trim() || '',
    botoes: unicos([...document.querySelectorAll('button, [role=button], input[type=submit]')]
      .map((b) => b.textContent || b.value || b.getAttribute('aria-label')), 20),
    links: unicos([...document.querySelectorAll('a[href]')].filter((a) => a.origin === location.origin).map((a) => a.pathname), 30),
    campos: unicos([...document.querySelectorAll('input:not([type=hidden]):not([type=submit]), select, textarea')].map(rotulo), 20),
  };
});

export async function lerTelas(browser, rotas, { alvo, sessao, tempo }) {
  const ctx = await browser.newContext({ ...TELAS.desktop(false), ...(sessao ? { storageState: sessao } : {}) });
  const page = await ctx.newPage();
  page.setDefaultTimeout(tempo);
  const telas = [];
  for (const rota of rotas) {
    const r = { rota, url: null, abriu: false, status: null };
    try {
      r.url = await resolver(page, rota, alvo);
      if (!r.url) {
        telas.push({ ...r, motivo: 'precisa de id' });
        continue;
      }
      r.status = await ir(page, r.url);
      const final = new URL(page.url()).pathname;
      if (r.status >= 400) telas.push({ ...r, motivo: `respondeu ${r.status}` });
      else if (final !== new URL(r.url).pathname) telas.push({ ...r, motivo: `redirecionou para ${final}` });
      else telas.push({ ...r, abriu: true, ...(await ler(page)) });
    } catch (e) {
      telas.push({ ...r, motivo: limpar(e.message) });
    }
  }
  await ctx.close();
  return telas;
}
