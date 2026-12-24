# Plano de implementação — QA no browser sem yml, passo a passo

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a `sw-browser-qa` deixa de guardar fluxos em YAML e passa a executar um passo por vez numa sessão viva de browser, devolvendo a tela a cada passo.

**Arquitetura:** `qa.mjs abrir` sobe `sessao.mjs` como processo destacado, que segura o Chrome e escuta HTTP em `127.0.0.1`; `qa.mjs passo` manda um passo e imprime a resposta; `qa.mjs fechar` repete no mobile, grava o relatório e encerra o processo. O executor de um passo, a leitura da tela e o relatório são os que já existem.

**Stack:** Node (ESM, `scripts/*.mjs`), Playwright 1.65.2 no cache da skill, testes com `node --test`.

**Onde fica o código:** a skill vive fora do repositório, em `~/.claude/skills/sw-browser-qa`. Cada caminho `scripts/…`, `tests/…`, `references/…` e `SKILL.md` deste plano é relativo a essa pasta, e os comandos de teste rodam de dentro dela. O repositório só recebe a publicação (Task 9).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhum fluxo gravado: `fluxos.yml` não é citado em `references/` nem em `scripts/`, e uma vez só no `SKILL.md` | Task 8, teste `não cita fluxos.yml fora do aviso`; Task 9, step 2 |
| Senha não vaza na saída de `passo` nem no `resultado.json` | Task 6, teste `a senha vem do .env e não aparece` |
| Sessão não fica órfã: após `fechar`, o PID do estado não existe | Task 6, teste `fechar encerra o processo e apaga o estado` |
| Cada `passo` com `ok: true` traz `url`, `botoes` e `campos` | Task 5, teste `abrir devolve o que está na tela` |

**Ajustes em relação ao spec (decididos ao planejar):**
- `scripts/fluxos.mjs` vira `scripts/passos.mjs` (o arquivo passa a tratar só de passo).
- O estado da sessão é um arquivo **por projeto** em `~/.cache/sw-browser-qa/sessoes/`, não um único: os testes rodam sem derrubar uma sessão real.
- Com a falha do desktop sem correção, o mobile não é repetido (um "ok" no mobile ao lado de uma falha confundiria o relatório).
- A coluna "Fluxo" sai do formato do mapa (`references/mapa.md`), porque não há mais fluxo para citar.
- O login ganha um fechamento próprio: `QA fechar --login` grava a sessão e não gera relatório.

---

### Task 1: Spike — o processo destacado sobrevive entre chamadas de terminal

**Arquivos:**
- Criar: nenhum (script descartável na pasta temporária da sessão, já apagado)

**Depende de:** nada

- [x] **Step 1: subir um servidor HTTP destacado e chamá-lo de outra chamada de terminal**

Feito em 2026-12-23, no Claude Code: `spawn(process.execPath, [...], { detached: true, stdio: 'ignore' })` + `unref()`; 20 s depois, duas chamadas `curl` separadas responderam com o mesmo PID e o contador subindo; `/fechar` encerrou o processo.

Deu certo se: a segunda chamada responde com o mesmo PID. **Resultado: passou.**
Não conferido: OpenCode (fica para o teste real do dono). Se lá falhar, o plano muda assim: `sessao.mjs` deixa de ser processo e `qa.mjs passo` passa a reexecutar, a cada chamada, a lista de passos guardada no arquivo de estado.

---

### Task 2: `passos.mjs` — validar, montar e expandir um passo

**Arquivos:**
- Criar: `scripts/passos.mjs`
- Teste: `tests/passos.test.mjs`

**Depende de:** nada

**Contrato que esta task publica:** `VERBOS`, `TELAS_VALIDAS`, `problemaDeTela(valor) -> string|null`, `validarPasso(passo) -> string|null`, `montarPasso(verbo, arg) -> passo` (lança erro com `codigo: 2`), `expandir(valor, rodada, vars) -> valor` (lança `codigo: 2` se faltar a variável).

- [x] **Step 1: escrever o teste que falha**

```js
// tests/passos.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validarPasso, montarPasso, expandir } from '../scripts/passos.mjs';

test('passo correto não tem problema', () => {
  for (const passo of [{ abrir: '/' }, { clicar: 'text=Novo' }, { preencher: { '#nome': 'X' } }, { esperar: 2 },
    { conferir: { texto: 'salvo' } }]) assert.equal(validarPasso(passo), null);
});

test('verbo desconhecido lista os verbos válidos', () => {
  assert.match(validarPasso({ apertar: 'text=Salvar' }), /^verbo desconhecido "apertar"; use abrir, clicar/);
});

test('argumento do tipo errado diz o tipo esperado', () => {
  assert.equal(validarPasso({ preencher: '#nome' }), 'preencher precisa de um mapa { seletor: valor }');
  assert.equal(validarPasso({ abrir: '' }), 'abrir precisa de um texto');
  assert.equal(validarPasso({ conferir: { cor: 'verde' } }), 'conferir precisa de um de texto, seletor, url, ausente');
  assert.equal(validarPasso({ conferir: { texto: null } }), 'conferir precisa de um texto em texto');
});

test('montarPasso lê JSON nos verbos de mapa e número em esperar e rolar', () => {
  assert.deepEqual(montarPasso('clicar', 'text=Salvar'), { clicar: 'text=Salvar' });
  assert.deepEqual(montarPasso('preencher', '{"#nome":"Padaria"}'), { preencher: { '#nome': 'Padaria' } });
  assert.deepEqual(montarPasso('esperar', '2'), { esperar: 2 });
  assert.deepEqual(montarPasso('esperar', '#lista'), { esperar: '#lista' });
});

test('montarPasso recusa com código 2 o que não dá para rodar', () => {
  assert.throws(() => montarPasso('preencher', '#nome'), { codigo: 2, message: /preencher precisa de JSON/ });
  assert.throws(() => montarPasso('apertar', 'x'), { codigo: 2, message: /verbo desconhecido "apertar"/ });
  assert.throws(() => montarPasso('clicar', undefined), { codigo: 2, message: /use: qa\.mjs passo <verbo> <argumento>/ });
});

test('expandir troca {{rodada}} e {{env:NOME}} em valores e chaves, sem mexer no original', () => {
  // Arrange
  const passo = { preencher: { '#nome': 'Padaria {{rodada}}', '#senha': '{{env:E2E_SENHA}}', '#qtd': 3 } };
  // Act
  const novo = expandir(passo, 'a1b2c3', { E2E_SENHA: 'segredo' });
  // Assert
  assert.deepEqual(novo, { preencher: { '#nome': 'Padaria a1b2c3', '#senha': 'segredo', '#qtd': 3 } });
  assert.equal(passo.preencher['#senha'], '{{env:E2E_SENHA}}');
});

test('expandir sai com código 2 e o nome da variável que falta', () => {
  assert.throws(() => expandir({ preencher: { '#senha': '{{env:NAO_EXISTE}}' } }, 'x', {}),
    { codigo: 2, message: 'falta a variável NAO_EXISTE no ambiente ou no .env da raiz' });
});
```

- [x] **Step 2: rodar o teste e confirmar que falha**

Rode: `node --test tests/passos.test.mjs`
Esperado: FALHA com `Cannot find module … scripts/passos.mjs`

- [x] **Step 3: escrever o mínimo que faz passar**

```js
// scripts/passos.mjs
// Um passo é { verbo: argumento }. Valida, monta a partir da linha de comando e troca {{rodada}} e {{env:NOME}}.
import { erro } from './deps.mjs';

export const VERBOS = ['abrir', 'clicar', 'preencher', 'selecionar', 'esperar', 'tecla', 'passar', 'rolar', 'conferir'];
const CRITERIOS = ['texto', 'seletor', 'url', 'ausente'];
export const TELAS_VALIDAS = ['desktop', 'mobile', 'ambas'];
export const problemaDeTela = (valor) => (TELAS_VALIDAS.includes(valor) ? null
  : `use desktop, mobile ou ambas (veio ${valor})`);
const texto = (v) => typeof v === 'string' && v.trim() !== '';
const mapa = (v) => v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length > 0;
const ARGUMENTO = {
  abrir: [texto, 'um texto'], clicar: [texto, 'um texto'], passar: [texto, 'um texto'], tecla: [texto, 'um texto'],
  preencher: [mapa, 'um mapa { seletor: valor }'], selecionar: [mapa, 'um mapa { seletor: valor }'],
  esperar: [(v) => texto(v) || typeof v === 'number', 'um seletor ou um número'],
  rolar: [(v) => texto(v) || typeof v === 'number', 'um seletor ou um número'],
};

export function validarPasso(passo) {
  const [verbo] = Object.keys(passo);
  if (!VERBOS.includes(verbo)) return `verbo desconhecido "${verbo}"; use ${VERBOS.join(', ')}`;
  if (verbo !== 'conferir') {
    const [valido, esperado] = ARGUMENTO[verbo];
    return valido(passo[verbo]) ? null : `${verbo} precisa de ${esperado}`;
  }
  const criterio = passo.conferir && typeof passo.conferir === 'object' ? Object.keys(passo.conferir) : [];
  if (criterio.length !== 1 || !CRITERIOS.includes(criterio[0])) return `conferir precisa de um de ${CRITERIOS.join(', ')}`;
  return texto(passo.conferir[criterio[0]]) ? null : `conferir precisa de um texto em ${criterio[0]}`;
}

// `passo clicar "text=Salvar"` · `passo preencher '{"#nome":"X"}'` · `passo esperar 2`
export function montarPasso(verbo, arg) {
  if (!verbo || arg === undefined) throw erro(2, 'use: qa.mjs passo <verbo> <argumento>');
  let valor = arg;
  if (['preencher', 'selecionar', 'conferir'].includes(verbo)) {
    try {
      valor = JSON.parse(arg);
    } catch {
      throw erro(2, `${verbo} precisa de JSON, ex.: '{"#nome":"Padaria"}' (veio ${arg})`);
    }
  } else if (['esperar', 'rolar'].includes(verbo) && /^\d+(\.\d+)?$/.test(arg)) valor = Number(arg);
  const passo = { [verbo]: valor };
  const problema = validarPasso(passo);
  if (problema) throw erro(2, problema);
  return passo;
}

export function expandir(valor, rodada, vars) {
  if (typeof valor === 'string') {
    return valor.replaceAll('{{rodada}}', rodada).replace(/\{\{env:([A-Za-z_][A-Za-z0-9_]*)\}\}/g, (_, nome) => {
      if (vars[nome] === undefined) throw erro(2, `falta a variável ${nome} no ambiente ou no .env da raiz`);
      return vars[nome];
    });
  }
  if (Array.isArray(valor)) return valor.map((v) => expandir(v, rodada, vars));
  if (valor && typeof valor === 'object') {
    return Object.fromEntries(Object.entries(valor).map(([k, v]) => [expandir(k, rodada, vars), expandir(v, rodada, vars)]));
  }
  return valor;
}
```

- [x] **Step 4: rodar o teste e confirmar que passa**

Rode: `node --test tests/passos.test.mjs`
Esperado: PASSA (7 testes)

---

### Task 3: sessão salva, `.env` e arquivo de estado

**Arquivos:**
- Alterar: `scripts/login.mjs`
- Alterar: `scripts/deps.mjs`
- Teste: `tests/login.test.mjs`

**Depende de:** nada

**Contrato que esta task publica:** de `login.mjs`: `lerDotenv(raiz) -> objeto`, `arquivoDeSessao(raiz, alvo) -> caminho`, `sessaoSalva(raiz, alvo) -> caminho|null` (lança `codigo: 2` se ilegível), `comandoCodegen(raiz, alvo) -> string`. De `deps.mjs`: `estadoDe(raiz) -> caminho`.

- [x] **Step 1: acrescentar os testes que falham no fim de `tests/login.test.mjs`**

Troque a linha de import de `escolherLogin` por esta e acrescente os testes no fim do arquivo (os testes antigos de `escolherLogin` ficam até a Task 7):

```js
import { arquivoDeSessao, comandoCodegen, escolherLogin, lerDotenv, sessaoSalva } from '../scripts/login.mjs';
import { estadoDe } from '../scripts/deps.mjs';
```

```js
test('sessaoSalva devolve o arquivo do host, null sem arquivo e código 2 se ilegível', () => {
  // Arrange
  const r = raiz();
  const arquivo = join(r, 'docs/e2e/.auth/localhost:8080.json');
  // Act + Assert
  assert.equal(arquivoDeSessao(r, ALVO), arquivo);
  assert.equal(sessaoSalva(r, ALVO), null);
  mkdirSync(join(r, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(arquivo, '{}');
  assert.equal(sessaoSalva(r, ALVO), arquivo);
  writeFileSync(arquivo, '{');
  assert.throws(() => sessaoSalva(r, ALVO), { codigo: 2, message: /sessão .*localhost:8080\.json ilegível/ });
});

test('lerDotenv lê o .env da raiz com aspas e ignora comentário', () => {
  const r = raiz();
  writeFileSync(join(r, '.env'), '# teste\nE2E_USUARIO=qa@x.com\nE2E_SENHA="com espaço"\n');
  assert.deepEqual(lerDotenv(r), { E2E_USUARIO: 'qa@x.com', E2E_SENHA: 'com espaço' });
  assert.deepEqual(lerDotenv(raiz()), {});
});

test('comandoCodegen grava a sessão no caminho relativo à raiz', () => {
  assert.equal(comandoCodegen(raiz(), ALVO),
    'npx playwright@1.65.2 codegen --save-storage=docs/e2e/.auth/localhost:8080.json http://localhost:8080');
});

test('cada projeto tem o seu arquivo de estado, fora do projeto', () => {
  const [a, b] = [raiz(), raiz()];
  assert.notEqual(estadoDe(a), estadoDe(b));
  assert.equal(estadoDe(a), estadoDe(`${a}/`));
  assert.ok(!estadoDe(a).startsWith(a));
  assert.match(estadoDe(a), /sw-browser-qa\/sessoes\/[0-9a-f]{12}\.json$/);
});
```

- [x] **Step 2: rodar o teste e confirmar que falha**

Rode: `node --test tests/login.test.mjs`
Esperado: FALHA com `does not provide an export named 'arquivoDeSessao'`

- [x] **Step 3: implementar**

Em `scripts/deps.mjs`, troque os imports de `node:path` e acrescente `estadoDe` depois de `CACHE`:

```js
import { createHash } from 'node:crypto';
import { join, resolve } from 'node:path';
```

```js
// um arquivo de estado da sessão viva por projeto, fora do projeto
export const estadoDe = (raiz) => join(CACHE, 'sessoes',
  `${createHash('sha1').update(resolve(raiz)).digest('hex').slice(0, 12)}.json`);
```

Em `scripts/login.mjs`: ponha `export` na frente de `function lerDotenv`, troque o import de `./deps.mjs` por `import { VERSOES, erro } from './deps.mjs';` e acrescente no fim:

```js
export const arquivoDeSessao = (raiz, alvo) => join(raiz, 'docs/e2e/.auth', `${new URL(alvo).host}.json`);

// caminho da sessão salva do host; null se não há
export function sessaoSalva(raiz, alvo) {
  const arquivo = arquivoDeSessao(raiz, alvo);
  if (!existsSync(arquivo)) return null;
  try {
    JSON.parse(readFileSync(arquivo, 'utf8'));
  } catch {
    throw erro(2, `sessão ${arquivo} ilegível: apague o arquivo e rode de novo`);
  }
  return arquivo;
}

export const comandoCodegen = (raiz, alvo) => `npx playwright@${VERSOES.playwright} codegen `
  + `--save-storage=${relative(raiz, arquivoDeSessao(raiz, alvo))} ${alvo}`;
```

- [x] **Step 4: rodar o teste e confirmar que passa**

Rode: `node --test tests/login.test.mjs`
Esperado: PASSA (9 testes: 5 antigos + 4 novos)

---

### Task 4: expor o que a sessão reaproveita do executor e da leitura de tela

**Arquivos:**
- Alterar: `scripts/executor.mjs`
- Alterar: `scripts/telas.mjs`
- Teste: `tests/ver.test.mjs` (existente, sem mudança)

**Depende de:** Task 2

**Contrato que esta task publica:** de `executor.mjs`: `executar(page, passo, alvo, ver)`, `ouvir(page, r)` (liga console, erro de página e rede com erro em `r.console` e `r.rede`), `largura(page) -> [rolagem, visivel]`, `nomeDoPrint(nome, tela, passo) -> string`, `rodarFluxo(browser, fluxo, { …, vars })`. De `telas.mjs`: `ler(page) -> { titulo, botoes, links, campos }`.

Refatoração sem mudança de comportamento: a prova é a suíte existente continuar verde.

- [x] **Step 1: alterar `scripts/executor.mjs`**

Troque o import de `expandir`:

```js
import { expandir } from './passos.mjs';
```

Ponha `export` na frente de `async function executar` e de `const largura`. Substitua o início de `rodarFluxo` (da assinatura até o fim dos três `page.on`) e a linha do `expandir` por:

```js
// erro de console, erro de página e resposta 4xx/5xx; a falha de recurso já sai em `rede`, no console seria duplicada
export function ouvir(page, r) {
  page.on('console', (m) => {
    if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) r.console.push(m.text());
  });
  page.on('pageerror', (e) => r.console.push(e.message));
  page.on('response', (resp) => {
    if (resp.status() >= 400 && !resp.url().endsWith('/favicon.ico')) r.rede.push(`${resp.status()} ${resp.request().method()} ${resp.url()}`);
  });
}

export const nomeDoPrint = (nome, tela, passo) => `${nome.normalize('NFD').replace(/[\u0300-\u036f]/g, '')
  .replace(/[^A-Za-z0-9]+/g, '-').toLowerCase()}-${tela}-passo${passo}.png`;

export async function rodarFluxo(browser, fluxo, { alvo, tela, sessao, pasta, rodada, tempo, ver = false, vars = {} }) {
  const ctx = await browser.newContext({ ...TELAS[tela](ver), ...(sessao ? { storageState: sessao } : {}) });
  const page = await ctx.newPage();
  page.setDefaultTimeout(tempo);
  const r = { fluxo: fluxo.nome, tela, ok: true, console: [], rede: [], estouros: [] };
  ouvir(page, r);
```

```js
      await executar(page, expandir(passo, rodada, vars), alvo, ver);
```

No `catch` de `rodarFluxo`, a linha que monta o nome do print vira:

```js
    const print = nomeDoPrint(fluxo.nome, tela, atual);
```

- [x] **Step 2: alterar `scripts/telas.mjs`**

A linha que declara `ler` ganha `export`:

```js
export const ler = (page) => page.evaluate(() => {
```

- [x] **Step 3: rodar os testes da área e confirmar que continuam passando**

Rode: `node --test tests/ver.test.mjs tests/rodar.test.mjs`
Esperado: PASSA (os mesmos testes de antes; nenhum teste novo nesta task)

---

### Task 5: sessão viva — `abrir` e `passo`

**Arquivos:**
- Criar: `scripts/sessao.mjs`
- Alterar: `scripts/qa.mjs`
- Criar: `tests/servidor.mjs`
- Teste: `tests/sessao.test.mjs`

**Depende de:** Tasks 2, 3 e 4

**Contrato que esta task publica:** comandos `qa.mjs abrir --raiz <p> --alvo <url> [--rota /] [--nome <texto>] [--tela desktop|mobile|ambas] [--tempo 10] [--ver]`, `qa.mjs passo <verbo> <argumento> [--raiz <p>]` e `qa.mjs fechar [--raiz <p>]` (nesta task, `fechar` só encerra). `abrir` e `passo` imprimem um JSON `{ ok, url, titulo, botoes, links, campos, console, rede, estouro }`, mais `passo`, `motivo`, `erro`, `print` (caminho completo) na falha; saem com 0 (passou), 1 (o passo falhou) ou 2 (algo a resolver). `tests/servidor.mjs` exporta `subir() -> { alvo, fechar() }` e `qa(args, env) -> { status, out, err }`.

- [x] **Step 1: criar `tests/servidor.mjs` (o app de exemplo servido por HTTP, tirado do `rodar.test.mjs`)**

```js
// O app de exemplo servido por HTTP e o `qa` chamado como processo, para os testes de sessão e de telas.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const AQUI = dirname(fileURLToPath(import.meta.url));
const QA = join(AQUI, '..', 'scripts', 'qa.mjs');
const pagina = (res, corpo) => { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); res.end(corpo); };

export async function subir() {
  const servidor = createServer((req, res) => {
    const caminho = new URL(req.url, 'http://x').pathname;
    if (caminho === '/api/quebrada') { res.writeHead(500); return res.end('erro'); }
    if (caminho === '/privada') { res.writeHead(302, { location: '/login.html' }); return res.end(); }
    if (caminho === '/aspas') return pagina(res, '<title>Aspas</title><input id=\'a"b\' name="busca">');
    if (caminho === '/clientes') return pagina(res, '<title>Clientes</title><a href="/clientes/7">Padaria</a><a href="/ajuda">Ajuda</a>');
    if (caminho === '/clientes/7') return pagina(res, '<title>Cliente 7</title><label for="nome">Nome</label><input id="nome"><button>Salvar</button><button>Excluir</button>');
    if (caminho === '/lento') { setTimeout(() => pagina(res, '<p>lento</p>'), 3000); return undefined; }
    const arquivo = join(AQUI, 'app', caminho === '/' ? 'index.html' : caminho);
    if (!existsSync(arquivo)) { res.writeHead(404); return res.end(); }
    return pagina(res, readFileSync(arquivo));
  });
  await new Promise((ok) => servidor.listen(0, '127.0.0.1', ok));
  return { alvo: `http://127.0.0.1:${servidor.address().port}`, fechar: () => servidor.close() };
}

// spawn assíncrono: o servidor de teste roda neste mesmo processo
export function qa(args, env = {}) {
  const limpo = { ...process.env, ...env };
  if (!env.E2E_USUARIO) { delete limpo.E2E_USUARIO; delete limpo.E2E_SENHA; }
  return new Promise((ok) => {
    const p = spawn('node', [QA, ...args], { env: limpo });
    let out = ''; let err = '';
    p.stdout.on('data', (d) => { out += d; });
    p.stderr.on('data', (d) => { err += d; });
    p.on('close', (status) => ok({ status, out: out.trim(), err }));
  });
}
```

- [x] **Step 2: escrever os testes que falham**

```js
// tests/sessao.test.mjs
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { estadoDe } from '../scripts/deps.mjs';
import { qa, subir } from './servidor.mjs';

let app;
let alvo;
before(async () => { app = await subir(); alvo = app.alvo; });
after(() => app.fechar());

// projeto vazio; a sessão que o teste esquecer aberta é encerrada no fim dele
function projeto(t) {
  const raiz = mkdtempSync(join(tmpdir(), 'qa-sessao-'));
  t.after(() => qa(['fechar', '--raiz', raiz]));
  return raiz;
}
const abrir = (raiz, ...mais) => qa(['abrir', '--raiz', raiz, '--alvo', alvo, '--tempo', '1', ...mais]);
const passo = (raiz, verbo, arg, env) => qa(['passo', verbo, arg, '--raiz', raiz], env);
const vivo = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } };
const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));

test('abrir devolve o que está na tela e o passo seguinte usa o nome real', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const aberto = await abrir(raiz);
  const clique = await passo(raiz, 'clicar', 'text=Novo cliente');
  // Assert
  assert.equal(aberto.status, 0, aberto.err);
  const tela = JSON.parse(aberto.out);
  assert.deepEqual([tela.ok, tela.url, tela.titulo, tela.botoes, tela.campos],
    [true, `${alvo}/`, 'Clientes', ['Novo cliente', 'Salvar'], ['nome']]);
  assert.deepEqual([tela.console, tela.rede, tela.estouro], [[], [], null]);
  assert.equal(clique.status, 0, clique.err);
  const depois = JSON.parse(clique.out);
  assert.deepEqual([depois.ok, depois.url, depois.botoes, depois.campos], [true, `${alvo}/`, ['Novo cliente', 'Salvar'], ['nome']]);
});

test('passo que falha sai com 1, diz o motivo e grava o print; o seguinte usa a mesma sessão', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--nome', 'Botão sumiu');
  // Act
  const falhou = await passo(raiz, 'clicar', 'text=Excluir tudo');
  const corrigido = await passo(raiz, 'clicar', 'text=Novo cliente');
  // Assert
  assert.equal(falhou.status, 1, falhou.err);
  const f = JSON.parse(falhou.out);
  assert.deepEqual([f.ok, f.passo, f.motivo, f.erro], [false, 2, 'seletor', 'não achei text=Excluir tudo']);
  assert.match(f.print, /docs\/e2e\/relatorios\/[^/]+\/botao-sumiu-desktop-passo2\.png$/);
  assert.ok(existsSync(f.print));
  assert.deepEqual(f.botoes, ['Novo cliente', 'Salvar']);
  assert.equal(corrigido.status, 0, corrigido.err);
  assert.equal(JSON.parse(corrigido.out).ok, true);
});

test('console, rede com erro e página mais larga que a tela aparecem na resposta', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const aberto = JSON.parse((await abrir(raiz, '--rota', '/erro.html', '--tela', 'mobile')).out);
  const depois = JSON.parse((await passo(raiz, 'esperar', '1')).out);
  // Assert: o erro pode chegar na resposta do abrir ou na do passo seguinte, nunca nas duas
  assert.deepEqual([...aberto.console, ...depois.console], ['falhou ao montar o gráfico']);
  assert.deepEqual([...aberto.rede, ...depois.rede], [`500 GET ${alvo}/api/quebrada`]);
  assert.deepEqual([aberto.estouro.largura >= 600, aberto.estouro.tela, depois.estouro], [true, 393, null]);
});

test('página lenta falha por tempo', async (t) => {
  const r = await abrir(projeto(t), '--rota', '/lento');
  assert.equal(r.status, 1, r.err);
  assert.deepEqual([JSON.parse(r.out).ok, JSON.parse(r.out).motivo], [false, 'tempo']);
});

test('variável que falta sai com 2, diz o nome e mostra o codegen', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--rota', '/login.html');
  // Act
  const r = await passo(raiz, 'preencher', '{"#senha":"{{env:NAO_EXISTE}}"}');
  // Assert
  assert.equal(r.status, 2);
  assert.match(r.err, /falta a variável NAO_EXISTE no ambiente ou no \.env da raiz/);
  assert.match(r.err, /O usuário roda \(abre uma janela\):\n {2}npx playwright@1\.65\.2 codegen --save-storage=docs\/e2e\/\.auth\//);
});

test('abrir de novo encerra a sessão esquecida do mesmo projeto', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz);
  const { pid: antiga } = JSON.parse(readFileSync(estadoDe(raiz), 'utf8'));
  // Act
  const segunda = await abrir(raiz);
  await espera(500);
  // Assert
  const { pid: nova } = JSON.parse(readFileSync(estadoDe(raiz), 'utf8'));
  assert.equal(segunda.status, 0, segunda.err);
  assert.notEqual(nova, antiga);
  assert.deepEqual([vivo(antiga), vivo(nova)], [false, true]);
});

test('alvo fora do ar sai com 2 e não deixa sessão aberta', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const r = await qa(['abrir', '--raiz', raiz, '--alvo', 'http://127.0.0.1:1', '--tempo', '1']);
  // Assert
  assert.equal(r.status, 2);
  assert.match(r.err, /^ERRO: alvo fora do ar: não abriu \//);
  assert.equal(existsSync(estadoDe(raiz)), false);
});

test('passo sem sessão aberta e passo inválido saem com 2', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const semSessao = await passo(raiz, 'clicar', 'text=Salvar');
  const invalido = await passo(raiz, 'apertar', 'x');
  // Assert
  assert.equal(semSessao.status, 2);
  assert.match(semSessao.err, /não há sessão aberta: rode "qa\.mjs abrir/);
  assert.equal(invalido.status, 2);
  assert.match(invalido.err, /verbo desconhecido "apertar"/);
});

test('alvo sem http, tela inválida, tempo inválido e sessão salva corrompida saem com 2 sem abrir nada', async (t) => {
  // Arrange
  const raiz = projeto(t);
  const corrompida = projeto(t);
  mkdirSync(join(corrompida, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(join(corrompida, `docs/e2e/.auth/${new URL(alvo).host}.json`), '{');
  // Act
  const semHttp = await qa(['abrir', '--raiz', raiz, '--alvo', '127.0.0.1:8080']);
  const tela = await abrir(raiz, '--tela', 'celular');
  const tempo = await qa(['abrir', '--raiz', raiz, '--alvo', alvo, '--tempo', 'zero']);
  const sessao = await abrir(corrompida);
  // Assert
  assert.match(semHttp.err, /--alvo precisa começar com http:\/\/ ou https:\/\//);
  assert.match(tela.err, /--tela: use desktop, mobile ou ambas/);
  assert.match(tempo.err, /--tempo: use um número de segundos maior que zero/);
  assert.match(sessao.err, /sessão .*\.auth\/.*\.json ilegível/);
  assert.deepEqual([semHttp.status, tela.status, tempo.status, sessao.status], [2, 2, 2, 2]);
  assert.deepEqual([existsSync(estadoDe(raiz)), existsSync(estadoDe(corrompida))], [false, false]);
});
```

- [x] **Step 3: rodar e confirmar que falha**

Rode: `node --test tests/sessao.test.mjs`
Esperado: FALHA (o comando `abrir` não existe: `ERRO: use: qa.mjs preparar|validar|…`, status 2 onde se espera 0)

- [x] **Step 4: criar `scripts/sessao.mjs`**

```js
// Sessão viva: segura o browser entre um `passo` e outro. Quem sobe é o `qa.mjs abrir`; fala por HTTP em 127.0.0.1.
import { randomBytes } from 'node:crypto';
import { mkdirSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { join } from 'node:path';
import { erro, estadoDe, limpar } from './deps.mjs';
import { TELAS, abrirBrowser, executar, largura, nomeDoPrint, ouvir } from './executor.mjs';
import { comandoCodegen, lerDotenv } from './login.mjs';
import { expandir } from './passos.mjs';
import { ler } from './telas.mjs';

const { raiz, alvo, nome, tela, tempo, ver, sessao, pasta } = JSON.parse(process.argv[2]);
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
const segredos = new Set();  // valores vindos de {{env:…}}: nunca saem na resposta nem no relatório
let falha = null;            // a do último passo; some quando o passo seguinte passa
let vistos = { console: 0, rede: 0 };

const mascarar = (texto) => [...segredos].reduce((t, s) => t.replaceAll(s, '***'), texto);

// a tela depois do passo; se a página ainda está trocando, tenta mais uma vez
const olhar = async () => {
  await page.waitForLoadState().catch(() => {});
  return ler(page).catch(() => page.waitForTimeout(300).then(() => ler(page))).catch(() => ({}));
};

async function passo(p) {
  const numero = passos.length + 1;
  for (const [, variavel] of JSON.stringify(p).matchAll(/\{\{env:([A-Za-z_][A-Za-z0-9_]*)\}\}/g)) {
    if (vars[variavel]) segredos.add(vars[variavel]);
  }
  let expandido;
  try {
    expandido = expandir(p, rodada, vars);
  } catch (e) {
    throw erro(2, `${e.message}. Sem usuário de teste, o usuário roda (abre uma janela):\n  ${comandoCodegen(raiz, alvo)}`);
  }
  try {
    await executar(page, expandido, alvo, ver);
    passos.push(p);
    falha = null;
  } catch (e) {
    falha = { passo: numero, motivo: e.motivo || 'tempo', erro: limpar(e.message), url: page.url(),
      print: nomeDoPrint(nome, primeira, numero), fora_do_ar: Boolean(e.foraDoAr) };
    mkdirSync(pasta, { recursive: true });
    await page.screenshot({ path: join(pasta, falha.print) }).catch(() => { falha.print = null; });
  }
  const [rolagem, visivel] = await largura(page);
  let estouro = null;
  if (rolagem > visivel && !r.estouros.some((e) => e.url === page.url())) {
    estouro = { passo: numero, url: page.url(), largura: rolagem, tela: visivel };
    r.estouros.push(estouro);
  }
  const novo = { console: r.console.slice(vistos.console), rede: r.rede.slice(vistos.rede) };
  vistos = { console: r.console.length, rede: r.rede.length };
  return { ok: !falha, ...falha, ...(falha?.print ? { print: join(pasta, falha.print) } : {}),
    url: page.url(), ...(await olhar()), ...novo, estouro };
}

async function fechar() {
  return {};
}

let ocioso;
const encerrar = async () => {
  rmSync(ESTADO, { force: true });
  await browser.close().catch(() => {});
  process.exit(0);
};
// sessão esquecida aberta morre sozinha depois de 10 minutos sem passo
const armar = () => { clearTimeout(ocioso); ocioso = setTimeout(encerrar, 10 * 60 * 1000); };

const servidor = createServer(async (req, res) => {
  armar();
  let corpo = '';
  for await (const parte of req) corpo += parte;
  const fim = req.url === '/fechar';
  let saida;
  try {
    saida = await (fim ? fechar(JSON.parse(corpo)) : passo(JSON.parse(corpo)));
  } catch (e) {
    saida = { codigo: e.codigo ?? 1, erro: e.codigo ? e.message : limpar(e.message) };
  }
  // o estado some antes da resposta: quando o `fechar` volta, a sessão já não existe para o próximo comando
  if (fim) rmSync(ESTADO, { force: true });
  res.end(mascarar(JSON.stringify(saida)), () => { if (fim) encerrar(); });
});
servidor.listen(0, '127.0.0.1', () => {
  // grava inteiro e só então troca o nome: o `abrir` nunca lê o arquivo pela metade
  writeFileSync(`${ESTADO}.tmp`, JSON.stringify({ pid: process.pid, porta: servidor.address().port }));
  renameSync(`${ESTADO}.tmp`, ESTADO);
  armar();
});
```

- [x] **Step 5: ligar os comandos em `scripts/qa.mjs`**

Troque os imports de `node:child_process`, `node:fs`, `node:path` e `./deps.mjs`, e acrescente os de `./login.mjs` e `./passos.mjs` (os imports antigos de `./fluxos.mjs` e `escolherLogin` ficam até a Task 7):

```js
import { spawn, spawnSync } from 'node:child_process';
import { appendFileSync, existsSync, mkdirSync, openSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { request } from 'node:http';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { CACHE, VERSOES, dep, erro, estadoDe, limpar } from './deps.mjs';
import { escolherLogin, sessaoSalva } from './login.mjs';
import { montarPasso, problemaDeTela as telaInvalida } from './passos.mjs';
```

Renomeie o auxiliar `const abrir = (ver = false) => abrirBrowser(ver)…` para `abrirChrome` (e as duas chamadas dele, em `rodar` e `telas`). Depois de `conferirAlvo`, acrescente:

```js
const SESSAO = join(dirname(fileURLToPath(import.meta.url)), 'sessao.mjs');

// sem prazo de resposta: com janela, o `fechar` espera o usuário fechar a janela da falha
const pedir = (porta, caminho, corpo) => new Promise((ok, falhou) => {
  const req = request({ host: '127.0.0.1', port: porta, path: caminho, method: 'POST' }, (res) => {
    let texto = '';
    res.on('data', (d) => { texto += d; });
    res.on('end', () => ok(JSON.parse(texto)));
  });
  req.on('error', falhou);
  req.end(JSON.stringify(corpo));
});

async function falar(raiz, caminho, corpo) {
  const estado = estadoDe(raiz);
  if (!existsSync(estado)) throw erro(2, 'não há sessão aberta: rode "qa.mjs abrir --alvo <url> --rota <caminho>" primeiro');
  let saida;
  try {
    saida = await pedir(JSON.parse(readFileSync(estado, 'utf8')).porta, caminho, corpo);
  } catch {
    rmSync(estado, { force: true });
    throw erro(2, 'a sessão caiu: rode "qa.mjs abrir" de novo');
  }
  if (saida.codigo) throw erro(saida.codigo, saida.erro);
  return saida;
}

async function abrirSessao({ raiz, alvo, rota, nome, tela, tempo, ver }) {
  conferirAlvo(alvo);
  const problema = telaInvalida(tela);
  if (problema) throw erro(2, `--tela: ${problema}`);
  const segundos = Number(tempo);
  if (!(segundos > 0)) throw erro(2, `--tempo: use um número de segundos maior que zero (veio ${tempo})`);
  dep('playwright'); // sem a dependência, falha aqui com a dica do preparar, e não dentro do processo da sessão
  const config = { raiz, alvo, nome: nome ?? rota, tela, tempo: segundos * 1000, ver, sessao: sessaoSalva(raiz, alvo),
    pasta: join(raiz, 'docs/e2e/relatorios', carimbo()) };
  const estado = estadoDe(raiz);
  if (existsSync(estado)) { // sessão esquecida de uma rodada anterior
    try {
      process.kill(JSON.parse(readFileSync(estado, 'utf8')).pid);
    } catch { /* já tinha morrido */ }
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
    await falar(raiz, '/fechar', {});
    throw erro(2, `alvo fora do ar: ${r.erro}`);
  }
  return r;
}

// imprime a tela e devolve o código de saída: 0 passou, 1 o passo falhou
function mostrar(r) {
  console.log(JSON.stringify(r, null, 2));
  return r.ok ? 0 : 1;
}
```

No `parseArgs`, acrescente as opções e leia três posicionais:

```js
    ({ positionals: [comando, verbo, argumento], values: opcoes } = parseArgs({ allowPositionals: true, options: {
      raiz: { type: 'string', default: '.' }, alvo: { type: 'string' }, fluxo: { type: 'string' },
      rota: { type: 'string', default: '/' }, nome: { type: 'string' }, tempo: { type: 'string', default: '10' },
      tela: { type: 'string' }, ver: { type: 'boolean', default: false },
      pasta: { type: 'string' }, formato: { type: 'string' }, logo: { type: 'string' }, rotas: { type: 'string' } } }));
```

Declare `let verbo; let argumento;` junto de `let comando;` e acrescente, antes do `else throw erro(2, 'use: …')`:

```js
  else if (comando === 'abrir') process.exitCode = mostrar(await abrirSessao({ ...opcoes, tela: opcoes.tela ?? 'ambas' }));
  else if (comando === 'passo') process.exitCode = mostrar(await falar(opcoes.raiz, '/passo', montarPasso(verbo, argumento)));
  else if (comando === 'fechar') await falar(opcoes.raiz, '/fechar', {});
```

- [x] **Step 6: rodar e confirmar que passa**

Rode: `node --test tests/sessao.test.mjs`
Esperado: PASSA (9 testes). Depois: `ls ~/.cache/sw-browser-qa/sessoes/*.json 2>/dev/null` não lista nada (nenhuma sessão ficou aberta).

---

### Task 6: `fechar` — relatório, repetição no mobile e login

**Arquivos:**
- Alterar: `scripts/sessao.mjs`
- Alterar: `scripts/qa.mjs`
- Teste: `tests/sessao.test.mjs`

**Depende de:** Task 5

**Contrato que esta task publica:** `qa.mjs fechar [--raiz <p>]` grava `resultado.json` e `relatorio.html`, imprime a pasta e sai com 0 (tudo ok) ou 1 (algo falhou); `qa.mjs fechar --login` grava a sessão em `docs/e2e/.auth/<host>.json`, imprime o caminho e não gera relatório. O `resultado.json` mantém os campos de hoje (`alvo`, `quando`, `resultados[]` com `fluxo`, `tela`, `ok`, `passo`, `motivo`, `erro`, `url`, `print`, `console`, `rede`, `estouros`, `viewport`, `client_width`).

- [x] **Step 1: acrescentar os testes que falham no fim de `tests/sessao.test.mjs`**

Acrescente `readdirSync` ao import de `node:fs` e:

```js
const resultadoDe = (pasta) => JSON.parse(readFileSync(join(pasta, 'resultado.json'), 'utf8')).resultados;

test('fechar grava o resultado e repete no mobile os passos que deram certo', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--nome', 'Cadastro');
  await passo(raiz, 'clicar', 'text=Excluir tudo'); // falha e é corrigida: não entra na repetição
  await passo(raiz, 'clicar', 'text=Novo cliente');
  await passo(raiz, 'preencher', '{"#nome":"Padaria {{rodada}}"}');
  await passo(raiz, 'clicar', 'text=Salvar');
  await passo(raiz, 'conferir', '{"texto":"Cliente salvo: Padaria"}');
  // Act
  const r = await qa(['fechar', '--raiz', raiz]);
  // Assert
  assert.equal(r.status, 0, r.err);
  assert.match(r.out, /docs\/e2e\/relatorios\/[^/]+$/);
  assert.deepEqual(resultadoDe(r.out).map((x) => [x.fluxo, x.tela, x.ok, x.viewport, x.client_width]),
    [['Cadastro', 'desktop', true, 1920, 1920], ['Cadastro', 'mobile', true, 393, 393]]);
  assert.match(readFileSync(join(r.out, 'relatorio.html'), 'utf8'), /✓ Cadastro <small>mobile/);
});

test('falha sem correção fecha com 1, guarda passo, motivo e print, e não repete no mobile', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--nome', 'Conferir errado');
  await passo(raiz, 'conferir', '{"texto":"Pedido enviado"}');
  // Act
  const r = await qa(['fechar', '--raiz', raiz]);
  // Assert
  assert.equal(r.status, 1, r.err);
  const [desktop, ...resto] = resultadoDe(r.out);
  assert.deepEqual([desktop.ok, desktop.passo, desktop.motivo, desktop.print], [false, 2, 'conferir', 'conferir-errado-desktop-passo2.png']);
  assert.ok(existsSync(join(r.out, desktop.print)));
  assert.deepEqual(resto, []);
  assert.match(readFileSync(join(r.out, 'relatorio.html'), 'utf8'), /✗ Conferir errado/);
});

test('--tela mobile roda só no mobile, com o estouro de largura no resultado', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--rota', '/erro.html', '--tela', 'mobile');
  await passo(raiz, 'esperar', '1');
  // Act
  const r = await qa(['fechar', '--raiz', raiz]);
  // Assert
  const resultados = resultadoDe(r.out);
  assert.deepEqual(resultados.map((x) => [x.tela, x.viewport, x.console, x.rede]),
    [['mobile', 393, ['falhou ao montar o gráfico'], [`500 GET ${alvo}/api/quebrada`]]]);
  assert.deepEqual(resultados[0].estouros.map((e) => [e.largura >= 600, e.tela]), [[true, 393]]);
});

test('a senha vem do .env e não aparece na saída nem no resultado', async (t) => {
  // Arrange
  const raiz = projeto(t);
  writeFileSync(join(raiz, '.env'), 'E2E_USUARIO=qa@exemplo.com\nE2E_SENHA=segredo\n');
  await abrir(raiz, '--rota', '/login.html', '--tela', 'desktop');
  // Act: o texto conferido é a própria senha, que não está na tela: o erro citaria o valor
  const conferido = await passo(raiz, 'conferir', '{"texto":"{{env:E2E_SENHA}}"}');
  const fechado = await qa(['fechar', '--raiz', raiz]);
  // Assert
  assert.equal(conferido.status, 1, conferido.err);
  assert.equal(JSON.parse(conferido.out).erro, 'o texto "***" não apareceu');
  const gravado = readFileSync(join(fechado.out, 'resultado.json'), 'utf8') + readFileSync(join(fechado.out, 'relatorio.html'), 'utf8');
  assert.ok(!(conferido.out + gravado).includes('segredo'));
  assert.match(gravado, /o texto \\"\*\*\*\\" não apareceu/);
});

test('login por passos com fechar --login grava a sessão, sem relatório, e a próxima sessão entra logada', async (t) => {
  // Arrange
  const raiz = projeto(t);
  const env = { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'segredo' };
  await qa(['abrir', '--raiz', raiz, '--alvo', alvo, '--tempo', '2', '--rota', '/login.html'], env);
  await passo(raiz, 'preencher', '{"#email":"{{env:E2E_USUARIO}}","#senha":"{{env:E2E_SENHA}}"}');
  await passo(raiz, 'clicar', 'text=Entrar');
  const entrou = await passo(raiz, 'conferir', '{"texto":"Área restrita"}');
  // Act
  const login = await qa(['fechar', '--raiz', raiz, '--login']);
  const area = await abrir(raiz, '--rota', '/area.html');
  // Assert
  assert.equal(entrou.status, 0, entrou.out + entrou.err);
  assert.equal(login.status, 0, login.err);
  assert.equal(login.out, join(raiz, `docs/e2e/.auth/${new URL(alvo).host}.json`));
  assert.deepEqual(readdirSync(join(raiz, 'docs/e2e')), ['.auth']);
  assert.deepEqual([JSON.parse(area.out).titulo, JSON.parse(area.out).url], ['Área', `${alvo}/area.html`]);
});

test('fechar encerra o processo e apaga o estado', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--tela', 'desktop');
  const { pid } = JSON.parse(readFileSync(estadoDe(raiz), 'utf8'));
  // Act
  await qa(['fechar', '--raiz', raiz]);
  await espera(500);
  // Assert
  assert.deepEqual([vivo(pid), existsSync(estadoDe(raiz))], [false, false]);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `node --test tests/sessao.test.mjs`
Esperado: FALHA nos 5 primeiros testes novos (o `fechar` não imprime a pasta: `r.out` vazio); o último já passa.

- [x] **Step 3: implementar o `fechar` em `scripts/sessao.mjs`**

Acrescente `dirname` ao import de `node:path`, `rodarFluxo` ao de `./executor.mjs`, `arquivoDeSessao` ao de `./login.mjs` e `import { html } from './relatorio.mjs';`. Substitua a função `fechar`:

```js
async function fechar({ login, descartar }) {
  if (descartar) return {};
  if (login) {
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
  const resumo = { alvo, quando: new Date().toLocaleString('pt-BR'), resultados };
  writeFileSync(join(pasta, 'resultado.json'), mascarar(JSON.stringify(resumo, null, 2)));
  writeFileSync(join(pasta, 'relatorio.html'), mascarar(html(resumo)));
  return { pasta, ok: resultados.every((x) => x.ok) };
}
```

- [x] **Step 4: ligar em `scripts/qa.mjs`**

No `abrirSessao`, o descarte do alvo fora do ar passa a ser `await falar(raiz, '/fechar', { descartar: true });`. Acrescente a opção `login: { type: 'boolean', default: false }` ao `parseArgs` e troque a linha do comando `fechar`:

```js
  else if (comando === 'fechar') {
    const r = await falar(opcoes.raiz, '/fechar', { login: opcoes.login });
    console.log(r.sessao ?? r.pasta);
    process.exitCode = r.ok === false ? 1 : 0;
  }
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `node --test tests/sessao.test.mjs`
Esperado: PASSA (15 testes)

---

### Task 7: tirar o YAML — `rodar`, `validar`, login por bloco e testes antigos

**Arquivos:**
- Alterar: `scripts/qa.mjs`
- Alterar: `scripts/login.mjs`
- Alterar: `scripts/executor.mjs`
- Alterar: `scripts/deps.mjs`
- Criar: `tests/telas.test.mjs`
- Alterar: `tests/cli.test.mjs`
- Alterar: `tests/login.test.mjs`
- Apagar: `scripts/fluxos.mjs`, `tests/fluxos.test.mjs`, `tests/rodar.test.mjs`

**Depende de:** Task 6

**Contrato que esta task publica:** `qa.mjs telas --raiz <p> --alvo <url> --rotas /a,/b/{id} [--tempo 10]` usa a sessão salva do host, se houver; os comandos `validar` e `rodar` e a opção `--fluxo` deixam de existir.

- [x] **Step 1: criar `tests/telas.test.mjs` (os testes de `telas` saem do `rodar.test.mjs`; o de login passa a usar a sessão salva)**

```js
// tests/telas.test.mjs
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { qa, subir } from './servidor.mjs';

let app;
let alvo;
before(async () => { app = await subir(); alvo = app.alvo; });
after(() => app.fechar());
const projeto = () => mkdtempSync(join(tmpdir(), 'qa-telas-'));

test('telas lê cada rota, resolve o {id} pela lista e não grava nada no projeto', async () => {
  // Arrange
  const raiz = projeto();
  // Act
  const r = await qa(['telas', '--raiz', raiz, '--alvo', alvo, '--rotas', '/clientes/{id}, /,/sem-lista/{id},/nao-existe']);
  // Assert
  assert.equal(r.status, 0, r.err);
  const [detalhe, inicio, semLista, quebrada] = JSON.parse(r.out);
  assert.deepEqual(detalhe, { rota: '/clientes/{id}', url: `${alvo}/clientes/7`, abriu: true, status: 200,
    titulo: 'Cliente 7', botoes: ['Salvar', 'Excluir'], links: [], campos: ['Nome'] });
  assert.deepEqual([inicio.abriu, inicio.titulo, inicio.botoes, inicio.campos], [true, 'Clientes', ['Novo cliente', 'Salvar'], ['nome']]);
  assert.deepEqual(semLista, { rota: '/sem-lista/{id}', url: null, abriu: false, status: null, motivo: 'precisa de id' });
  assert.deepEqual([quebrada.abriu, quebrada.status, quebrada.motivo], [false, 404, 'respondeu 404']);
  assert.deepEqual(readdirSync(raiz), []);
});

test('telas entra na área restrita com a sessão salva do host', async () => {
  // Arrange
  const raiz = projeto();
  mkdirSync(join(raiz, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(join(raiz, `docs/e2e/.auth/${new URL(alvo).host}.json`), JSON.stringify({ origins: [], cookies: [
    { name: 'sessao', value: 'ok', domain: '127.0.0.1', path: '/', expires: -1, httpOnly: false, secure: false, sameSite: 'Lax' }] }));
  // Act
  const comSessao = await qa(['telas', '--raiz', raiz, '--alvo', alvo, '--rotas', '/area.html']);
  const semSessao = await qa(['telas', '--raiz', projeto(), '--alvo', alvo, '--rotas', '/area.html', '--tempo', '2']);
  // Assert
  assert.equal(comSessao.status, 0, comSessao.err);
  const [area] = JSON.parse(comSessao.out);
  assert.deepEqual([area.abriu, area.titulo, area.url], [true, 'Área', `${alvo}/area.html`]);
  assert.equal(JSON.parse(semSessao.out)[0].abriu, false);
});

test('telas sem --rotas ou com alvo sem http sai com 2', async () => {
  const semRotas = await qa(['telas', '--raiz', projeto(), '--alvo', alvo]);
  const semHttp = await qa(['telas', '--raiz', projeto(), '--alvo', '127.0.0.1:8080', '--rotas', '/']);
  assert.equal(semRotas.status, 2);
  assert.match(semRotas.err, /falta --rotas/);
  assert.equal(semHttp.status, 2);
});

test('telas marca a tela que redireciona e lê campo com aspas no id', async () => {
  // Act
  const r = await qa(['telas', '--raiz', projeto(), '--alvo', alvo, '--rotas', '/privada,/aspas']);
  // Assert
  assert.equal(r.status, 0, r.err);
  const [privada, aspas] = JSON.parse(r.out);
  assert.deepEqual([privada.abriu, privada.motivo], [false, 'redirecionou para /login.html']);
  assert.deepEqual([aspas.abriu, aspas.campos], [true, ['busca']]);
});
```

- [x] **Step 2: trocar os testes de `validar` em `tests/cli.test.mjs`**

Apague os três testes `validar …` e o parâmetro `fluxos` do auxiliar `projeto` (fica `const projeto = () => mkdtempSync(join(tmpdir(), 'qa-cli-'));`, sem `mkdirSync`/`writeFileSync` de YAML; mantenha os imports que o teste de `preparar` usa). Acrescente:

```js
test('os comandos do YAML não existem mais e a ajuda lista os novos', () => {
  for (const comando of ['validar', 'rodar']) {
    const r = qa(comando, '--raiz', projeto());
    assert.equal(r.status, 2);
    assert.match(r.stderr, /^ERRO: use: qa\.mjs preparar\|abrir\|passo\|fechar\|relatorio\|telas /);
  }
});

test('opção desconhecida sai com 2', () => {
  const r = qa('abrir', '--fluxo', 'x');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /^ERRO: .*--fluxo/);
});
```

- [x] **Step 3: rodar e confirmar que falha**

Rode: `node --test tests/telas.test.mjs tests/cli.test.mjs`
Esperado: FALHA em `os comandos do YAML não existem mais` (`validar` ainda responde) e em `opção desconhecida` (`--fluxo` ainda é aceita). Os testes de `telas` passam, menos `telas entra na área restrita com a sessão salva`, que falha porque o `telas` ainda não lê a sessão salva.

- [x] **Step 4: limpar `scripts/qa.mjs`**

Apague as funções `escolherEntrada`, `entrar` e `rodar`, os comandos `validar` e `rodar`, a opção `fluxo` do `parseArgs`, e os imports de `randomBytes`, `./fluxos.mjs`, `logarPorFormulario`, `rodarFluxo`, `telasDe`, `html` e `escolherLogin`. A primeira linha de comentário vira:

```js
// QA no browser (sw-browser-qa): preparar · abrir · passo · fechar · relatorio · telas. Saída 0 ok, 1 falhou, 2 algo a resolver.
```

Os imports dos módulos da skill ficam:

```js
import { CACHE, VERSOES, dep, erro, estadoDe, limpar } from './deps.mjs';
import { abrirBrowser } from './executor.mjs';
import { sessaoSalva } from './login.mjs';
import { montarPasso, problemaDeTela } from './passos.mjs';
import { lerTelas } from './telas.mjs';
import { dataUrl, paraHtml, paraMarkdown, paraSlides, validarResumo } from './resumo.mjs';
```

(em `abrirSessao`, `telaInvalida(tela)` volta a se chamar `problemaDeTela(tela)`.) A função `telas` vira:

```js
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
```

E a mensagem de uso:

```js
  else throw erro(2, 'use: qa.mjs preparar|abrir|passo|fechar|relatorio|telas --raiz <projeto> [--alvo <url>] [--rota <caminho>] '
    + '[--nome <texto>] [--tela desktop|mobile|ambas] [--tempo <s>] [--ver] [--login] '
    + '[--pasta <p> --formato md,html,pdf,slides --logo <img>] [--rotas /a,/b/{id}]');
```

- [x] **Step 5: limpar os outros arquivos**

- `scripts/login.mjs`: apague `escolherLogin`; a primeira linha vira `// A sessão salva por host e as variáveis de login (ambiente ou .env da raiz).`
- `scripts/executor.mjs`: apague `logarPorFormulario` e `telasDe`; os imports do topo ficam `import { join } from 'node:path';`, `import { dep, limpar } from './deps.mjs';` e `import { expandir } from './passos.mjs';`.
- `scripts/deps.mjs`: `export const VERSOES = { playwright: '1.65.2' };`
- `tests/login.test.mjs`: apague os cinco testes de `escolherLogin` e a constante `LOGIN`; o import fica `import { arquivoDeSessao, comandoCodegen, lerDotenv, sessaoSalva } from '../scripts/login.mjs';`
- Apague: `rm scripts/fluxos.mjs tests/fluxos.test.mjs tests/rodar.test.mjs`

- [x] **Step 6: rodar os testes da área e confirmar que passam**

Rode: `node --test tests/telas.test.mjs tests/cli.test.mjs tests/login.test.mjs tests/sessao.test.mjs tests/ver.test.mjs`
Esperado: PASSA. Depois: `grep -rn "yaml\|fluxos" scripts/` não devolve nada.

---

### Task 8: `SKILL.md` e referências

**Arquivos:**
- Alterar: `SKILL.md`
- Criar: `references/passos.md`
- Apagar: `references/fluxos.md`
- Alterar: `references/mapa.md`
- Teste: `tests/skill.test.mjs`

**Depende de:** Task 7

- [x] **Step 1: trocar os testes em `tests/skill.test.mjs`**

Troque o import de `node:fs` por `import { readFileSync, readdirSync } from 'node:fs';`. Substitua os testes `pergunta o alvo e se quer ver…`, `a referência traz todos os verbos…` e `o mapa: só atualiza a pedido…` pelos abaixo e acrescente os dois últimos (os demais testes do arquivo ficam):

```js
test('pergunta o alvo e se quer ver, só abre janela com o sim e deixa o codegen para o usuário', () => {
  for (const trecho of ['**Sempre pergunte o alvo**', '**Pergunte se é para ver no browser**', '**Sem o sim, nunca abra janela.**',
    '**a janela fica aberta no erro até o `QA fechar`**', '**quem roda é o usuário**']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('manda ler o código antes de abrir, executar um passo por vez e parar depois de duas correções', () => {
  for (const trecho of ['## 2. Ler o código', '**Não crie arquivo de fluxo**', 'QA abrir --raiz . --alvo', 'QA passo <verbo>',
    '**no máximo 2 correções por passo**', 'QA fechar', 'QA fechar --login', '{{env:E2E_SENHA}}', 'references/passos.md']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('a referência traz todos os verbos, os critérios do conferir e a resposta de cada passo', () => {
  const ref = plano('references/passos.md');
  for (const termo of ['abrir', 'clicar', 'preencher', 'selecionar', 'esperar', 'tecla', 'passar', 'rolar', 'conferir',
    'texto', 'seletor', 'url', 'ausente', 'botoes', 'campos', 'estouro', 'print']) assert.ok(ref.includes(`\`${termo}\``), termo);
});

test('o mapa: só atualiza a pedido, parte do docs/project e usa o comando telas', () => {
  for (const trecho of ['## Mapa do sistema', '**Só atualize quando o usuário pedir.**', 'docs/project/inventory.json',
    'QA telas --raiz', 'references/mapa.md']) assert.ok(SKILL.includes(trecho), trecho);
  const ref = plano('references/mapa.md');
  for (const trecho of ['| Tela | O que faz | Ações | Abriu |', 'precisa de id', 'git rev-parse --short HEAD']) {
    assert.ok(ref.includes(trecho), trecho);
  }
});

test('não cita fluxos.yml fora do aviso de arquivo ignorado', () => {
  assert.equal(SKILL.split('fluxos.yml').length - 1, 1);
  assert.ok(SKILL.includes('não é mais lido'));
  for (const pasta of ['references', 'scripts']) {
    for (const arquivo of readdirSync(join(RAIZ, pasta))) assert.ok(!plano(`${pasta}/${arquivo}`).includes('fluxos.yml'), arquivo);
  }
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `node --test tests/skill.test.mjs`
Esperado: FALHA nos 5 testes acima (o `SKILL.md` ainda descreve o YAML)

- [x] **Step 3: reescrever o `SKILL.md`**

No frontmatter, a `description` passa a ser:

```yaml
description: >-
  Testa o sistema web no browser, sem janela ou numa janela para o usuário assistir: lê no código a tela
  que o usuário pediu, executa o passo a passo (abrir, clicar, preencher, conferir) um passo por vez contra
  o ambiente que ele escolher, olhando a tela a cada passo, e devolve um relatório com o que passou, o que
  quebrou, print do passo que falhou, erros de console e chamadas de rede com erro, no desktop e no celular.
  Não cria arquivo de fluxo no projeto. Use SEMPRE que o usuário quiser ver se o sistema funciona de verdade
  no browser — "testa no browser", "abre o sistema e testa", "vê se o cadastro está funcionando", "testa o
  fluxo de pedido", "confere se a tela X abre", "testa o que eu mudei no browser", "testa com o Playwright",
  "roda o QA", "o login está funcionando?". NÃO use para escrever arquivos de teste e2e no projeto (.spec.ts,
  suíte do CI: sw-auto-test), gravar demo em vídeo (sw-screencast), mockup de tela que ainda não existe
  (sw-frontend-mockup-preview) nem revisar código (sw-code-review). Interação em português, via
  AskUserQuestion.
```

O corpo, do título até antes de `## 4. Ler o resultado`, passa a ser:

```markdown
# QA no browser

O usuário pede um teste ("testa o cadastro de cliente") e recebe o resultado: você lê o código daquela tela, executa
um passo por vez num browser que fica aberto e olha a tela a cada passo, para o passo seguinte usar o nome real do
botão e do campo. **Não crie arquivo de fluxo** nem nada no projeto além da pasta de relatório.

**Toda pergunta é via `AskUserQuestion`.** O script é `node <skill-dir>/scripts/qa.mjs`, chamado aqui de `QA`.

## 1. Preparar

Rode `QA preparar --raiz .` (uma vez por máquina e por projeto; repetir não faz mal). Ele instala o Playwright em
`~/.cache/sw-browser-qa/node`, nunca no projeto, e põe `docs/e2e/relatorios/` e `docs/e2e/.auth/` no `.gitignore`.
O browser é o Chrome da máquina. Projeto com `docs/e2e/fluxos.yml` de uma versão anterior: o arquivo não é mais lido;
avise uma vez que pode ser apagado.

## 2. Ler o código

Teste só o que foi pedido. Antes de abrir o browser, leia **só** a rota, a tela e o que ela chama: de lá saem o
endereço, os nomes dos campos e dos botões e o que aparece quando dá certo. Com `docs/e2e/mapa.md`, use-o para achar
a tela. Pedido de "testar o que mudou": leia o `git diff` e teste as telas tocadas.

Diga o roteiro no chat em 3 a 6 linhas e já comece. Pergunte antes só se o teste cria dado e o alvo não é local, ou
se há ação destrutiva (excluir, remover, cancelar, pagar).

## 3. Executar

1. **Sempre pergunte o alvo** antes de abrir, mesmo que só exista um: as opções são os endereços que você achar no
   projeto (`.env`, docker-compose) e o "Other" aceita outro.
2. **Pergunte se é para ver no browser**, na mesma chamada do alvo: **Sem janela** (rápido, padrão) / **Ver no
   browser** (abre o Chrome, só serve para quem está na frente desta máquina). Com **Ver no browser**, pergunte também
   a tela: **Desktop** / **Mobile** / **Ambas**. Com janela, os passos rodam devagar, o elemento ganha um contorno
   vermelho antes de cada ação e **a janela fica aberta no erro até o `QA fechar`**: avise isso antes.
3. `QA abrir --raiz . --alvo <url> --rota <caminho> --nome "<o que está sendo testado>"`, mais `--ver` e
   `--tela desktop|mobile|ambas` se escolhidos (padrão: ambas, sem janela). Ele abre a tela e imprime o que há nela.
4. Um `QA passo <verbo> <argumento>` por vez; verbos, seletores e a resposta estão em `references/passos.md`: **leia
   antes do primeiro passo.** Escolha o próximo passo pela resposta do anterior (`botoes`, `campos`, `url`), não de
   memória. Termine num `conferir` do resultado que importa para o negócio.
5. **Passo que falhou** (saída 1): leia a resposta e o código, corrija e mande de novo; **no máximo 2 correções por
   passo**. Não passou: pare, é achado. Saída 2 é algo a resolver antes (a mensagem diz o quê).
6. `QA fechar --raiz .` repete no celular os passos que deram certo, grava o relatório, imprime a pasta e sai com 0
   (tudo ok) ou 1 (algo falhou). **Sempre feche**, mesmo desistindo do teste: a sessão é um processo aberto.
7. **Login.** Havendo sessão salva em `docs/e2e/.auth/<host>.json`, o `abrir` já entra logado. Sem ela (a tela
   redireciona para o login): leia a tela de login no código, faça `QA abrir` nela, os passos de login com
   `{{env:E2E_USUARIO}}` e `{{env:E2E_SENHA}}` no lugar dos valores (o script lê do ambiente ou do `.env` da raiz;
   nunca escreva a senha no comando) e `QA fechar --login`, que grava a sessão sem gerar relatório. Sem as variáveis,
   o passo sai com 2 e mostra um comando `npx playwright@<versão> codegen …`. Esse comando abre janela: **quem roda é
   o usuário**, nunca você. Mostre e espere.
8. **Sem o sim, nunca abra janela.** Janela só com **Ver no browser** escolhido nesta rodada, e sempre pelo `--ver`:
   nada de Playwright MCP.
```

Em `## 4. Ler o resultado`, o item do `seletor` passa a ser:

```markdown
- **`seletor`** (não achou o elemento, mesmo depois das correções): olhe o print e a URL e diga se **a tela mudou**
  em relação ao código (o botão existe no código e não na tela: build ou ambiente desatualizado) ou se **é bug** (a
  tela não carregou, sumiu o que devia estar lá).
```

Em `## Mapa do sistema`: a primeira frase vira "`docs/e2e/mapa.md` diz quais telas o sistema tem e o que cada uma faz."; "ou ofereça antes de propor fluxos, se ele não existir" vira "ou ofereça quando o usuário não souber dizer qual tela testar"; no passo 2, "(logado, se o `fluxos.yml` tiver `login`)" vira "(logado, se houver sessão salva: ver Login)".

- [x] **Step 4: criar `references/passos.md` e apagar `references/fluxos.md`**

```markdown
# Os passos do `QA passo`

Um passo por chamada: `QA passo <verbo> <argumento> [--raiz .]`. A tela do desktop é 1920x1080 (com `--ver`, a
janela maximizada); a do mobile é o iPhone 15 (393 px).

## Verbos

| Verbo | Argumento | Exemplo | O que faz |
|---|---|---|---|
| `abrir` | caminho ou URL | `QA passo abrir /clientes` | navega; resposta ≥ 400 falha com `navegacao` |
| `clicar` | seletor | `QA passo clicar "text=Novo cliente"` | espera o elemento visível e clica |
| `preencher` | JSON `{ seletor: valor }` | `QA passo preencher '{"#nome":"Padaria {{rodada}}"}'` | limpa e preenche cada campo |
| `selecionar` | JSON `{ seletor: valor }` | `QA passo selecionar '{"#uf":"SP"}'` | escolhe a opção num `<select>` |
| `esperar` | seletor ou segundos | `QA passo esperar 2` | espera o elemento aparecer ou o número de segundos |
| `tecla` | nome da tecla | `QA passo tecla Enter` | `Enter`, `Tab`, `Escape`, `Control+A`… |
| `passar` | seletor | `QA passo passar "nav >> text=Relatórios"` | deixa o mouse em cima (menus de hover) |
| `rolar` | seletor ou pixels | `QA passo rolar 600` | rola até o elemento ou pelo número de pixels |
| `conferir` | JSON com um critério | `QA passo conferir '{"texto":"Cliente salvo"}'` | falha com `conferir` se o critério não for atendido |

Critérios do `conferir`: `texto` (o trecho aparece na página, sem diferenciar maiúscula), `seletor` (o elemento
aparece), `url` (a URL passa a conter o trecho), `ausente` (o elemento não está visível).

`{{rodada}}` vira um código aleatório por sessão, para o dado criado não colidir com o de outra rodada.
`{{env:NOME}}` vira o valor da variável (ambiente ou `.env` da raiz) e sai como `***` em toda resposta e relatório.

## Seletores

Prefira, nesta ordem: `text=Salvar` (o que o usuário lê e a resposta mostra em `botoes`), `role=button[name="Salvar"]`,
`#id` estável (do código), `[data-testid=salvar]`. Para uma região, encadeie com `>>`: `nav >> text=Relatórios`. Vale
o primeiro que casa.

## A resposta de cada passo

```json
{ "ok": true, "url": "http://localhost:8080/clientes/novo", "titulo": "Novo cliente",
  "botoes": ["Salvar", "Cancelar"], "links": ["/clientes"], "campos": ["Nome", "CPF"],
  "console": [], "rede": [], "estouro": null }
```

- `botoes` (até 20), `links` do mesmo site (até 30) e `campos` (até 20, pelo rótulo, `name` ou `id`): é daqui que sai
  o próximo passo. Lista cortada numa tela grande: use o seletor do código.
- `console` e `rede`: só os erros novos desde o passo anterior. São achados mesmo com `ok: true`.
- `estouro`: a página ficou mais larga que a tela neste passo (`largura` e `tela` em px); senão `null`.
- Na falha (`ok: false`, saída 1): `passo`, `motivo` (`seletor`, `conferir`, `navegacao`, `tempo`), `erro` e `print`
  (o caminho da imagem). A sessão continua aberta: corrija e mande o passo de novo.

## Um teste bom

Curto (até ~10 passos), um objetivo só, termina num `conferir` do resultado que importa para o negócio (não só "a
página abriu"). Ação destrutiva de verdade (excluir, pagar) só em ambiente de teste e com o sim do usuário.
```

Rode: `rm references/fluxos.md`

- [x] **Step 5: ajustar `references/mapa.md`**

No exemplo, tire a coluna `Fluxo` do cabeçalho, do separador e das três linhas (o cabeçalho fica `| Tela | O que faz | Ações | Abriu |`). Apague o item **Fluxo** da lista. No item **Abriu**, o fim vira:

```markdown
  login: faça o login pela sessão (seção Login do `SKILL.md`) e rode de novo, em vez de mapear a tela de login.
```

- [x] **Step 6: rodar e confirmar que passa**

Rode: `node --test tests/skill.test.mjs`
Esperado: PASSA

---

### Task 9: fechamento — suíte inteira, restrições e publicação

**Arquivos:**
- Alterar: `CHANGELOG.md` (do repositório)
- Alterar: `plugins/sw-browser-qa/` (pelo `make sync`, não à mão)

**Depende de:** Task 8

- [x] **Step 1: rodar a suíte inteira**

Rode (na pasta da skill): `node --test tests/*.test.mjs`
Esperado: PASSA, sem teste pulado.

- [x] **Step 2: conferir as restrições do spec**

Rode: `grep -rn "fluxos.yml" SKILL.md references/ scripts/ | wc -l` → `1` (o aviso do `SKILL.md`).
Rode: `ls ~/.cache/sw-browser-qa/sessoes/*.json 2>/dev/null | wc -l` → `0` (nenhuma sessão órfã depois da suíte).
Rode: `pgrep -f "scripts/sessao.mjs" | wc -l` → `0`.

- [ ] **Step 3: teste real com o dono**

O dono escolhe uma tela de um projeto dele e pede o teste em linguagem normal, numa sessão nova. Deu certo se: nenhum arquivo novo no projeto além de `docs/e2e/relatorios/`, e o teste chega ao `conferir` final sem chute de seletor. Repetir no OpenCode para fechar a suposição do processo destacado.

- [x] **Step 4: publicar no repositório (só com o sim do dono para commit e push)**

Rode, na raiz do repositório: `find ~/.claude/skills/sw-browser-qa -name __pycache__ -prune -exec rm -r {} +` e `make sync SKILL=sw-browser-qa BUMP=minor`.

Acrescente ao `CHANGELOG.md`, logo depois do primeiro `### Alterado`:

```markdown
- **sw-browser-qa 0.5.0** — deixa de guardar fluxos em `docs/e2e/fluxos.yml`: lê o código da tela pedida e executa um passo por vez numa sessão viva (`abrir`, `passo`, `fechar`), devolvendo botões, campos e erros a cada passo. Saem os comandos `validar` e `rodar`; o login passa a ser feito por passos, com a senha vinda de `{{env:…}}`.
```

Rode: `make check`
Esperado: sem apontamento.

## Ajustes durante a execução

- **2026-12-23** — Base da revisão final: a versão 0.4.0 publicada em `plugins/sw-browser-qa/skills/sw-browser-qa` (idêntica à local antes da execução; a skill vive fora do git).
- **2026-12-23** — task 5: o sinal de encerrar não matava a sessão antiga (o servidor HTTP a mantinha viva). `sessao.mjs` ganhou `process.on('SIGTERM', encerrar)` e o `abrir` passou a esperar a antiga morrer antes de subir a nova, para ela não apagar o estado da nova. O log da sessão é apagado junto com o estado.
- **2026-12-23** — task 5: o teste do codegen esperava "O usuário roda"; a mensagem é "o usuário roda". Corrigido no teste.
- **2026-12-23** — task 6: os testes novos e o `fechar` foram aplicados juntos, sem a rodada vermelha do step 2. A prova do vermelho foi feita no teste da senha: sem a máscara ele falha, com ela passa.
- **2026-12-23** — task 9: `node --test tests/` não roda nesta versão do Node (trata a pasta como módulo); o comando da suíte é `node --test tests/*.test.mjs`. 56 testes passam.
- **2026-12-23** — task 8: o "Não faz" do `SKILL.md` ganhou "guardar o passo a passo para repetir depois", e o texto de "Ler o resultado" trocou "fluxo" por "teste".
- **2026-12-23** — revisão final com contexto vazio (sw-code-review): 6 defeitos e 3 pontos menores, todos corrigidos com teste, a pedido do dono. (1) e (2) a máscara passou a valer só para variável com cara de senha, sobre os textos do objeto antes de virar JSON, e cobre a senha codificada em URL; (3) `fechar --login` com falha sai com 1 e não grava; (4) o `abrir` pede para a sessão antiga sair pela porta em vez de matar pelo PID; (5) token por sessão no arquivo de estado (modo 0600) e `{{env:…}}` só para `E2E_*`; (6) `conferir` que falhou só é corrigido por outro `conferir` que passa, e a resposta ganha `pendente`; alvo fora do ar e login não deixam pasta; `rolar` aceita negativo; pedido demorado não conta para o limite de 10 minutos. Suíte: 64 testes.
- **2026-12-24** — task 9: o dono mandou publicar antes do teste real (step 3 não feito). Continua não conferido: uso numa tela de projeto real e o processo destacado no OpenCode.
