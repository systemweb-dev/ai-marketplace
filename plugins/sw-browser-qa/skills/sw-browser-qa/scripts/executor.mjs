// Executor: roda um fluxo numa tela e devolve o que aconteceu. Headless; com `ver`, numa janela para o usuário assistir.
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { dep, erro } from './deps.mjs';
import { expandir } from './fluxos.mjs';

const TELAS = {
  // com janela, a página tem o tamanho da janela maximizada: nada cortado na tela de quem assiste
  desktop: (ver) => (ver ? { viewport: null } : { viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 }),
  mobile: () => dep('playwright').devices['iPhone 15'],
};

export const telasDe = (tela) => (tela === 'ambas' ? ['desktop', 'mobile'] : [tela]);
export const opcoesDoChrome = (ver) => (ver
  ? { channel: 'chrome', headless: false, slowMo: 500, args: ['--start-maximized'] }
  : { channel: 'chrome', headless: true });
export const abrirBrowser = (ver = false) => dep('playwright').chromium.launch(opcoesDoChrome(ver));

// primeira linha da mensagem do Playwright, sem as cores do terminal
export const limpar = (msg) => msg.split('\n')[0].replace(/\x1b\[[0-9;]*m/g, '');
const falha = (motivo, msg, extra = {}) => Object.assign(new Error(msg), { motivo, ...extra });

async function achar(page, seletor, ver) {
  const el = page.locator(seletor).first();
  try {
    await el.waitFor({ state: 'visible' });
  } catch {
    throw falha('seletor', `não achei ${seletor}`);
  }
  // contorno no elemento antes da ação, para quem assiste saber onde o fluxo vai mexer
  if (ver) await el.evaluate((n) => { n.style.outline = '3px solid #e11d48'; n.style.outlineOffset = '2px'; }).catch(() => {});
  return el;
}

async function conferir(page, [criterio, valor]) {
  const esperas = {
    texto: [() => page.getByText(valor).first().waitFor(), `o texto "${valor}" não apareceu`],
    seletor: [() => page.locator(valor).first().waitFor(), `${valor} não apareceu`],
    url: [() => page.waitForURL((u) => u.href.includes(valor)), `a URL não chegou em ${valor}`],
    ausente: [() => page.locator(valor).first().waitFor({ state: 'hidden' }), `${valor} continua na tela`],
  };
  const [espera, msg] = esperas[criterio];
  try {
    await espera();
  } catch {
    throw falha('conferir', msg);
  }
}

async function executar(page, passo, alvo, ver) {
  const ache = (s) => achar(page, s, ver);
  const [verbo, arg] = Object.entries(passo)[0];
  if (verbo === 'abrir') {
    let resposta;
    try {
      resposta = await page.goto(new URL(arg, alvo).href);
    } catch (e) {
      // só erro de rede (conexão recusada, host inexistente) é alvo fora do ar; demora é `tempo`
      const foraDoAr = /net::ERR_/.test(e.message);
      throw falha(foraDoAr ? 'navegacao' : 'tempo', `não abriu ${arg}: ${limpar(e.message)}`, { foraDoAr });
    }
    if (resposta && resposta.status() >= 400) throw falha('navegacao', `${arg} respondeu ${resposta.status()}`);
  } else if (verbo === 'clicar') await (await ache(arg)).click();
  else if (verbo === 'passar') await (await ache(arg)).hover();
  else if (verbo === 'preencher') for (const [s, v] of Object.entries(arg)) await (await ache(s)).fill(String(v));
  else if (verbo === 'selecionar') for (const [s, v] of Object.entries(arg)) await (await ache(s)).selectOption(String(v));
  else if (verbo === 'esperar') await (typeof arg === 'number' ? page.waitForTimeout(arg * 1000) : ache(arg));
  else if (verbo === 'rolar') await (typeof arg === 'number' ? page.mouse.wheel(0, arg) : (await ache(arg)).scrollIntoViewIfNeeded());
  else if (verbo === 'tecla') await page.keyboard.press(arg);
  else await conferir(page, Object.entries(arg)[0]);
}

const largura = (page) => page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth])
  .catch(() => [0, 0]);

export async function rodarFluxo(browser, fluxo, { alvo, tela, sessao, pasta, rodada, tempo, ver = false }) {
  const ctx = await browser.newContext({ ...TELAS[tela](ver), ...(sessao ? { storageState: sessao } : {}) });
  const page = await ctx.newPage();
  page.setDefaultTimeout(tempo);
  const r = { fluxo: fluxo.nome, tela, ok: true, console: [], rede: [], estouros: [] };
  // a falha de recurso já sai em `rede`; no console seria duplicada
  page.on('console', (m) => {
    if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) r.console.push(m.text());
  });
  page.on('pageerror', (e) => r.console.push(e.message));
  page.on('response', (resp) => {
    if (resp.status() >= 400 && !resp.url().endsWith('/favicon.ico')) r.rede.push(`${resp.status()} ${resp.request().method()} ${resp.url()}`);
  });
  let atual = 0;
  try {
    for (const passo of fluxo.passos) {
      atual += 1;
      await executar(page, expandir(passo, rodada), alvo, ver);
      const [rolagem, visivel] = await largura(page);
      if (rolagem > visivel && !r.estouros.some((e) => e.url === page.url())) {
        r.estouros.push({ passo: atual, url: page.url(), largura: rolagem, tela: visivel });
      }
    }
  } catch (e) {
    const print = `${fluxo.nome.normalize('NFD').replace(/[^A-Za-z0-9]+/g, '-').toLowerCase()}-${tela}-passo${atual}.png`;
    Object.assign(r, { ok: false, passo: atual, motivo: e.motivo || 'tempo', erro: limpar(e.message),
      url: page.url(), print, fora_do_ar: Boolean(e.foraDoAr) });
    await page.screenshot({ path: join(pasta, print) }).catch(() => { r.print = null; });
  }
  r.client_width = (await largura(page))[1];
  // com janela não há viewport fixo: a largura é a da janela
  r.viewport = page.viewportSize()?.width ?? r.client_width;
  if (!r.ok && ver) {
    console.error(`${fluxo.nome} (${tela}) falhou no passo ${r.passo}: a janela fica parada no erro; feche para seguir`);
    await page.waitForEvent('close', { timeout: 0 });
  }
  await ctx.close();
  return r;
}

export async function logarPorFormulario(browser, alvo, login, tempo) {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  page.setDefaultTimeout(tempo);
  try {
    await page.goto(new URL(login.pagina, alvo).href);
    await page.fill(login.campos.usuario, login.usuario);
    await page.fill(login.campos.senha, login.senha);
    await page.click(login.campos.entrar);
    await page.locator(login.campos.senha).waitFor({ state: 'hidden' }).catch(() => {
      throw erro(2, 'login falhou: continua na tela de login (confira usuário, senha e campos do bloco login)');
    });
    mkdirSync(dirname(login.destino), { recursive: true });
    await ctx.storageState({ path: login.destino });
  } catch (e) {
    throw e.codigo ? e : erro(2, `login falhou: ${limpar(e.message)} (confira pagina e campos do bloco login)`);
  } finally {
    await ctx.close();
  }
}
