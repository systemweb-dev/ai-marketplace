#!/usr/bin/env node
// QA no browser (sw-browser-qa): preparar · abrir · passo · fechar · relatorio · telas. Saída 0 ok, 1 falhou, 2 algo a resolver.
import { spawn, spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { appendFileSync, existsSync, mkdirSync, openSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { request } from 'node:http';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { CACHE, VERSOES, dep, erro, estadoDe, limpar } from './deps.mjs';
import { abrirBrowser } from './executor.mjs';
import { sessaoSalva } from './login.mjs';
import { montarPasso, problemaDeTela } from './passos.mjs';
import { lerTelas } from './telas.mjs';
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

const SESSAO = join(dirname(fileURLToPath(import.meta.url)), 'sessao.mjs');

// sem prazo de resposta: com janela, o `fechar` espera o usuário fechar a janela da falha
const pedir = ({ porta, token }, caminho, corpo) => new Promise((ok, falhou) => {
  const req = request({ host: '127.0.0.1', port: porta, path: caminho, method: 'POST', headers: { 'x-qa-token': token } }, (res) => {
    let texto = '';
    res.on('data', (d) => { texto += d; });
    res.on('end', () => {
      try {
        ok(JSON.parse(texto));
      } catch (e) {
        falhou(e);
      }
    });
  });
  req.on('error', falhou);
  req.end(JSON.stringify(corpo));
});

async function falar(raiz, caminho, corpo) {
  const estado = estadoDe(raiz);
  if (!existsSync(estado)) throw erro(2, 'não há sessão aberta: rode "qa.mjs abrir --alvo <url> --rota <caminho>" primeiro');
  let saida;
  try {
    saida = await pedir(JSON.parse(readFileSync(estado, 'utf8')), caminho, corpo);
  } catch {
    rmSync(estado, { force: true });
    throw erro(2, 'a sessão caiu: rode "qa.mjs abrir" de novo');
  }
  if (saida.codigo) throw erro(saida.codigo, saida.erro);
  return saida;
}

async function abrirSessao({ raiz, alvo, rota, nome, tela, tempo, ver }) {
  conferirAlvo(alvo);
  const problema = problemaDeTela(tela);
  if (problema) throw erro(2, `--tela: ${problema}`);
  const segundos = Number(tempo);
  if (!(segundos > 0)) throw erro(2, `--tempo: use um número de segundos maior que zero (veio ${tempo})`);
  dep('playwright'); // sem a dependência, falha aqui com a dica do preparar, e não dentro do processo da sessão
  const config = { raiz, alvo, nome: nome ?? rota, tela, tempo: segundos * 1000, ver, sessao: sessaoSalva(raiz, alvo), token: randomBytes(16).toString('hex'),
    pasta: join(raiz, 'docs/e2e/relatorios', carimbo()) };
  const estado = estadoDe(raiz);
  if (existsSync(estado)) {
    // sessão esquecida de uma rodada anterior: pede para ela sair. Nunca mata pelo PID: depois de uma queda da
    // máquina, o número guardado pode ser de outro programa
    await pedir(JSON.parse(readFileSync(estado, 'utf8')), '/fechar', { descartar: true }).catch(() => {});
    rmSync(estado, { force: true });
  }
  mkdirSync(dirname(estado), { recursive: true });
  const log = estado.replace('.json', '.log');
  const saida = openSync(log, 'w');
  const filho = spawn(process.execPath, [SESSAO, JSON.stringify(config)], { detached: true, stdio: ['ignore', saida, saida] });
  let morreu = false;
  filho.on('exit', () => { morreu = true; });
  filho.unref();
  while (!existsSync(estado)) {
    if (morreu) {
      const dica = ver ? ' (com --ver precisa de uma tela: rode sem --ver)' : '';
      throw erro(2, `não consegui abrir o Chrome${dica}: ${limpar(readFileSync(log, 'utf8'))}`);
    }
    await new Promise((ok) => setTimeout(ok, 100));
  }
  const r = await falar(raiz, '/passo', { abrir: rota });
  if (r.fora_do_ar) {
    await falar(raiz, '/fechar', { descartar: true });
    throw erro(2, `alvo fora do ar: ${r.erro}`);
  }
  return r;
}

// imprime a tela e devolve o código de saída: 0 passou, 1 o passo falhou
function mostrar(r) {
  console.log(JSON.stringify(r, null, 2));
  return r.ok ? 0 : 1;
}

const abrirChrome = (ver = false) => abrirBrowser(ver).catch((e) => {
  const dica = ver ? ' (com --ver precisa de uma tela: rode sem --ver)' : '';
  throw erro(2, `não consegui abrir o Chrome${dica}: ${limpar(e.message)}`);
});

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

async function telas({ raiz, alvo, rotas, tempo }) {
  conferirAlvo(alvo);
  if (!rotas) throw erro(2, 'falta --rotas /a,/b/{id}: as telas que o mapa vai conferir');
  const sessao = sessaoSalva(raiz, alvo);
  const browser = await abrirChrome();
  try {
    const lista = rotas.split(',').map((r) => r.trim()).filter(Boolean);
    console.log(JSON.stringify(await lerTelas(browser, lista, { alvo, sessao, tempo: Number(tempo) * 1000 }), null, 2));
  } finally {
    await browser.close();
  }
}

try {
  let comando;
  let verbo;
  let argumento;
  let opcoes;
  try {
    // o verbo e o argumento do `passo` saem antes: um argumento como -300 não pode ser lido como opção
    const args = process.argv.slice(2);
    if (args[0] === 'passo') [verbo, argumento] = args.splice(1, 2);
    ({ positionals: [comando], values: opcoes } = parseArgs({ args, allowPositionals: true, options: {
      raiz: { type: 'string', default: '.' }, alvo: { type: 'string' },
      rota: { type: 'string', default: '/' }, nome: { type: 'string' }, tempo: { type: 'string', default: '10' },
      tela: { type: 'string' }, ver: { type: 'boolean', default: false }, login: { type: 'boolean', default: false },
      pasta: { type: 'string' }, formato: { type: 'string' }, logo: { type: 'string' }, rotas: { type: 'string' } } }));
  } catch (e) {
    throw erro(2, e.message);
  }
  if (comando === 'preparar') preparar(opcoes.raiz);
  else if (comando === 'relatorio') await relatorio(opcoes);
  else if (comando === 'telas') await telas(opcoes);
  else if (comando === 'abrir') process.exitCode = mostrar(await abrirSessao({ ...opcoes, tela: opcoes.tela ?? 'ambas' }));
  else if (comando === 'passo') process.exitCode = mostrar(await falar(opcoes.raiz, '/passo', montarPasso(verbo, argumento)));
  else if (comando === 'fechar') {
    const r = await falar(opcoes.raiz, '/fechar', { login: opcoes.login });
    console.log(r.sessao ?? r.pasta);
    process.exitCode = r.ok === false ? 1 : 0;
  }
  else throw erro(2, 'use: qa.mjs preparar|abrir|passo|fechar|relatorio|telas --raiz <projeto> [--alvo <url>] [--rota <caminho>] '
    + '[--nome <texto>] [--tela desktop|mobile|ambas] [--tempo <s>] [--ver] [--login] '
    + '[--pasta <p> --formato md,html,pdf,slides --logo <img>] [--rotas /a,/b/{id}]');
} catch (e) {
  console.error(`ERRO: ${e.message}`);
  process.exitCode = e.codigo ?? 1;
}
