// Modo "ver no browser" sem abrir janela de verdade: o browser do teste é headless.
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { opcoesDoChrome, abrirBrowser, rodarFluxo } from '../scripts/executor.mjs';

const ALVO = `${pathToFileURL(join(dirname(fileURLToPath(import.meta.url)), 'app')).href}/`;
let browser;
before(async () => { browser = await abrirBrowser(); });
after(() => browser.close());

const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));

test('sem --ver é headless; com --ver abre janela maximizada e devagar', () => {
  assert.deepEqual(opcoesDoChrome(false), { channel: 'chrome', headless: true });
  assert.deepEqual(opcoesDoChrome(true),
    { channel: 'chrome', headless: false, slowMo: 500, args: ['--start-maximized'] });
});

test('com ver, destaca o elemento e para na falha até a janela fechar', async () => {
  // Arrange
  const fluxo = { nome: 'Novo', passos: [{ abrir: 'index.html' }, { clicar: '#novo' }, { clicar: '#nao-existe' }] };
  let terminou = false;
  // Act
  const rodando = rodarFluxo(browser, fluxo, { alvo: ALVO, tela: 'desktop', sessao: null,
    pasta: mkdtempSync(join(tmpdir(), 'qa-ver-')), rodada: 'x', tempo: 500, ver: true })
    .then((r) => { terminou = true; return r; });
  await espera(2000);
  const page = browser.contexts()[0].pages()[0];
  const contorno = await page.$eval('#novo', (n) => n.style.outline);
  // Assert
  assert.equal(terminou, false, 'devia esperar a janela fechar');
  assert.match(contorno, /solid 3px/);
  await page.close();
  const r = await rodando;
  assert.deepEqual([r.ok, r.passo, r.motivo], [false, 3, 'seletor']);
  assert.ok(r.viewport > 0, 'largura vem da janela quando não há viewport fixo');
});

test('sem ver, a falha não espera nem destaca', async () => {
  // Arrange
  const fluxo = { nome: 'Novo', passos: [{ abrir: 'index.html' }, { clicar: '#nao-existe' }] };
  // Act
  const r = await rodarFluxo(browser, fluxo, { alvo: ALVO, tela: 'desktop', sessao: null,
    pasta: mkdtempSync(join(tmpdir(), 'qa-ver-')), rodada: 'x', tempo: 500 });
  // Assert
  assert.deepEqual([r.ok, r.viewport], [false, 1920]);
});

test('o nome do print tira o acento em vez de trocar por hífen', async () => {
  const fluxo = { nome: 'Botão sumiu', passos: [{ abrir: 'index.html' }, { clicar: '#nao-existe' }] };
  const r = await rodarFluxo(browser, fluxo, { alvo: ALVO, tela: 'desktop', sessao: null,
    pasta: mkdtempSync(join(tmpdir(), 'qa-ver-')), rodada: 'x', tempo: 500 });
  assert.equal(r.print, 'botao-sumiu-desktop-passo2.png');
});
