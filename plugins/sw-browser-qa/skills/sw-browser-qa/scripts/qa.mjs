#!/usr/bin/env node
// QA no browser (sw-browser-qa): preparar · validar · rodar · relatorio · telas. Saída 0 ok, 1 fluxo falhou, 2 algo a resolver.
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { CACHE, VERSOES, erro, limpar } from './deps.mjs';
import { abrirBrowser, logarPorFormulario, rodarFluxo, telasDe } from './executor.mjs';
import { carregar, problemaDeTela, lerConfig } from './fluxos.mjs';
import { lerTelas } from './telas.mjs';
import { escolherLogin } from './login.mjs';
import { html } from './relatorio.mjs';
import { dataUrl, paraHtml, paraMarkdown, paraSlides, validarResumo } from './resumo.mjs';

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

function conferirAlvo(alvo) {
  if (!alvo) throw erro(2, 'falta --alvo <url>: pergunte ao usuário qual ambiente');
  if (!/^https?:\/\//.test(alvo)) throw erro(2, `--alvo precisa começar com http:// ou https:// (veio ${alvo})`);
}

// sessão salva, usuário do ambiente/.env, ou sai com 2 mostrando o codegen
function escolherEntrada(cfgLogin, alvo, raiz) {
  const login = escolherLogin(cfgLogin, alvo, raiz);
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
  return login;
}

async function entrar(browser, login, alvo, tempo) {
  if (login.tipo === 'formulario') await logarPorFormulario(browser, alvo, login, tempo);
  return login.arquivo || login.destino || null;
}

const abrir = (ver = false) => abrirBrowser(ver).catch((e) => {
  const dica = ver ? ' (com --ver precisa de uma tela: rode sem --ver)' : '';
  throw erro(2, `não consegui abrir o Chrome${dica}: ${limpar(e.message)}`);
});

async function rodar({ raiz, alvo, fluxo: soFluxo, tela, ver }) {
  conferirAlvo(alvo);
  const problema = tela === undefined ? null : problemaDeTela(tela);
  if (problema) throw erro(2, `--tela: ${problema}`);
  const cfg = carregar(raiz);
  const fluxos = soFluxo ? cfg.fluxos.filter((f) => f.nome === soFluxo) : cfg.fluxos;
  if (!fluxos.length) throw erro(2, `fluxo "${soFluxo}" não existe; existem: ${cfg.fluxos.map((f) => f.nome).join(', ')}`);
  const login = escolherEntrada(cfg.login, alvo, raiz);
  const tempo = cfg.tempo * 1000;
  const resultados = [];
  const browser = await abrir(ver);
  let pasta;
  try {
    const sessao = await entrar(browser, login, alvo, tempo);
    pasta = join(raiz, 'docs/e2e/relatorios', carimbo());
    mkdirSync(pasta, { recursive: true });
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

const FORMATOS = ['md', 'html', 'pdf', 'slides'];

function lerJson(pasta, nome) {
  try {
    return JSON.parse(readFileSync(join(pasta, nome), 'utf8'));
  } catch {
    throw erro(2, `não consegui ler ${join(pasta, nome)}`);
  }
}

async function relatorio({ pasta, formato, logo }) {
  if (!pasta) throw erro(2, 'falta --pasta <pasta da rodada>');
  const formatos = (formato || '').split(',').filter(Boolean);
  if (!formatos.length || formatos.some((f) => !FORMATOS.includes(f))) {
    throw erro(2, `--formato: use um ou mais de ${FORMATOS.join(', ')} (veio ${formato ?? 'nada'})`);
  }
  const resultado = lerJson(pasta, 'resultado.json');
  const resumo = lerJson(pasta, 'resumo.json');
  const problemas = validarResumo(resumo);
  if (problemas.length) throw erro(2, `resumo.json:\n- ${problemas.join('\n- ')}`);
  if (logo && !existsSync(logo)) throw erro(2, `logo não existe: ${logo}`);
  const marca = logo ? dataUrl(logo) : null;
  if (logo && !marca) throw erro(2, `logo: use png, jpg, svg ou webp (veio ${logo})`);
  const base = join(pasta, `relatorio-${resumo.publico}`);
  const pagina = formatos.some((f) => f === 'html' || f === 'pdf') ? paraHtml(resumo, resultado, { pasta, logo: marca }) : null;
  const textos = { md: [`${base}.md`, () => paraMarkdown(resumo, resultado)],
    slides: [`${base}-slides.md`, () => paraSlides(resumo, resultado)], html: [`${base}.html`, () => pagina] };
  const gravados = [];
  for (const f of ['md', 'slides', 'html'].filter((f) => formatos.includes(f))) {
    writeFileSync(textos[f][0], textos[f][1]());
    gravados.push(textos[f][0]);
  }
  if (formatos.includes('pdf')) {
    const browser = await abrirBrowser().catch((e) => {
      throw erro(2, `não consegui abrir o Chrome para o PDF (os outros formatos já foram gravados): ${limpar(e.message)}`);
    });
    try {
      const page = await browser.newPage();
      await page.setContent(pagina, { waitUntil: 'load' });
      await page.pdf({ path: `${base}.pdf`, format: 'A4', printBackground: true });
      gravados.push(`${base}.pdf`);
    } finally {
      await browser.close();
    }
  }
  console.log(gravados.join('\n'));
}

async function telas({ raiz, alvo, rotas }) {
  conferirAlvo(alvo);
  if (!rotas) throw erro(2, 'falta --rotas /a,/b/{id}: as telas que o mapa vai conferir');
  const cfg = lerConfig(raiz);
  const login = cfg.login ? escolherEntrada(cfg.login, alvo, raiz) : { tipo: 'nenhum' };
  const tempo = cfg.tempo * 1000;
  const browser = await abrir();
  try {
    const sessao = await entrar(browser, login, alvo, tempo);
    const lista = rotas.split(',').map((r) => r.trim()).filter(Boolean);
    console.log(JSON.stringify(await lerTelas(browser, lista, { alvo, sessao, tempo }), null, 2));
  } finally {
    await browser.close();
  }
}

try {
  let comando;
  let opcoes;
  try {
    ({ positionals: [comando], values: opcoes } = parseArgs({ allowPositionals: true, options: {
      raiz: { type: 'string', default: '.' }, alvo: { type: 'string' }, fluxo: { type: 'string' },
      tela: { type: 'string' }, ver: { type: 'boolean', default: false },
      pasta: { type: 'string' }, formato: { type: 'string' }, logo: { type: 'string' }, rotas: { type: 'string' } } }));
  } catch (e) {
    throw erro(2, e.message);
  }
  if (comando === 'preparar') preparar(opcoes.raiz);
  else if (comando === 'validar') console.log(`ok: ${carregar(opcoes.raiz).fluxos.length} fluxo(s)`);
  else if (comando === 'rodar') process.exitCode = await rodar(opcoes);
  else if (comando === 'relatorio') await relatorio(opcoes);
  else if (comando === 'telas') await telas(opcoes);
  else throw erro(2, 'use: qa.mjs preparar|validar|rodar|relatorio|telas --raiz <projeto> [--alvo <url>] [--fluxo <nome>] '
    + '[--tela desktop|mobile|ambas] [--ver] [--pasta <p> --formato md,html,pdf,slides --logo <img>] [--rotas /a,/b/{id}]');
} catch (e) {
  console.error(`ERRO: ${e.message}`);
  process.exitCode = e.codigo ?? 1;
}
