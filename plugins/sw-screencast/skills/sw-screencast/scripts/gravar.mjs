// executa o roteiro no browser, grava e marca os tempos
import { lancar, opcoesTela } from './pw.mjs';
import { readFileSync, writeFileSync, mkdirSync, readdirSync, renameSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const plano = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const aqui = dirname(fileURLToPath(import.meta.url));
const grava = plano.modo !== 'ensaio';
const FLASH = 400;
mkdirSync(join(plano.saida, 'passos'), { recursive: true });

const browser = await lancar();
const { video, ...tela } = opcoesTela(plano.tela);
const ctx = await browser.newContext({
  ...tela,
  storageState: plano.storage_state || undefined,
  ...(grava ? { recordVideo: { dir: join(plano.saida, 'bruto'), size: video } } : {}),
});
const t0ctx = Date.now();
const agora = () => Date.now() - t0ctx;
await ctx.addInitScript({ path: join(aqui, 'cursor.js') });
await ctx.addInitScript({ path: join(aqui, 'holofote.js') });
if (plano.mascarar.length) {
  await ctx.addInitScript((sel) => {
    const css = `${sel.join(',')}{filter:blur(8px)!important}`;
    const aplicar = () => { const s = document.createElement('style'); s.textContent = css; document.documentElement.append(s); };
    document.readyState === 'loading' ? addEventListener('DOMContentLoaded', aplicar) : aplicar();
  }, plano.mascarar);
}
const page = await ctx.newPage();
let novaAba = false;
ctx.on('page', (p) => { if (p !== page) novaAba = true; });
const hosts = plano.hosts_permitidos || ['localhost', '127.0.0.1', '::1'];
let foraDoHost = null;
page.on('framenavigated', (f) => {
  if (f !== page.mainFrame()) return;
  const u = new URL(f.url());
  if (['about:', 'blob:', 'data:', 'file:'].includes(u.protocol)) return;
  const host = u.hostname.replace(/^\[|\]$/g, '');
  if (!hosts.includes(host)) foraDoHost ??= host;
});

const flash = async (ms) => {
  const t = agora();
  await page.evaluate((d) => { const o = document.createElement('div');
    o.style.cssText = 'position:fixed;inset:0;background:#000;z-index:2147483647';
    document.documentElement.append(o); setTimeout(() => o.remove(), d); }, ms);
  return t;
};

const moverAte = async (loc) => {
  const box = await loc.boundingBox();
  if (box) await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 15 });
};

async function executar(acao) {
  const [verbo, arg] = Object.entries(acao)[0];
  const T = { timeout: 10000 };
  switch (verbo) {
    case 'abrir': return page.goto(new URL(arg, plano.url).href);
    case 'clicar': { const l = page.locator(arg).first(); await l.waitFor(T); await moverAte(l); return l.click(T); }
    case 'passar': { const l = page.locator(arg).first(); await l.waitFor(T); await moverAte(l); return l.hover(T); }
    case 'preencher': for (const [sel, valor] of Object.entries(arg)) {
      const l = page.locator(sel).first(); await l.waitFor(T); await moverAte(l); await l.click(T);
      // digita no campo com foco, como uma pessoa: sites que trocam o input ao focar (busca da Wikipedia)
      // deixam o locator apontando para um elemento morto
      await l.fill('', { timeout: 2000 }).catch(() => page.keyboard.press('ControlOrMeta+A').then(() => page.keyboard.press('Delete')));
      await page.keyboard.type(String(valor), { delay: 40 }); } return;
    case 'selecionar': for (const [sel, valor] of Object.entries(arg)) await page.locator(sel).first().selectOption(String(valor), T); return;
    case 'esperar': return typeof arg === 'number' ? page.waitForTimeout(arg * 1000) : page.locator(arg).first().waitFor(T);
    case 'rolar': return typeof arg === 'number' ? page.mouse.wheel(0, arg) : page.locator(arg).first().scrollIntoViewIfNeeded(T);
    case 'destacar': {
      const { alvo, texto } = typeof arg === 'string' ? { alvo: arg, texto: '' } : arg;
      const l = page.locator(alvo).first(); await l.waitFor(T);
      return l.evaluate((el, t) => window.__swHolofote(el, t, 2500), texto || '');
    }
    case 'pausa': return page.waitForTimeout(Number(arg) * 1000);
    case 'tecla': return page.keyboard.press(String(arg));
    default: throw new Error(`acao desconhecida: ${verbo}`);
  }
}

// alvos do passo, para o print com zoom do storyboard
function alvos(acao) {
  const [verbo, arg] = Object.entries(acao)[0];
  if (['clicar', 'passar'].includes(verbo)) return [arg];
  if (['preencher', 'selecionar'].includes(verbo)) return Object.keys(arg);
  if (verbo === 'destacar') return [typeof arg === 'string' ? arg : arg.alvo];
  return [];
}

// recorte 16:9 em volta dos alvos: margem, largura mínima de 480 px, dentro da viewport
async function printZoom(acao, arquivo) {
  const caixas = [];
  for (const sel of alvos(acao)) {
    // o alvo pode ter sumido (o site troca o elemento); sem timeout curto o print espera 30 s
    const box = await page.locator(sel).first().boundingBox({ timeout: 1000 }).catch(() => null);
    if (box) caixas.push(box);
  }
  if (!caixas.length) return;
  const x0 = Math.min(...caixas.map((b) => b.x)), y0 = Math.min(...caixas.map((b) => b.y));
  const x1 = Math.max(...caixas.map((b) => b.x + b.width)), y1 = Math.max(...caixas.map((b) => b.y + b.height));
  const { width: vw, height: vh } = tela.viewport;
  const M = 120;
  let w = Math.min(vw, Math.max(480, x1 - x0 + 2 * M, (y1 - y0 + 2 * M) * 16 / 9));
  let h = w * 9 / 16;
  if (h > vh) { h = vh; w = h * 16 / 9; }
  w = Math.round(w); h = Math.round(h);
  const x = Math.round(Math.min(Math.max((x0 + x1) / 2 - w / 2, 0), vw - w));
  const y = Math.round(Math.min(Math.max((y0 + y1) / 2 - h / 2, 0), vh - h));
  await print({ path: arquivo, clip: { x, y, width: w, height: h } });
}

// Tecla ou clique que navega deixa a pagina em transicao; o print no meio dela falha.
async function estavel() { await page.waitForLoadState('load', { timeout: 10000 }).catch(() => {}); }
async function print(opcoes) {
  try { return await page.screenshot(opcoes); } catch { await estavel(); await page.waitForTimeout(300); return page.screenshot(opcoes); }
}

const tempos = { t0_ms: 0, flash_ms: FLASH, passos: [] };
let codigo = 0;
try {
  try { await page.goto(plano.url); } catch (e) {
    writeFileSync(join(plano.saida, 'erro.json'), JSON.stringify({ passo: 'abertura',
      mensagem: 'sistema fora do ar ou URL errada: ' + String(e.message).split('\n')[0], print: '' }));
    codigo = 2; throw e;
  }
  writeFileSync(join(plano.saida, 'tela.json'), JSON.stringify({ largura: tela.viewport.width,
    altura: tela.viewport.height, client_width: await page.evaluate(() => document.documentElement.clientWidth),
    video_largura: video.width, video_altura: video.height }));
  if (grava) { tempos.t0_ms = await flash(FLASH); await page.waitForTimeout(FLASH + 50); }
  for (const p of plano.passos) {
    const inicio = agora();
    // o ensaio nao espera a fala: um holofote do passo anterior ainda estaria na tela e escureceria o print
    if (plano.modo === 'ensaio') await page.evaluate(() => document.getElementById('__sw-holofote')?.remove()).catch(() => {});
    if (plano.modo === 'teste-flash') await flash(250);
    try { await executar(p.acao); await estavel(); } catch (e) {
      const arqErro = join(plano.saida, 'passos', `${p.id}-erro.png`);
      await print({ path: arqErro });
      writeFileSync(join(plano.saida, 'erro.json'), JSON.stringify({ passo: p.id, mensagem: String(e.message).split('\n')[0], print: arqErro }));
      codigo = 2; break;
    }
    if (novaAba) {
      writeFileSync(join(plano.saida, 'erro.json'), JSON.stringify({ passo: p.id, mensagem: 'abriu nova aba ou popup (fora do vocabulario)', print: '' }));
      codigo = 2; break;
    }
    const resta = p.duracao_fala * 1000 - (agora() - inicio);
    if (grava && resta > 0) await page.waitForTimeout(resta);
    if (foraDoHost) {
      writeFileSync(join(plano.saida, 'erro.json'), JSON.stringify({ passo: p.id, mensagem: `navegou para host nao permitido: ${foraDoHost}`, print: '' }));
      codigo = 2; break;
    }
    await print({ path: join(plano.saida, 'passos', `${p.id}.png`) });
    if (plano.modo === 'ensaio') await printZoom(p.acao, join(plano.saida, 'passos', `${p.id}-zoom.png`));
    tempos.passos.push({ id: p.id, capitulo: p.capitulo, inicio_ms: inicio, fim_ms: agora() });
  }
} catch (e) {
  if (codigo !== 2) throw e;
} finally {
  await ctx.close(); await browser.close();
}
if (grava && codigo === 0) {
  const bruto = join(plano.saida, 'bruto');
  renameSync(join(bruto, readdirSync(bruto)[0]), join(plano.saida, 'video.webm'));
}
writeFileSync(join(plano.saida, 'tempos.json'), JSON.stringify(tempos, null, 2));
process.exit(codigo);
