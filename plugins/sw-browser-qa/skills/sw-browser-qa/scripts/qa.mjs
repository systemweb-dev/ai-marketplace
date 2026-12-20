#!/usr/bin/env node
// QA no browser (sw-browser-qa): preparar · validar · rodar. Saída 0 ok, 1 fluxo falhou, 2 algo a resolver.
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { CACHE, VERSOES, erro } from './deps.mjs';
import { abrirBrowser, limpar, logarPorFormulario, rodarFluxo, telasDe } from './executor.mjs';
import { carregar } from './fluxos.mjs';
import { escolherLogin } from './login.mjs';
import { html } from './relatorio.mjs';

const IGNORAR = ['docs/e2e/relatorios/', 'docs/e2e/.auth/'];

function preparar(raiz) {
  const node = join(CACHE, 'node');
  const faltam = Object.keys(VERSOES).filter((n) => !existsSync(join(node, 'node_modules', n, 'package.json')));
  if (faltam.length) {
    mkdirSync(node, { recursive: true });
    const r = spawnSync('npm', ['install', '--silent', '--prefix', node, ...faltam.map((n) => `${n}@${VERSOES[n]}`)],
      { stdio: 'inherit' });
    if (r.status !== 0) throw erro(2, 'npm install falhou');
  }
  const gitignore = join(raiz, '.gitignore');
  const atual = existsSync(gitignore) ? readFileSync(gitignore, 'utf8') : '';
  const novas = IGNORAR.filter((l) => !atual.split('\n').includes(l));
  if (novas.length) appendFileSync(gitignore, (atual && !atual.endsWith('\n') ? '\n' : '') + novas.join('\n') + '\n');
  console.log(`pronto${faltam.length ? ` · instalado ${faltam.join(', ')} em ${node}` : ''}`
    + `${novas.length ? ` · .gitignore: ${novas.join(', ')}` : ''}`);
}

function carimbo() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

async function rodar({ raiz, alvo, fluxo: soFluxo, tela, ver }) {
  if (!alvo) throw erro(2, 'falta --alvo <url>: pergunte ao usuário qual ambiente');
  if (!/^https?:\/\//.test(alvo)) throw erro(2, `--alvo precisa começar com http:// ou https:// (veio ${alvo})`);
  if (tela !== undefined && !['desktop', 'mobile', 'ambas'].includes(tela)) {
    throw erro(2, `--tela: use desktop, mobile ou ambas (veio ${tela})`);
  }
  const cfg = carregar(raiz);
  const fluxos = soFluxo ? cfg.fluxos.filter((f) => f.nome === soFluxo) : cfg.fluxos;
  if (!fluxos.length) throw erro(2, `fluxo "${soFluxo}" não existe; existem: ${cfg.fluxos.map((f) => f.nome).join(', ')}`);
  const login = escolherLogin(cfg.login, alvo, raiz);
  if (login.tipo === 'pedir') {
    throw erro(2, `sem sessão salva nem usuário no ambiente. O usuário roda (abre uma janela):\n  ${login.comando}`);
  }
  if (login.tipo === 'sessao') {
    try {
      JSON.parse(readFileSync(login.arquivo, 'utf8'));
    } catch {
      throw erro(2, `sessão ${login.arquivo} ilegível: apague o arquivo e rode de novo`);
    }
  }
  const tempo = cfg.tempo * 1000;
  const resultados = [];
  const browser = await abrirBrowser(ver).catch((e) => {
    const dica = ver ? ' (com --ver precisa de uma tela: rode sem --ver)' : '';
    throw erro(2, `não consegui abrir o Chrome${dica}: ${limpar(e.message)}`);
  });
  let pasta;
  try {
    if (login.tipo === 'formulario') await logarPorFormulario(browser, alvo, login, tempo);
    pasta = join(raiz, 'docs/e2e/relatorios', carimbo());
    mkdirSync(pasta, { recursive: true });
    const sessao = login.arquivo || login.destino || null;
    const rodada = randomBytes(3).toString('hex');
    todos: for (const fluxo of fluxos) {
      for (const t of telasDe(tela ?? cfg.tela)) {
        const r = await rodarFluxo(browser, fluxo, { alvo, tela: t, sessao, pasta, rodada, tempo, ver });
        resultados.push(r);
        if (r.fora_do_ar) break todos;
      }
    }
  } finally {
    await browser.close();
  }
  const resumo = { alvo, quando: new Date().toLocaleString('pt-BR'), resultados };
  writeFileSync(join(pasta, 'resultado.json'), JSON.stringify(resumo, null, 2));
  writeFileSync(join(pasta, 'relatorio.html'), html(resumo));
  console.log(pasta);
  return resultados.every((r) => r.ok) ? 0 : 1;
}

try {
  let comando;
  let opcoes;
  try {
    ({ positionals: [comando], values: opcoes } = parseArgs({ allowPositionals: true, options: {
      raiz: { type: 'string', default: '.' }, alvo: { type: 'string' }, fluxo: { type: 'string' },
      tela: { type: 'string' }, ver: { type: 'boolean', default: false } } }));
  } catch (e) {
    throw erro(2, e.message);
  }
  if (comando === 'preparar') preparar(opcoes.raiz);
  else if (comando === 'validar') console.log(`ok: ${carregar(opcoes.raiz).fluxos.length} fluxo(s)`);
  else if (comando === 'rodar') process.exitCode = await rodar(opcoes);
  else throw erro(2, 'use: qa.mjs preparar|validar|rodar --raiz <projeto> [--alvo <url>] [--fluxo <nome>] [--tela desktop|mobile|ambas] [--ver]');
} catch (e) {
  console.error(`ERRO: ${e.message}`);
  process.exitCode = e.codigo ?? 1;
}
