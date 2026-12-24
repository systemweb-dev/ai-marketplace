// Sessão viva: segura o browser entre um `passo` e outro. Quem sobe é o `qa.mjs abrir`; fala por HTTP em 127.0.0.1.
import { randomBytes } from 'node:crypto';
import { mkdirSync, renameSync, rmSync, rmdirSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, join } from 'node:path';
import { erro, estadoDe, limpar } from './deps.mjs';
import { TELAS, abrirBrowser, executar, largura, nomeDoPrint, ouvir, rodarFluxo } from './executor.mjs';
import { arquivoDeSessao, comandoCodegen, lerDotenv } from './login.mjs';
import { expandir } from './passos.mjs';
import { html } from './relatorio.mjs';
import { ler } from './telas.mjs';

const { raiz, alvo, nome, tela, tempo, ver, sessao, pasta, token } = JSON.parse(process.argv[2]);
const ESTADO = estadoDe(raiz);
const primeira = tela === 'mobile' ? 'mobile' : 'desktop';
const vars = { ...lerDotenv(raiz), ...process.env };
const rodada = randomBytes(3).toString('hex');
const browser = await abrirBrowser(ver);
const ctx = await browser.newContext({ ...TELAS[primeira](ver), ...(sessao ? { storageState: sessao } : {}) });
const page = await ctx.newPage();
page.setDefaultTimeout(tempo);
const r = { fluxo: nome, tela: primeira, ok: true, console: [], rede: [], estouros: [] };
ouvir(page, r);
const passos = [];           // os que deram certo, na ordem: é o que o mobile repete
const segredos = new Set();  // valores de {{env:…}} com cara de senha: nunca saem na resposta nem no relatório
let falha = null;            // a que está sem correção; é o que o `fechar` reporta
let vistos = { console: 0, rede: 0 };

// a senha também aparece codificada: numa URL (%26) e num formulário enviado por GET (+ no lugar do espaço)
const formas = (s) => [s, encodeURIComponent(s), new URLSearchParams({ s }).toString().slice(2)];
// só os textos do objeto, antes de virar JSON: chave, número e booleano nunca são trocados
const mascarar = (v) => {
  if (typeof v === 'string') return [...segredos].flatMap(formas).reduce((t, s) => t.replaceAll(s, '***'), v);
  if (Array.isArray(v)) return v.map(mascarar);
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, mascarar(x)]));
  return v;
};

// a tela depois do passo; se a página ainda está trocando, tenta mais uma vez
const olhar = async () => {
  await page.waitForLoadState().catch(() => {});
  return ler(page).catch(() => page.waitForTimeout(300).then(() => ler(page))).catch(() => ({}));
};

async function passo(p) {
  const numero = passos.length + 1;
  for (const [, variavel] of JSON.stringify(p).matchAll(/\{\{env:([A-Za-z_][A-Za-z0-9_]*)\}\}/g)) {
    if (vars[variavel] && /SENHA|PASS|PWD|SECRET|TOKEN|KEY/i.test(variavel)) segredos.add(vars[variavel]);
  }
  let expandido;
  try {
    expandido = expandir(p, rodada, vars);
  } catch (e) {
    if (!e.message.startsWith('falta')) throw e;
    throw erro(2, `${e.message}. Sem usuário de teste, o usuário roda (abre uma janela):\n  ${comandoCodegen(raiz, alvo)}`);
  }
  let falhou = null;
  try {
    await executar(page, expandido, alvo, ver);
    passos.push(p);
    // um `conferir` que falhou é resultado do teste: só outro `conferir` que passa o corrige
    if (falha?.motivo !== 'conferir' || p.conferir) falha = null;
  } catch (e) {
    falhou = { passo: numero, motivo: e.motivo || 'tempo', erro: limpar(e.message), url: page.url(),
      print: nomeDoPrint(nome, primeira, numero), fora_do_ar: Boolean(e.foraDoAr) };
    mkdirSync(pasta, { recursive: true });
    await page.screenshot({ path: join(pasta, falhou.print) }).catch(() => { falhou.print = null; });
    falha = falhou;
  }
  const [rolagem, visivel] = await largura(page);
  let estouro = null;
  if (rolagem > visivel && !r.estouros.some((e) => e.url === page.url())) {
    estouro = { passo: numero, url: page.url(), largura: rolagem, tela: visivel };
    r.estouros.push(estouro);
  }
  const novo = { console: r.console.slice(vistos.console), rede: r.rede.slice(vistos.rede) };
  vistos = { console: r.console.length, rede: r.rede.length };
  const pendente = !falhou && falha
    ? { pendente: `o passo ${falha.passo} (${falha.motivo}) falhou e não foi corrigido: o fechar vai sair com falha` } : {};
  return { ok: !falhou, ...falhou, ...(falhou?.print ? { print: join(pasta, falhou.print) } : {}),
    url: page.url(), ...(await olhar()), ...novo, estouro, ...pendente };
}

async function fechar({ login, descartar }) {
  if (descartar || login) {
    // sem relatório: o print de uma falha não fica, nem as pastas que ele criou, se estiverem vazias
    rmSync(pasta, { recursive: true, force: true });
    for (const vazia of [dirname(pasta), join(raiz, 'docs/e2e'), join(raiz, 'docs')]) {
      try {
        rmdirSync(vazia);
      } catch {
        break;
      }
    }
  }
  if (descartar) return {};
  if (login) {
    if (falha) throw erro(1, `o login não passou (passo ${falha.passo}, ${falha.motivo}: ${falha.erro}): a sessão não foi gravada`);
    const destino = arquivoDeSessao(raiz, alvo);
    mkdirSync(dirname(destino), { recursive: true });
    await ctx.storageState({ path: destino });
    return { sessao: destino };
  }
  Object.assign(r, falha ? { ok: false, ...falha } : {});
  r.client_width = (await largura(page))[1];
  // com janela não há viewport fixo: a largura é a da janela
  r.viewport = page.viewportSize()?.width ?? r.client_width;
  await ctx.close();
  mkdirSync(pasta, { recursive: true });
  const resultados = [r];
  // só o que passou no desktop é repetido; com falha sem correção, um "ok" no mobile enganaria
  if (tela === 'ambas' && r.ok) {
    resultados.push(await rodarFluxo(browser, { nome, passos }, { alvo, tela: 'mobile', sessao, pasta, rodada, tempo, ver, vars }));
  }
  const resumo = mascarar({ alvo, quando: new Date().toLocaleString('pt-BR'), resultados });
  writeFileSync(join(pasta, 'resultado.json'), JSON.stringify(resumo, null, 2));
  writeFileSync(join(pasta, 'relatorio.html'), html(resumo));
  return { pasta, ok: resultados.every((x) => x.ok) };
}

let ocioso;
const apagarEstado = () => {
  rmSync(ESTADO, { force: true });
  rmSync(ESTADO.replace('.json', '.log'), { force: true });
};
const sair = async () => {
  await browser.close().catch(() => {});
  process.exit(0);
};
const encerrar = () => { apagarEstado(); return sair(); };
// sem isto o servidor HTTP manteria o processo vivo depois de um `kill`
process.on('SIGTERM', encerrar);
// sessão esquecida aberta morre sozinha depois de 10 minutos sem pedido
const armar = () => { ocioso = setTimeout(encerrar, 10 * 60 * 1000); };

const servidor = createServer(async (req, res) => {
  // qualquer programa da máquina alcança a porta: só quem leu o arquivo de estado manda passo
  if (req.headers['x-qa-token'] !== token) {
    res.statusCode = 403;
    return res.end(JSON.stringify({ codigo: 2, erro: 'pedido sem o token da sessão' }));
  }
  clearTimeout(ocioso); // um pedido demorado (o mobile com janela esperando o usuário) não conta como sessão parada
  let corpo = '';
  for await (const parte of req) corpo += parte;
  const fim = req.url === '/fechar';
  let saida;
  try {
    saida = await (fim ? fechar(JSON.parse(corpo)) : passo(JSON.parse(corpo)));
  } catch (e) {
    saida = { codigo: e.codigo ?? 1, erro: e.codigo ? e.message : limpar(e.message) };
  }
  // o estado some antes da resposta: quando o `fechar` volta, o próximo `abrir` já pode gravar o dele
  if (fim) apagarEstado();
  else armar();
  return res.end(JSON.stringify(mascarar(saida)), () => { if (fim) sair(); });
});
servidor.listen(0, '127.0.0.1', () => {
  // grava inteiro e só então troca o nome: o `abrir` nunca lê o arquivo pela metade
  writeFileSync(`${ESTADO}.tmp`, JSON.stringify({ pid: process.pid, porta: servidor.address().port, token }), { mode: 0o600 });
  renameSync(`${ESTADO}.tmp`, ESTADO);
  armar();
});
