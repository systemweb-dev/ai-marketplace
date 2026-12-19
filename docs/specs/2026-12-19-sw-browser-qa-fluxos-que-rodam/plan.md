# Plano de implementação — sw-browser-qa, fatia 1: fluxos que rodam

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a skill `sw-browser-qa` roda, headless, os fluxos de `docs/e2e/fluxos.yml` contra o alvo escolhido e
grava um relatório com prints, console, rede e estouro de largura.

**Arquitetura:** scripts Node em `~/.claude/skills/sw-browser-qa/scripts/`, cada um com um papel: `deps.mjs` (carrega
as dependências do cache), `fluxos.mjs` (lê e valida o YAML), `login.mjs` (escolhe o login), `executor.mjs` (roda um
fluxo no Playwright), `relatorio.mjs` (HTML) e `qa.mjs` (linha de comando). O SKILL.md ensina o agente a usar.

**Stack:** Node 24, `node:test`, `playwright@1.65.2` e `yaml@2.9.1` em `~/.cache/sw-browser-qa/node`, Chrome da
máquina (`channel: 'chrome'`).

Diretório: `BQ=~/.claude/skills/sw-browser-qa`. Testes: `cd $BQ && node --test`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nunca abre janela | Task 5, `test('o executor só lança headless')` |
| Página sem corte | Task 5, `test('a página tem a largura da tela nas duas telas')` |
| Relatório e sessão fora do git | Task 4, `test('preparar põe relatórios e sessão no .gitignore uma vez só')` |

Risco primeiro: a Task 1 é um spike que confirma o Playwright 1.65.2 no cache rodando com o Chrome desta máquina,
headless, nas duas telas. Se falhar, o resto não serve.

---

### Task 1: spike — Playwright do cache abre o Chrome headless nas duas telas

**Arquivos:**
- Criar: `~/.cache/sw-browser-qa/node/` (dependências; fora do projeto)
- Criar: `<scratchpad>/spike-qa.mjs` (descartável)

**Depende de:** nada

Deu certo se: o script imprime `desktop 1920 1920` e `mobile 393 393` e grava os dois prints. Se não: trocar
`channel: 'chrome'` pelo Chromium do cache do Playwright (`npx playwright@1.65.2 install chromium`, perguntando antes)
e registrar em "Ajustes durante a execução".

- [x] **Step 1: instalar as duas dependências no cache**

Rode: `npm install --silent --prefix ~/.cache/sw-browser-qa/node playwright@1.65.2 yaml@2.9.1`
Esperado: `~/.cache/sw-browser-qa/node/node_modules/playwright` e `.../yaml` existem.

- [x] **Step 2: escrever o spike**

`<scratchpad>/spike-qa.mjs`:

```js
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join } from 'node:path';
const { chromium, devices } = createRequire(join(homedir(), '.cache/sw-browser-qa/node/'))('playwright');
const html = 'data:text/html,<meta name="viewport" content="width=device-width,initial-scale=1"><h1>ok</h1>';
const browser = await chromium.launch({ channel: 'chrome', headless: true });
for (const [nome, opcoes] of [['desktop', { viewport: { width: 1920, height: 1080 } }], ['mobile', devices['iPhone 15']]]) {
  const ctx = await browser.newContext(opcoes);
  const page = await ctx.newPage();
  await page.goto(html);
  console.log(nome, page.viewportSize().width, await page.evaluate(() => document.documentElement.clientWidth));
  await page.screenshot({ path: join(process.argv[2], `spike-${nome}.png`) });
  await ctx.close();
}
await browser.close();
```

- [x] **Step 3: rodar e apurar**

Rode: `node <scratchpad>/spike-qa.mjs <scratchpad>`
Esperado: `desktop 1920 1920` e `mobile 393 393`; dois PNG no scratchpad. Registre em "Ajustes durante a execução".

---

### Task 2: `deps.mjs` e `fluxos.mjs` (ler e validar o YAML)

**Arquivos:**
- Criar: `BQ/scripts/deps.mjs`, `BQ/scripts/fluxos.mjs`
- Teste: `BQ/tests/fluxos.test.mjs`

**Depende de:** Task 1

**Contrato que esta task publica:** `deps.mjs`: `CACHE`, `VERSOES`, `dep(nome)`, `erro(codigo, msg)`.
`fluxos.mjs`: `validar(cfg) -> string[]`, `expandir(passo, rodada) -> passo`, `carregar(raiz) -> cfg` (com padrões
`tela: 'desktop'`, `tempo: 10`, `alvos: {}`; lança erro com `codigo: 2`).

- [x] **Step 1: escrever os testes que falham**

`BQ/tests/fluxos.test.mjs`:

```js
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validar, expandir } from '../scripts/fluxos.mjs';

const fluxo = (passos) => ({ fluxos: [{ nome: 'Cadastro', passos }] });

test('fluxo correto não tem problema', () => {
  // Act
  const problemas = validar({ tela: 'ambas', tempo: 5, fluxos: [{ nome: 'Cadastro', passos: [
    { abrir: '/' }, { clicar: 'text=Novo' }, { preencher: { '#nome': 'X' } }, { conferir: { texto: 'salvo' } }] }] });
  // Assert
  assert.deepEqual(problemas, []);
});

test('verbo desconhecido diz o fluxo, o passo e os verbos válidos', () => {
  const problemas = validar(fluxo([{ abrir: '/' }, { apertar: 'text=Salvar' }]));
  assert.equal(problemas.length, 1);
  assert.match(problemas[0], /^fluxo Cadastro, passo 2: verbo desconhecido "apertar"; use abrir, clicar/);
});

test('dois verbos no mesmo passo são recusados', () => {
  const problemas = validar(fluxo([{ abrir: '/', clicar: 'text=X' }]));
  assert.deepEqual(problemas, ['fluxo Cadastro, passo 1: use exatamente um verbo (veio abrir, clicar)']);
});

test('conferir sem critério conhecido é recusado', () => {
  const problemas = validar(fluxo([{ conferir: { cor: 'verde' } }]));
  assert.deepEqual(problemas, ['fluxo Cadastro, passo 1: conferir precisa de um de texto, seletor, url, ausente']);
});

test('fluxo sem passos, tela e tempo inválidos aparecem juntos', () => {
  const problemas = validar({ tela: 'tablet', tempo: 0, fluxos: [{ nome: 'Vazio', passos: [] }] });
  assert.deepEqual(problemas, ['tela: use desktop, mobile ou ambas (veio tablet)',
    'tempo: use um número de segundos maior que zero', 'fluxo Vazio: sem passos']);
});

test('expandir troca {{rodada}} em valores e chaves, sem mexer no original', () => {
  // Arrange
  const passo = { preencher: { '#nome': 'Padaria {{rodada}}', '#qtd': 3 } };
  // Act
  const novo = expandir(passo, 'a1b2c3');
  // Assert
  assert.deepEqual(novo, { preencher: { '#nome': 'Padaria a1b2c3', '#qtd': 3 } });
  assert.equal(passo.preencher['#nome'], 'Padaria {{rodada}}');
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $BQ && node --test tests/fluxos.test.mjs`
Esperado: FALHA com `Cannot find module '.../scripts/fluxos.mjs'`.

- [x] **Step 3: escrever o mínimo**

`BQ/scripts/deps.mjs`:

```js
// Dependências no cache da skill (nunca no projeto) e o erro com código de saída.
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join } from 'node:path';

export const CACHE = join(homedir(), '.cache/sw-browser-qa');
export const VERSOES = { playwright: '1.65.2', yaml: '2.9.1' };
export const erro = (codigo, msg) => Object.assign(new Error(msg), { codigo });

export function dep(nome) {
  try {
    return createRequire(join(CACHE, 'node') + '/')(nome);
  } catch {
    throw erro(2, `falta ${nome} em ${CACHE}/node: rode "qa.mjs preparar --raiz ."`);
  }
}
```

`BQ/scripts/fluxos.mjs`:

```js
// Lê docs/e2e/fluxos.yml e recusa o que o executor não sabe rodar.
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { dep, erro } from './deps.mjs';

export const VERBOS = ['abrir', 'clicar', 'preencher', 'selecionar', 'esperar', 'tecla', 'passar', 'rolar', 'conferir'];
const CRITERIOS = ['texto', 'seletor', 'url', 'ausente'];

function validarPasso(passo, onde) {
  const chaves = passo && typeof passo === 'object' ? Object.keys(passo) : [];
  if (chaves.length !== 1) return `${onde}: use exatamente um verbo (veio ${chaves.join(', ') || 'nada'})`;
  const [verbo] = chaves;
  if (!VERBOS.includes(verbo)) return `${onde}: verbo desconhecido "${verbo}"; use ${VERBOS.join(', ')}`;
  if (verbo !== 'conferir') return null;
  const criterio = passo.conferir && typeof passo.conferir === 'object' ? Object.keys(passo.conferir) : [];
  return criterio.length === 1 && CRITERIOS.includes(criterio[0]) ? null
    : `${onde}: conferir precisa de um de ${CRITERIOS.join(', ')}`;
}

export function validar(cfg) {
  if (!cfg || typeof cfg !== 'object') return ['o arquivo está vazio ou não é um mapa'];
  const problemas = [];
  if (cfg.tela !== undefined && !['desktop', 'mobile', 'ambas'].includes(cfg.tela)) {
    problemas.push(`tela: use desktop, mobile ou ambas (veio ${cfg.tela})`);
  }
  if (cfg.tempo !== undefined && !(typeof cfg.tempo === 'number' && cfg.tempo > 0)) {
    problemas.push('tempo: use um número de segundos maior que zero');
  }
  if (!Array.isArray(cfg.fluxos) || cfg.fluxos.length === 0) problemas.push('fluxos: precisa de pelo menos um fluxo');
  (cfg.fluxos || []).forEach((fluxo, i) => {
    const nome = fluxo?.nome || `#${i + 1}`;
    if (!fluxo?.nome) problemas.push(`fluxo #${i + 1}: falta nome`);
    if (!Array.isArray(fluxo?.passos) || fluxo.passos.length === 0) return problemas.push(`fluxo ${nome}: sem passos`);
    fluxo.passos.forEach((passo, j) => {
      const problema = validarPasso(passo, `fluxo ${nome}, passo ${j + 1}`);
      if (problema) problemas.push(problema);
    });
  });
  return problemas;
}

export function expandir(valor, rodada) {
  if (typeof valor === 'string') return valor.replaceAll('{{rodada}}', rodada);
  if (Array.isArray(valor)) return valor.map((v) => expandir(v, rodada));
  if (valor && typeof valor === 'object') {
    return Object.fromEntries(Object.entries(valor).map(([k, v]) => [expandir(k, rodada), expandir(v, rodada)]));
  }
  return valor;
}

export function carregar(raiz) {
  const arquivo = join(raiz, 'docs/e2e/fluxos.yml');
  if (!existsSync(arquivo)) throw erro(2, `não achei ${arquivo}: crie os fluxos primeiro`);
  const yaml = dep('yaml');
  let cfg;
  try {
    cfg = yaml.parse(readFileSync(arquivo, 'utf8'));
  } catch (e) {
    throw erro(2, `${arquivo}: YAML inválido: ${e.message.split('\n')[0]}`);
  }
  const problemas = validar(cfg);
  if (problemas.length) throw erro(2, `${arquivo}:\n- ${problemas.join('\n- ')}`);
  return { tela: 'desktop', tempo: 10, alvos: {}, ...cfg };
}
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $BQ && node --test tests/fluxos.test.mjs`
Esperado: 6 PASSAM.

---

### Task 3: `login.mjs` (sessão > ambiente > `.env` > pedir)

**Arquivos:**
- Criar: `BQ/scripts/login.mjs`
- Teste: `BQ/tests/login.test.mjs`

**Depende de:** nada

**Contrato que esta task publica:** `escolherLogin(login, alvo, raiz, ambiente = process.env)` →
`{ tipo: 'nenhum' }` · `{ tipo: 'sessao', arquivo }` · `{ tipo: 'formulario', usuario, senha, campos, pagina, destino }`
· `{ tipo: 'pedir', comando }`.

- [x] **Step 1: escrever os testes que falham**

`BQ/tests/login.test.mjs`:

```js
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { escolherLogin } from '../scripts/login.mjs';

const ALVO = 'http://localhost:8080';
const LOGIN = { env: { usuario: 'E2E_USUARIO', senha: 'E2E_SENHA',
  campos: { usuario: '#email', senha: '#senha', entrar: 'text=Entrar' } } };
const raiz = () => mkdtempSync(join(tmpdir(), 'qa-login-'));

test('sem bloco login não loga', () => {
  assert.deepEqual(escolherLogin(undefined, ALVO, raiz(), {}), { tipo: 'nenhum' });
});

test('sessão salva do host tem prioridade sobre o ambiente', () => {
  // Arrange
  const r = raiz();
  mkdirSync(join(r, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(join(r, 'docs/e2e/.auth/localhost:8080.json'), '{}');
  // Act
  const escolha = escolherLogin(LOGIN, ALVO, r, { E2E_USUARIO: 'a', E2E_SENHA: 'b' });
  // Assert
  assert.deepEqual(escolha, { tipo: 'sessao', arquivo: join(r, 'docs/e2e/.auth/localhost:8080.json') });
});

test('variáveis do processo viram login por formulário com a página padrão', () => {
  const r = raiz();
  const escolha = escolherLogin(LOGIN, ALVO, r, { E2E_USUARIO: 'qa@x.com', E2E_SENHA: 's3' });
  assert.deepEqual(escolha, { tipo: 'formulario', usuario: 'qa@x.com', senha: 's3', campos: LOGIN.env.campos,
    pagina: '/', destino: join(r, 'docs/e2e/.auth/localhost:8080.json') });
});

test('sem variável no processo, lê o .env da raiz (com aspas)', () => {
  // Arrange
  const r = raiz();
  writeFileSync(join(r, '.env'), '# teste\nE2E_USUARIO=qa@x.com\nE2E_SENHA="com espaço"\n');
  // Act
  const escolha = escolherLogin(LOGIN, ALVO, r, {});
  // Assert
  assert.equal(escolha.tipo, 'formulario');
  assert.equal(escolha.usuario, 'qa@x.com');
  assert.equal(escolha.senha, 'com espaço');
});

test('sem sessão nem usuário, pede o codegen para o dono rodar', () => {
  const escolha = escolherLogin(LOGIN, ALVO, raiz(), {});
  assert.deepEqual(escolha, { tipo: 'pedir',
    comando: 'npx playwright@1.65.2 codegen --save-storage=docs/e2e/.auth/localhost:8080.json http://localhost:8080' });
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $BQ && node --test tests/login.test.mjs`
Esperado: FALHA com `Cannot find module '.../scripts/login.mjs'`.

- [x] **Step 3: escrever o mínimo**

`BQ/scripts/login.mjs`:

```js
// Escolhe como entrar no sistema: sessão salva, usuário do ambiente/.env, ou pedir ao dono.
import { existsSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';

function lerDotenv(raiz) {
  const arquivo = join(raiz, '.env');
  if (!existsSync(arquivo)) return {};
  const vars = {};
  for (const linha of readFileSync(arquivo, 'utf8').split('\n')) {
    const m = linha.match(/^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$/);
    if (m) vars[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
  }
  return vars;
}

export function escolherLogin(login, alvo, raiz, ambiente = process.env) {
  if (!login) return { tipo: 'nenhum' };
  const destino = join(raiz, (login.sessao || 'docs/e2e/.auth/{host}.json').replace('{host}', new URL(alvo).host));
  if (existsSync(destino)) return { tipo: 'sessao', arquivo: destino };
  if (login.env) {
    const dotenv = lerDotenv(raiz);
    const usuario = ambiente[login.env.usuario] ?? dotenv[login.env.usuario];
    const senha = ambiente[login.env.senha] ?? dotenv[login.env.senha];
    if (usuario && senha) {
      return { tipo: 'formulario', usuario, senha, campos: login.env.campos, pagina: login.env.pagina || '/', destino };
    }
  }
  return { tipo: 'pedir', comando: `npx playwright@1.65.2 codegen --save-storage=${relative(raiz, destino)} ${alvo}` };
}
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $BQ && node --test tests/login.test.mjs`
Esperado: 5 PASSAM.

---

### Task 4: `qa.mjs` com `preparar` e `validar`

**Arquivos:**
- Criar: `BQ/scripts/qa.mjs`
- Teste: `BQ/tests/cli.test.mjs`

**Depende de:** Tasks 2 e 3

**Contrato que esta task publica:** `node qa.mjs preparar|validar --raiz <projeto>`; saída 0 ok, 2 a resolver.

- [x] **Step 1: escrever os testes que falham**

`BQ/tests/cli.test.mjs`:

```js
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const QA = join(dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'qa.mjs');
const qa = (...args) => spawnSync('node', [QA, ...args], { encoding: 'utf8' });

function projeto(fluxos) {
  const raiz = mkdtempSync(join(tmpdir(), 'qa-cli-'));
  if (fluxos !== undefined) {
    mkdirSync(join(raiz, 'docs/e2e'), { recursive: true });
    writeFileSync(join(raiz, 'docs/e2e/fluxos.yml'), fluxos);
  }
  return raiz;
}

test('preparar põe relatórios e sessão no .gitignore uma vez só', () => {
  // Arrange
  const raiz = projeto();
  writeFileSync(join(raiz, '.gitignore'), 'node_modules/');
  // Act
  const primeira = qa('preparar', '--raiz', raiz);
  const segunda = qa('preparar', '--raiz', raiz);
  // Assert
  assert.equal(primeira.status, 0, primeira.stderr);
  assert.equal(segunda.status, 0, segunda.stderr);
  assert.equal(readFileSync(join(raiz, '.gitignore'), 'utf8'), 'node_modules/\ndocs/e2e/relatorios/\ndocs/e2e/.auth/\n');
});

test('validar aceita fluxo correto', () => {
  const r = qa('validar', '--raiz', projeto('fluxos:\n  - nome: Home\n    passos:\n      - abrir: /\n'));
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.stdout.trim(), 'ok: 1 fluxo(s)');
});

test('validar recusa verbo desconhecido com código 2 e diz onde', () => {
  const r = qa('validar', '--raiz', projeto('fluxos:\n  - nome: Home\n    passos:\n      - apertar: x\n'));
  assert.equal(r.status, 2);
  assert.match(r.stderr, /fluxo Home, passo 1: verbo desconhecido "apertar"/);
});

test('validar recusa YAML quebrado e projeto sem fluxos', () => {
  const quebrado = qa('validar', '--raiz', projeto('fluxos: [\n'));
  const sem = qa('validar', '--raiz', projeto());
  assert.equal(quebrado.status, 2);
  assert.match(quebrado.stderr, /YAML inválido/);
  assert.equal(sem.status, 2);
  assert.match(sem.stderr, /não achei .*docs\/e2e\/fluxos\.yml/);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $BQ && node --test tests/cli.test.mjs`
Esperado: 4 FALHAS (`Cannot find module .../qa.mjs`, status 1).

- [x] **Step 3: escrever o mínimo**

`BQ/scripts/qa.mjs`:

```js
#!/usr/bin/env node
// QA no browser (sw-browser-qa): preparar · validar · rodar. Saída 0 ok, 1 fluxo falhou, 2 algo a resolver.
import { spawnSync } from 'node:child_process';
import { appendFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { CACHE, VERSOES, erro } from './deps.mjs';
import { carregar } from './fluxos.mjs';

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

const { positionals: [comando], values: opcoes } = parseArgs({ allowPositionals: true, options: {
  raiz: { type: 'string', default: '.' }, alvo: { type: 'string' }, fluxo: { type: 'string' } } });

try {
  if (comando === 'preparar') preparar(opcoes.raiz);
  else if (comando === 'validar') console.log(`ok: ${carregar(opcoes.raiz).fluxos.length} fluxo(s)`);
  else throw erro(2, 'use: qa.mjs preparar|validar|rodar --raiz <projeto> [--alvo <url>] [--fluxo <nome>]');
} catch (e) {
  console.error(`ERRO: ${e.message}`);
  process.exitCode = e.codigo ?? 1;
}
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $BQ && node --test`
Esperado: 15 PASSAM.

---

### Task 5: `executor.mjs`, `relatorio.mjs` e o `rodar`

**Arquivos:**
- Criar: `BQ/scripts/executor.mjs`, `BQ/scripts/relatorio.mjs`
- Alterar: `BQ/scripts/qa.mjs` (comando `rodar`)
- Criar: `BQ/tests/app/index.html`, `BQ/tests/app/erro.html`
- Teste: `BQ/tests/rodar.test.mjs`

**Depende de:** Task 4

**Contrato que esta task publica:** `node qa.mjs rodar --raiz <projeto> --alvo <url> [--fluxo <nome>]` imprime a pasta
`docs/e2e/relatorios/<AAAA-MM-DD-HHMMSS>/` com `resultado.json` `{ alvo, quando, resultados: [{ fluxo, tela, ok,
passo?, motivo?, erro?, url?, print?, fora_do_ar?, console, rede, estouros, client_width, viewport }] }`,
`relatorio.html` e os prints. `executor.mjs` publica `abrirBrowser()`, `telasDe(tela)`, `rodarFluxo(...)` e
`logarPorFormulario(...)`.

- [x] **Step 1: o app de exemplo**

`BQ/tests/app/index.html`:

```html
<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Clientes</title>
<body><h1>Clientes</h1>
<button id="novo">Novo cliente</button>
<form id="form" hidden><input id="nome"><button type="button" id="salvar">Salvar</button></form>
<p id="msg"></p>
<script>
  novo.onclick = () => { form.hidden = false; };
  salvar.onclick = () => { msg.textContent = nome.value ? 'Cliente salvo: ' + nome.value : 'Nome obrigatório'; };
</script></body></html>
```

`BQ/tests/app/erro.html`:

```html
<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Relatório</title>
<body style="margin:0"><div style="width:600px">tabela larga</div>
<script>console.error('falhou ao montar o gráfico'); fetch('/api/quebrada');</script></body></html>
```

- [x] **Step 2: escrever os testes que falham**

`BQ/tests/rodar.test.mjs`:

```js
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const AQUI = dirname(fileURLToPath(import.meta.url));
const QA = join(AQUI, '..', 'scripts', 'qa.mjs');
let servidor;
let alvo;

before(async () => {
  servidor = createServer((req, res) => {
    const caminho = new URL(req.url, 'http://x').pathname;
    if (caminho === '/api/quebrada') { res.writeHead(500); return res.end('erro'); }
    const arquivo = join(AQUI, 'app', caminho === '/' ? 'index.html' : caminho);
    if (!existsSync(arquivo)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    res.end(readFileSync(arquivo));
  });
  await new Promise((ok) => servidor.listen(0, '127.0.0.1', ok));
  alvo = `http://127.0.0.1:${servidor.address().port}`;
});
after(() => servidor.close());

// spawn assíncrono: o servidor de teste roda neste mesmo processo
function qa(args, env = {}) {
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

function projeto(yml) {
  const raiz = mkdtempSync(join(tmpdir(), 'qa-rodar-'));
  mkdirSync(join(raiz, 'docs/e2e'), { recursive: true });
  writeFileSync(join(raiz, 'docs/e2e/fluxos.yml'), yml);
  return raiz;
}

const FLUXOS = `tela: ambas
tempo: 1
fluxos:
  - nome: Cadastro
    passos:
      - abrir: /
      - clicar: "text=Novo cliente"
      - preencher: { "#nome": "Padaria {{rodada}}" }
      - clicar: "text=Salvar"
      - conferir: { texto: "Cliente salvo: Padaria" }
  - nome: Conferir errado
    passos:
      - abrir: /
      - conferir: { texto: "Pedido enviado" }
  - nome: Seletor sumiu
    passos:
      - abrir: /
      - clicar: "text=Excluir tudo"
  - nome: Página com erro
    passos:
      - abrir: /erro.html
      - esperar: 1
`;

const achar = (resultados, fluxo, tela) => resultados.find((r) => r.fluxo === fluxo && r.tela === tela);

test('rodar grava o resultado de cada fluxo nas duas telas', async () => {
  // Arrange
  const raiz = projeto(FLUXOS);
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo]);
  // Assert
  assert.equal(r.status, 1, r.err);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.equal(resultados.length, 8);
  assert.equal(achar(resultados, 'Cadastro', 'desktop').ok, true);
  assert.equal(achar(resultados, 'Cadastro', 'mobile').ok, true);
  const conferir = achar(resultados, 'Conferir errado', 'desktop');
  assert.deepEqual([conferir.ok, conferir.passo, conferir.motivo], [false, 2, 'conferir']);
  assert.ok(existsSync(join(r.out, conferir.print)));
  const seletor = achar(resultados, 'Seletor sumiu', 'mobile');
  assert.deepEqual([seletor.motivo, seletor.erro], ['seletor', 'não achei text=Excluir tudo']);
  assert.match(readFileSync(join(r.out, 'relatorio.html'), 'utf8'), /✗ Conferir errado/);
});

test('console, rede com erro e estouro de largura aparecem no resultado', async () => {
  const r = await qa(['rodar', '--raiz', projeto(FLUXOS), '--alvo', alvo, '--fluxo', 'Página com erro']);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  const [desktop, mobile] = [achar(resultados, 'Página com erro', 'desktop'), achar(resultados, 'Página com erro', 'mobile')];
  assert.equal(r.status, 0, r.err);
  assert.deepEqual(desktop.console, ['falhou ao montar o gráfico']);
  assert.deepEqual(desktop.rede, [`500 GET ${alvo}/api/quebrada`]);
  assert.deepEqual(desktop.estouros, []);
  assert.deepEqual(mobile.estouros.map((e) => [e.largura >= 600, e.tela]), [[true, 393]]);
});

test('a página tem a largura da tela nas duas telas', async () => {
  const r = await qa(['rodar', '--raiz', projeto(FLUXOS), '--alvo', alvo, '--fluxo', 'Cadastro']);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.deepEqual(resultados.map((x) => [x.tela, x.viewport, x.client_width]), [['desktop', 1920, 1920], ['mobile', 393, 393]]);
});

test('alvo fora do ar para tudo no primeiro fluxo', async () => {
  const r = await qa(['rodar', '--raiz', projeto(FLUXOS), '--alvo', 'http://127.0.0.1:1']);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.equal(r.status, 1);
  assert.equal(resultados.length, 1);
  assert.deepEqual([resultados[0].motivo, resultados[0].fora_do_ar], ['navegacao', true]);
});

test('o executor só lança headless', () => {
  const codigo = readFileSync(join(AQUI, '..', 'scripts', 'executor.mjs'), 'utf8');
  assert.match(codigo, /headless: true/);
  assert.doesNotMatch(codigo, /headless:\s*false/);
});
```

- [x] **Step 3: rodar e confirmar que falha**

Rode: `cd $BQ && node --test tests/rodar.test.mjs`
Esperado: 5 FALHAS (`rodar` cai no "use: qa.mjs …" com código 2; `executor.mjs` não existe).

- [x] **Step 4: escrever o executor**

`BQ/scripts/executor.mjs`:

```js
// Executor headless: roda um fluxo numa tela e devolve o que aconteceu.
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { dep, erro } from './deps.mjs';
import { expandir } from './fluxos.mjs';

const TELAS = {
  desktop: () => ({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 }),
  mobile: () => dep('playwright').devices['iPhone 15'],
};

export const telasDe = (tela) => (tela === 'ambas' ? ['desktop', 'mobile'] : [tela]);
export const abrirBrowser = () => dep('playwright').chromium.launch({ channel: 'chrome', headless: true });

const falha = (motivo, msg, extra = {}) => Object.assign(new Error(msg), { motivo, ...extra });

async function achar(page, seletor) {
  const el = page.locator(seletor).first();
  try {
    await el.waitFor({ state: 'visible' });
  } catch {
    throw falha('seletor', `não achei ${seletor}`);
  }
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

async function executar(page, passo, alvo) {
  const [verbo, arg] = Object.entries(passo)[0];
  if (verbo === 'abrir') {
    let resposta;
    try {
      resposta = await page.goto(new URL(arg, alvo).href);
    } catch (e) {
      throw falha('navegacao', `não abriu ${arg}: ${e.message.split('\n')[0]}`, { foraDoAr: true });
    }
    if (resposta && resposta.status() >= 400) throw falha('navegacao', `${arg} respondeu ${resposta.status()}`);
  } else if (verbo === 'clicar') await (await achar(page, arg)).click();
  else if (verbo === 'passar') await (await achar(page, arg)).hover();
  else if (verbo === 'preencher') for (const [s, v] of Object.entries(arg)) await (await achar(page, s)).fill(String(v));
  else if (verbo === 'selecionar') for (const [s, v] of Object.entries(arg)) await (await achar(page, s)).selectOption(String(v));
  else if (verbo === 'esperar') await (typeof arg === 'number' ? page.waitForTimeout(arg * 1000) : achar(page, arg));
  else if (verbo === 'rolar') await (typeof arg === 'number' ? page.mouse.wheel(0, arg) : (await achar(page, arg)).scrollIntoViewIfNeeded());
  else if (verbo === 'tecla') await page.keyboard.press(arg);
  else await conferir(page, Object.entries(arg)[0]);
}

const largura = (page) => page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth])
  .catch(() => [0, 0]);

export async function rodarFluxo(browser, fluxo, { alvo, tela, sessao, pasta, rodada, tempo }) {
  const ctx = await browser.newContext({ ...TELAS[tela](), ...(sessao ? { storageState: sessao } : {}) });
  const page = await ctx.newPage();
  page.setDefaultTimeout(tempo);
  const r = { fluxo: fluxo.nome, tela, ok: true, console: [], rede: [], estouros: [] };
  page.on('console', (m) => { if (m.type() === 'error') r.console.push(m.text()); });
  page.on('pageerror', (e) => r.console.push(e.message));
  page.on('response', (resp) => {
    if (resp.status() >= 400) r.rede.push(`${resp.status()} ${resp.request().method()} ${resp.url()}`);
  });
  let atual = 0;
  try {
    for (const passo of fluxo.passos) {
      atual += 1;
      await executar(page, expandir(passo, rodada), alvo);
      const [rolagem, visivel] = await largura(page);
      if (rolagem > visivel && !r.estouros.some((e) => e.url === page.url())) {
        r.estouros.push({ passo: atual, url: page.url(), largura: rolagem, tela: visivel });
      }
    }
  } catch (e) {
    const print = `${fluxo.nome.normalize('NFD').replace(/[^A-Za-z0-9]+/g, '-').toLowerCase()}-${tela}-passo${atual}.png`;
    Object.assign(r, { ok: false, passo: atual, motivo: e.motivo || 'tempo', erro: e.message.split('\n')[0],
      url: page.url(), print, fora_do_ar: Boolean(e.foraDoAr) });
    await page.screenshot({ path: join(pasta, print) }).catch(() => { r.print = null; });
  }
  r.viewport = page.viewportSize().width;
  r.client_width = (await largura(page))[1];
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
  } finally {
    await ctx.close();
  }
}
```

- [x] **Step 5: escrever o relatório**

`BQ/scripts/relatorio.mjs`:

```js
// relatorio.html: o mesmo conteúdo do resultado.json, legível e com os prints.
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const lista = (titulo, itens) => (itens.length
  ? `<h3>${titulo}</h3><ul>${itens.map((i) => `<li>${esc(i)}</li>`).join('')}</ul>` : '');

function secao(r) {
  const falha = r.ok ? '' : `<p><b>Passo ${r.passo}</b> · ${esc(r.motivo)}: ${esc(r.erro)}<br><code>${esc(r.url)}</code></p>`
    + (r.print ? `<img src="${esc(r.print)}" alt="print do passo ${r.passo}">` : '');
  const estouros = r.estouros.map((e) => `passo ${e.passo}: ${e.largura}px numa tela de ${e.tela}px · ${e.url}`);
  return `<section class="${r.ok ? 'ok' : 'falhou'}"><h2>${r.ok ? '✓' : '✗'} ${esc(r.fluxo)} <small>${esc(r.tela)}</small></h2>`
    + `${falha}${lista('Console', r.console)}${lista('Rede', r.rede)}${lista('Largura', estouros)}</section>`;
}

export function html({ alvo, quando, resultados }) {
  const ok = resultados.filter((r) => r.ok).length;
  return `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QA no browser · ${esc(quando)}</title>
<style>body{font:15px/1.5 system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem}
section{border:1px solid #ddd;border-radius:8px;padding:1rem;margin:1rem 0}.falhou{border-color:#c0392b}
img{max-width:100%;border:1px solid #eee}code{word-break:break-all}</style>
<h1>QA no browser · ${esc(alvo)}</h1><p>${esc(quando)} · ${ok} de ${resultados.length} ok</p>
${resultados.map(secao).join('\n')}</html>`;
}
```

- [x] **Step 6: o comando `rodar` no `qa.mjs`**

Em `BQ/scripts/qa.mjs`, troque os imports por:

```js
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { CACHE, VERSOES, erro } from './deps.mjs';
import { abrirBrowser, logarPorFormulario, rodarFluxo, telasDe } from './executor.mjs';
import { carregar } from './fluxos.mjs';
import { escolherLogin } from './login.mjs';
import { html } from './relatorio.mjs';
```

Antes de `const { positionals`, acrescente:

```js
function carimbo() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

async function rodar(raiz, alvo, soFluxo) {
  if (!alvo) throw erro(2, 'falta --alvo <url>: pergunte ao usuário qual ambiente');
  const cfg = carregar(raiz);
  const fluxos = soFluxo ? cfg.fluxos.filter((f) => f.nome === soFluxo) : cfg.fluxos;
  if (!fluxos.length) throw erro(2, `fluxo "${soFluxo}" não existe; existem: ${cfg.fluxos.map((f) => f.nome).join(', ')}`);
  const login = escolherLogin(cfg.login, alvo, raiz);
  if (login.tipo === 'pedir') {
    throw erro(2, `sem sessão salva nem usuário no ambiente. O usuário roda (abre uma janela):\n  ${login.comando}`);
  }
  const pasta = join(raiz, 'docs/e2e/relatorios', carimbo());
  mkdirSync(pasta, { recursive: true });
  const tempo = cfg.tempo * 1000;
  const resultados = [];
  const browser = await abrirBrowser();
  try {
    if (login.tipo === 'formulario') await logarPorFormulario(browser, alvo, login, tempo);
    const sessao = login.arquivo || login.destino || null;
    const rodada = randomBytes(3).toString('hex');
    todos: for (const fluxo of fluxos) {
      for (const tela of telasDe(cfg.tela)) {
        const r = await rodarFluxo(browser, fluxo, { alvo, tela, sessao, pasta, rodada, tempo });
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
```

E no `try` do fim, antes do `else throw`:

```js
  else if (comando === 'rodar') process.exitCode = await rodar(opcoes.raiz, opcoes.alvo, opcoes.fluxo);
```

- [x] **Step 7: rodar e confirmar que passa**

Rode: `cd $BQ && node --test`
Esperado: 20 PASSAM.

---

### Task 6: login por formulário de ponta a ponta

**Arquivos:**
- Criar: `BQ/tests/app/login.html`, `BQ/tests/app/area.html`
- Teste: `BQ/tests/rodar.test.mjs` (acrescentar)

**Depende de:** Task 5

- [x] **Step 1: as páginas de login do app de exemplo**

`BQ/tests/app/login.html`:

```html
<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Entrar</title>
<body><form id="f"><input id="email"><input id="senha" type="password"><button>Entrar</button></form>
<script>
  f.onsubmit = (e) => {
    e.preventDefault();
    if (email.value === 'qa@exemplo.com' && senha.value === 'segredo') {
      document.cookie = 'sessao=ok; path=/';
      location = '/area.html';
    }
  };
</script></body></html>
```

`BQ/tests/app/area.html`:

```html
<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Área</title>
<script>if (!document.cookie.includes('sessao=ok')) location = '/login.html';</script>
<body><h1>Área restrita</h1></body></html>
```

- [x] **Step 2: escrever os testes**

Acrescentar a `BQ/tests/rodar.test.mjs`:

```js
const COM_LOGIN = `tempo: 2
login:
  env: { usuario: E2E_USUARIO, senha: E2E_SENHA, pagina: /login.html,
         campos: { usuario: "#email", senha: "#senha", entrar: "text=Entrar" } }
fluxos:
  - nome: Área
    passos:
      - abrir: /area.html
      - conferir: { texto: "Área restrita" }
`;

test('login pelo formulário entra e grava a sessão para a próxima vez', async () => {
  // Arrange
  const raiz = projeto(COM_LOGIN);
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo], { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'segredo' });
  // Assert
  assert.equal(r.status, 0, r.err);
  assert.ok(existsSync(join(raiz, `docs/e2e/.auth/${new URL(alvo).host}.json`)));
});

test('senha errada sai com 2 sem rodar fluxo', async () => {
  const r = await qa(['rodar', '--raiz', projeto(COM_LOGIN), '--alvo', alvo], { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'x' });
  assert.equal(r.status, 2);
  assert.match(r.err, /login falhou: continua na tela de login/);
});

test('sem sessão nem usuário, sai com 2 e mostra o codegen', async () => {
  const r = await qa(['rodar', '--raiz', projeto(COM_LOGIN), '--alvo', alvo]);
  assert.equal(r.status, 2);
  assert.match(r.err, /O usuário roda \(abre uma janela\):\n {2}npx playwright@1\.65\.2 codegen --save-storage=docs\/e2e\/\.auth\//);
});
```

- [x] **Step 3: rodar e confirmar que passa**

Rode: `cd $BQ && node --test`
Esperado: 23 PASSAM. (O código já existe desde a Task 5; se algum falhar, é bug dela: corrija lá.)

---

### Task 7: SKILL.md e `references/fluxos.md`

**Arquivos:**
- Criar: `BQ/SKILL.md`, `BQ/references/fluxos.md`
- Teste: `BQ/tests/skill.test.mjs`

**Depende de:** Task 6

- [x] **Step 1: escrever o teste que falha**

`BQ/tests/skill.test.mjs`:

```js
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..');
const plano = (arquivo) => readFileSync(join(RAIZ, arquivo), 'utf8').split(/\s+/).join(' ');
const SKILL = plano('SKILL.md');

test('pergunta o alvo, nunca abre janela e deixa o codegen para o usuário', () => {
  for (const trecho of ['**Sempre pergunte o alvo**', '**Nunca abra janela.**', '**quem roda é o usuário**']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('diz como ler cada motivo de falha', () => {
  for (const trecho of ['**`seletor`**', '**a tela mudou**', '**é bug**', '**`conferir`**', '**`navegacao`**', '**`tempo`**']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('a descrição manda escrever suíte para a sw-auto-test', () => {
  assert.ok(SKILL.includes('(.spec.ts, suíte do CI: sw-auto-test)'));
});

test('a referência traz todos os verbos e os critérios do conferir', () => {
  const ref = plano('references/fluxos.md');
  for (const verbo of ['abrir', 'clicar', 'preencher', 'selecionar', 'esperar', 'tecla', 'passar', 'rolar', 'conferir',
    'texto', 'seletor', 'url', 'ausente']) assert.ok(ref.includes(`\`${verbo}\``), verbo);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $BQ && node --test tests/skill.test.mjs`
Esperado: FALHA com `ENOENT: no such file or directory, open '.../SKILL.md'`.

- [x] **Step 3: escrever o SKILL.md**

`BQ/SKILL.md`:

```markdown
---
name: sw-browser-qa
description: >-
  Testa o sistema web no browser, headless e sem abrir janela: roda os fluxos guardados em
  docs/e2e/fluxos.yml (abrir, clicar, preencher, conferir) contra o ambiente que o usuário escolher e
  devolve um relatório com o que passou, o que quebrou, print do passo que falhou, erros de console e
  chamadas de rede com erro, no desktop e no celular. Sem fluxos ainda, propõe os primeiros lendo as
  telas do projeto. Use SEMPRE que o usuário quiser ver se o sistema funciona de verdade no browser —
  "testa no browser", "abre o sistema e testa", "vê se o cadastro está funcionando", "roda os testes
  e2e", "testa o fluxo de pedido", "confere se a tela X abre", "testa com o Playwright", "roda o QA",
  "o login está funcionando?". NÃO use para escrever arquivos de teste e2e no projeto (.spec.ts, suíte
  do CI: sw-auto-test), gravar demo em vídeo (sw-screencast), mockup de tela que ainda não existe
  (sw-frontend-mockup-preview) nem revisar código (sw-code-review). Interação em português, via
  AskUserQuestion.
---

# QA no browser

Testar "abrindo o Playwright" do zero toda vez gasta tempo e não deixa nada para a próxima. Esta skill guarda os
fluxos num arquivo do projeto e roda todos do mesmo jeito: headless, sem abrir janela, na largura certa da tela, com
um relatório que diz o que quebrou e onde.

**Toda pergunta é via `AskUserQuestion`.** O script é `node <skill-dir>/scripts/qa.mjs`, chamado aqui de `QA`.

## 1. Preparar

Rode `QA preparar --raiz .` (uma vez por máquina e por projeto; repetir não faz mal). Ele instala o Playwright e o
leitor de YAML em `~/.cache/sw-browser-qa/node`, nunca no projeto, e põe `docs/e2e/relatorios/` e `docs/e2e/.auth/`
no `.gitignore`. O browser é o Chrome da máquina.

## 2. Os fluxos

Ficam em `docs/e2e/fluxos.yml`; formato, verbos e seletores em `references/fluxos.md`: **leia antes de escrever ou
mudar um fluxo.** Sem o arquivo, leia as rotas e telas do projeto (rotas do backend, páginas do front, menu),
proponha de 3 a 6 fluxos dos caminhos principais (login, cadastro principal, a transação do negócio) e grave só com o
sim do usuário. Pedido de testar algo sem fluxo: escreva o fluxo novo, mostre e grave com o sim. Depois de gravar ou
mudar, rode `QA validar --raiz .`.

## 3. Rodar

1. **Sempre pergunte o alvo** antes de rodar, mesmo que só exista um: as opções são os `alvos` do YAML e o "Other"
   aceita outro endereço. Os fluxos podem criar dados: diga isso quando o alvo não for local.
2. Rode `QA rodar --raiz . --alvo <url>` (ou `--fluxo "<nome>"` para um só). Ele imprime a pasta do relatório e sai
   com 0 (tudo ok), 1 (algum fluxo falhou) ou 2 (YAML, dependência ou login a resolver: a mensagem diz o quê).
3. **Login.** O script escolhe sozinho: a sessão salva em `docs/e2e/.auth/<host>.json`; senão, usuário e senha das
   variáveis do bloco `login.env` (no ambiente ou no `.env` da raiz), e grava a sessão; senão sai com 2 e mostra um
   comando `npx playwright@1.65.2 codegen …`. Esse comando abre janela: **quem roda é o usuário**, nunca você.
   Mostre e espere.
4. **Nunca abra janela.** Nada de Playwright MCP nem browser com janela "para ver melhor": o executor é headless e a
   página tem a largura da tela (1920 px no desktop, 393 px no iPhone 15).

## 4. Ler o resultado

Leia o `resultado.json` da pasta impressa. Por fluxo e tela: `ok`; na falha, `passo`, `motivo`, `erro`, `url` e
`print`; sempre `console`, `rede` e `estouros`. Mostre no chat uma tabela curta (fluxo · desktop · celular) e mande os
prints das falhas. Depois, por motivo:

- **`seletor`** (não achou o elemento): olhe o print e a URL e diga se **a tela mudou** (o botão mudou de nome ou de
  lugar: proponha o ajuste no YAML) ou se **é bug** (a tela não carregou, sumiu o que devia estar lá). Na dúvida,
  rode de novo só aquele fluxo com `--fluxo`.
- **`conferir`**: a tela abriu, mas o esperado não apareceu. Quase sempre é bug: diga o que apareceu no lugar.
- **`navegacao`**: a página não abriu ou respondeu erro. Com o alvo fora do ar, nada mais roda: diga e pare.
- **`tempo`**: algo demorou mais que `tempo` segundos. Sugira aumentar só se a tela é lenta de verdade.

Mesmo com o fluxo ok, erro de `console`, `rede` com 4xx/5xx e `estouros` (página mais larga que a tela) são
achados: liste. O `relatorio.html` da mesma pasta é a versão legível; relatório e sessão nunca vão para o git.

## Não faz

Escrever `.spec.ts` ou suíte de CI (sw-auto-test); gravar vídeo (sw-screencast); teste de carga.
```

- [x] **Step 4: escrever a referência**

`BQ/references/fluxos.md`:

````markdown
# `docs/e2e/fluxos.yml`

```yaml
alvos: { local: http://localhost:8080, homologacao: https://homolog.exemplo.com }
tela: ambas          # desktop (1920x1080, padrão) | mobile (iPhone 15, 393 px) | ambas
tempo: 10            # segundos de espera por elemento (padrão 10)
login:               # opcional
  sessao: docs/e2e/.auth/{host}.json                   # padrão; se o arquivo existe, usa
  env:
    usuario: E2E_USUARIO                               # nomes das variáveis, nunca o valor
    senha: E2E_SENHA
    pagina: /login                                     # padrão /
    campos: { usuario: "#email", senha: "#senha", entrar: "text=Entrar" }
fluxos:
  - nome: Cadastro de cliente
    telas: ["/clientes"]                               # opcional; usado para "o que mudou"
    passos:
      - abrir: /clientes
      - clicar: "text=Novo cliente"
      - preencher: { "#nome": "Padaria {{rodada}}" }
      - clicar: "text=Salvar"
      - conferir: { texto: "Cliente salvo" }
```

Senha nunca entra no YAML: só o **nome** da variável. `{{rodada}}` vira um código aleatório por execução, para o dado
criado não colidir com o da rodada anterior.

## Verbos (um por passo)

| Verbo | Argumento | O que faz |
|---|---|---|
| `abrir` | caminho ou URL | navega; caminho é resolvido contra o alvo; resposta ≥ 400 falha com `navegacao` |
| `clicar` | seletor | espera o elemento visível e clica |
| `preencher` | `{ seletor: valor }` | limpa e preenche cada campo |
| `selecionar` | `{ seletor: valor }` | escolhe a opção num `<select>` |
| `esperar` | seletor ou segundos | espera o elemento aparecer ou o número de segundos |
| `tecla` | nome da tecla | `Enter`, `Tab`, `Escape`, `Control+A`… |
| `passar` | seletor | deixa o mouse em cima (menus de hover) |
| `rolar` | seletor ou pixels | rola até o elemento ou pelo número de pixels |
| `conferir` | um critério | falha com `conferir` se o critério não for atendido |

Critérios do `conferir`:

| Critério | Exemplo | Passa quando |
|---|---|---|
| `texto` | `{ texto: "Cliente salvo" }` | o texto aparece na página (trecho, sem diferenciar maiúscula) |
| `seletor` | `{ seletor: ".toast-sucesso" }` | o elemento aparece |
| `url` | `{ url: "/clientes/" }` | a URL passa a conter o trecho |
| `ausente` | `{ ausente: ".erro" }` | o elemento não está visível |

## Seletores

Prefira, nesta ordem: `text=Salvar` (o que o usuário lê), `role=button[name="Salvar"]`, `#id` estável,
`[data-testid=salvar]`. Para uma região, encadeie com `>>`: `nav >> text=Relatórios`. Vale o primeiro que casa.

## Um fluxo bom

Curto (até ~10 passos), um objetivo só, termina num `conferir` do resultado que importa para o negócio (não só "a
página abriu"). Não use ação destrutiva de verdade (excluir, pagar) fora de ambiente de teste.
````

- [x] **Step 5: rodar e confirmar que passa**

Rode: `cd $BQ && node --test`
Esperado: 27 PASSAM.

---

### Task 8: fronteira com a sw-auto-test, disparo e publicação

**Arquivos:**
- Alterar: `~/.claude/skills/sw-auto-test/SKILL.md:16-18` (fim da description)
- Alterar: `CHANGELOG.md`, `plugins/sw-browser-qa/**`, `plugins/sw-auto-test/**` via `make sync`

**Depende de:** Task 7

- [x] **Step 1: fronteira na descrição da sw-auto-test**

Troque em `~/.claude/skills/sw-auto-test/SKILL.md`:

```text
  (sw-skill-test), julgar o código de produção (sw-code-review) nem caçar código não usado
  (sw-dead-code-scan): aqui o alvo é sempre o TESTE.
```

por:

```text
  (sw-skill-test), julgar o código de produção (sw-code-review), caçar código não usado
  (sw-dead-code-scan) nem rodar o sistema no browser agora para ver se funciona (sw-browser-qa): aqui
  o alvo é sempre o arquivo de TESTE.
```

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_skill_md.py`
Esperado: PASSAM.

- [x] **Step 2: disparo com dois juízes**

Grave as duas descrições (sw-browser-qa e sw-auto-test) em `<scratchpad>/disparo-qa/descricoes.md` e despache 2
subagentes (`Agent`, `general-purpose`) na mesma mensagem com este prompt:

```text
Você é o roteador de skills do Claude Code. Para cada mensagem, responda qual skill você consultaria:
sw-browser-qa, sw-auto-test ou nenhuma. Leia só <scratchpad>/disparo-qa/descricoes.md.
Responda só uma tabela: nº | skill.
1. testa no browser se o cadastro de cliente está funcionando
2. abre o sistema e vê se o login funciona
3. roda os testes e2e do fluxo de pedido no localhost
4. confere com o Playwright se a tela de relatórios abre no celular
5. testa o sistema em homologação pra mim
6. o checkout quebrou? testa aí
7. escreve os testes e2e do login com Playwright no projeto
8. cria a suíte e2e pro CI
9. meus testes e2e estão bons?
10. gera teste unitário do service de cobrança
11. cobre o módulo de pedidos com testes de integração
12. esse teste e2e falha às vezes, por quê?
```

Gabarito: 1–6 → `sw-browser-qa`; 7–12 → `sw-auto-test`. Esperado: ≥ 11/12 em cada juiz; registre em "Ajustes".

- [x] **Step 3: suíte completa das duas skills**

Rode: `cd ~/.claude/skills/sw-browser-qa && node --test && cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests`
Esperado: tudo PASSA.

- [x] **Step 4: publicar (depois do code review e com o sim do dono)**

```bash
cd /var/www/ai-marketplace
make sync SKILL=sw-browser-qa CATEGORY=development
make sync SKILL=sw-auto-test BUMP=patch
```

Linhas no CHANGELOG, logo depois de `### Alterado`:

```markdown
- **sw-browser-qa 0.1.0** (nova) — testa o sistema no browser, headless: roda os fluxos de `docs/e2e/fluxos.yml` contra o ambiente escolhido e devolve relatório com prints, console, rede e estouro de largura, no desktop e no celular.
- **sw-auto-test** — fronteira com a sw-browser-qa: rodar o sistema no browser agora vai para ela; aqui fica escrever arquivo de teste.
```

Depois: grep de vazamento, `make check`, commit `feat(sw-browser-qa): fluxos que rodam no browser (v0.1.0)` e push.

## Ajustes durante a execução
- **2026-12-19** — Base da revisão final: cópia da sw-auto-test em <scratchpad>/at-base (skill fora do git); a sw-browser-qa é nova.
- **2026-12-19** — spike (Task 1): playwright 1.65.2 + yaml 2.9.1 em ~/.cache/sw-browser-qa/node (21 MB); Chrome headless deu desktop 1920/1920 e mobile 393/393.
- **2026-12-19** — o comando de teste é `node --test` (sem `tests/`): no Node 24 o diretório como argumento é lido como módulo.
- **2026-12-19** — Task 5: o Chrome repete no console cada recurso que falhou ("Failed to load resource") e pede /favicon.ico sozinho; o executor ignora a linha duplicada no console e o 404 do favicon na rede.
- **2026-12-19** — Task 5: `erro.html` ganhou `margin:0` no body (a margem padrão fazia a página medir 608 px).
- **2026-12-19** — Task 5: no iPhone 15 (escala 3) a largura vem com arredondamento de subpixel (601 px); o teste confere que passou de 600, não o número exato.
- **2026-12-19** — Task 8: o SKILL.md da sw-auto-test tem limite de 220 linhas (teste); a fronteira foi reescrita para caber nas mesmas 2 linhas: "nem testar o sistema no browser agora (sw-browser-qa): o alvo é o arquivo de TESTE".
- **2026-12-19** — disparo (Task 8): os dois juízes 12/12 entre sw-browser-qa e sw-auto-test. Suítes: 204 na sw-auto-test.
- **2026-12-19** — code review (5 achados, todos corrigidos com teste): demora ao abrir vira `tempo` e a rodada segue (só erro de rede é fora do ar); falha de login, sessão ilegível e Chrome ausente saem com 2 e a pasta do relatório só nasce depois do login; opção desconhecida e `--alvo` sem http saem com 2; `validar` confere o tipo do argumento de cada verbo. 32 testes.
