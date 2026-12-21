# Plano de implementação — sw-browser-qa, fatia 3: mapa do sistema

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** um comando `qa.mjs telas` que abre as rotas sem janela e conta o que cada tela tem, e a seção "Mapa do
sistema" no SKILL.md para o agente escrever `docs/e2e/mapa.md` a partir disso.

**Arquitetura:** `scripts/telas.mjs` (novo) resolve `{id}` pela lista e lê título, botões, links e campos. O `qa.mjs`
ganha o comando e passa a dividir com o `rodar` três pedaços que hoje só ele usa: conferir o alvo, escolher o login e
entrar. `fluxos.mjs` ganha `lerConfig` (login e tempo sem exigir fluxos). Sem suposição que derrube o plano: a de
maior risco (lista sem `<a href>`) só se prova num projeto real, e o comando já trata com "precisa de id".

**Stack:** Node 24, `playwright@1.65.2` e `yaml@2.9.1` no cache, `node --test`. `BQ` = `~/.claude/skills/sw-browser-qa` (os caminhos abaixo são relativos a ela)
(48 testes hoje).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Só grava a sessão de login | Task 2: testes "sem fluxos.yml…" (`readdirSync(raiz)` vazio) e "YAML só de login…" (só o `.auth/<host>.json`) |
| Sem dependência nova | Task 4, step 1: `grep -n "VERSOES =" BQ/scripts/deps.mjs` |

---

### Task 1: Pedaços do `rodar` que o `telas` também usa

**Arquivos:**
- Alterar: `BQ/scripts/qa.mjs` (função `rodar`), `BQ/scripts/fluxos.mjs` (função `carregar`)
- Teste: os 48 atuais (refactor sem mudar comportamento)

**Depende de:** nada

**Contrato que esta task publica:** em `qa.mjs`, `conferirAlvo(alvo)`, `escolherEntrada(cfgLogin, alvo, raiz) -> login`,
`entrar(browser, login, alvo, tempo) -> sessao | null`, `abrir(ver = false) -> browser`; em `fluxos.mjs`,
`lerConfig(raiz) -> { login, tempo }`.

- [x] **Step 1: `lerConfig` e o YAML lido num lugar só**

Em `BQ/scripts/fluxos.mjs`, troque a função `carregar` inteira por:

```js
const ARQUIVO = 'docs/e2e/fluxos.yml';

function lerYaml(arquivo) {
  try {
    return dep('yaml').parse(readFileSync(arquivo, 'utf8'));
  } catch (e) {
    throw erro(2, `${arquivo}: YAML inválido: ${limpar(e.message)}`);
  }
}

export function carregar(raiz) {
  const arquivo = join(raiz, ARQUIVO);
  if (!existsSync(arquivo)) throw erro(2, `não achei ${arquivo}: crie os fluxos primeiro`);
  const cfg = lerYaml(arquivo);
  const problemas = validar(cfg);
  if (problemas.length) throw erro(2, `${arquivo}:\n- ${problemas.join('\n- ')}`);
  return { tela: 'desktop', tempo: 10, alvos: {}, ...cfg };
}

// só login e tempo, sem exigir fluxos: é o que o `telas` usa; sem arquivo, sem login
export function lerConfig(raiz) {
  const arquivo = join(raiz, ARQUIVO);
  const cfg = (existsSync(arquivo) && lerYaml(arquivo)) || {};
  return { login: cfg.login, tempo: typeof cfg.tempo === 'number' && cfg.tempo > 0 ? cfg.tempo : 10 };
}
```

- [x] **Step 2: alvo, login e browser saem do `rodar`**

Em `BQ/scripts/qa.mjs`, antes de `async function rodar`:

```js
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
```

E o começo do `rodar` até o `rodada` fica:

```js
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
```

(o laço `todos:` e o resto da função não mudam).

- [x] **Step 3: testes da área**

Rode: `cd BQ && node --test`
Esperado: 48 pass

### Task 2: comando `telas`

**Arquivos:**
- Criar: `BQ/scripts/telas.mjs`
- Alterar: `BQ/scripts/qa.mjs`, `BQ/scripts/executor.mjs` (exportar `TELAS`)
- Teste: `BQ/tests/rodar.test.mjs` (servidor ganha `/clientes` e `/clientes/7`)

**Depende de:** Task 1

**Contrato que esta task publica:** `qa.mjs telas --raiz . --alvo <url> --rotas /a,/b/{id}` imprime uma lista JSON de
`{ rota, url, abriu, status, titulo?, botoes?, links?, campos?, motivo? }` e sai 0 (ou 2 para alvo, rotas e login).

- [x] **Step 1: escrever os testes que falham**

No servidor de teste de `BQ/tests/rodar.test.mjs`, depois da linha do `/lento`:

```js
    if (caminho === '/clientes') { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); return res.end('<title>Clientes</title><a href="/clientes/7">Padaria</a><a href="/ajuda">Ajuda</a>'); }
    if (caminho === '/clientes/7') { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); return res.end('<title>Cliente 7</title><label for="nome">Nome</label><input id="nome"><button>Salvar</button><button>Excluir</button>'); }
```

No fim do arquivo:

```js
test('telas lê cada rota, resolve o {id} pela lista e não grava nada sem login', async () => {
  // Arrange: sem fluxos.yml
  const raiz = mkdtempSync(join(tmpdir(), 'qa-telas-'));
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

test('telas com YAML só de login entra antes de abrir a área', async () => {
  // Arrange
  const raiz = projeto(COM_LOGIN.slice(0, COM_LOGIN.indexOf('fluxos:')));
  // Act
  const r = await qa(['telas', '--raiz', raiz, '--alvo', alvo, '--rotas', '/area.html'],
    { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'segredo' });
  // Assert
  assert.equal(r.status, 0, r.err);
  const [area] = JSON.parse(r.out);
  assert.deepEqual([area.abriu, area.titulo, area.url], [true, 'Área', `${alvo}/area.html`]);
  assert.deepEqual(readdirSync(join(raiz, 'docs/e2e/.auth')), [`${new URL(alvo).host}.json`]);
});

test('telas sem --rotas ou com alvo sem http sai com 2', async () => {
  const semRotas = await qa(['telas', '--raiz', projeto(FLUXOS), '--alvo', alvo]);
  const semHttp = await qa(['telas', '--raiz', projeto(FLUXOS), '--alvo', '127.0.0.1:8080', '--rotas', '/']);
  assert.equal(semRotas.status, 2);
  assert.match(semRotas.err, /falta --rotas/);
  assert.equal(semHttp.status, 2);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd BQ && node --test --test-name-pattern=telas tests/rodar.test.mjs`
Esperado: FALHA: sai com 2 e `ERRO: use: qa.mjs …` (comando desconhecido)

- [x] **Step 3: exportar as telas do executor**

Em `BQ/scripts/executor.mjs`, linha 7: `const TELAS = {` vira `export const TELAS = {`.

- [x] **Step 4: escrever o `telas.mjs`**

```js
// Abre cada rota sem janela e conta o que a tela tem, para o agente escrever o mapa do sistema.
import { limpar } from './deps.mjs';
import { TELAS } from './executor.mjs';

// /clientes/{id}: abre /clientes e segue o primeiro link do mesmo site que casa com /clientes/<algo>
async function resolver(page, rota, alvo) {
  if (!rota.includes('{')) return new URL(rota, alvo).href;
  const lista = rota.slice(0, rota.indexOf('{')).replace(/\/$/, '') || '/';
  const padrao = new RegExp(`^${rota.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/\{[^}]+\}/g, '[^/]+')}/?$`);
  await page.goto(new URL(lista, alvo).href);
  const origem = new URL(alvo).origin;
  const hrefs = await page.$$eval('a[href]', (as) => as.map((a) => a.href));
  return hrefs.find((h) => new URL(h).origin === origem && padrao.test(new URL(h).pathname)) ?? null;
}

const ler = (page) => page.evaluate(() => {
  const unicos = (xs, n) => [...new Set(xs.map((x) => (x || '').trim()).filter(Boolean))].slice(0, n);
  const rotulo = (el) => (el.id && document.querySelector(`label[for="${el.id}"]`)?.textContent) || el.name || el.placeholder || el.id;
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
      r.status = (await page.goto(r.url))?.status() ?? null;
      telas.push(r.status >= 400 ? { ...r, motivo: `respondeu ${r.status}` } : { ...r, abriu: true, ...(await ler(page)) });
    } catch (e) {
      telas.push({ ...r, motivo: limpar(e.message) });
    }
  }
  await ctx.close();
  return telas;
}
```

- [x] **Step 5: o comando no `qa.mjs`**

Imports: `import { carregar, lerConfig, problemaDeTela } from './fluxos.mjs';` e
`import { lerTelas } from './telas.mjs';`. Antes do `try` final:

```js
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
```

No `parseArgs`, acrescente `rotas: { type: 'string' }`; no despacho, antes do `else throw`:

```js
  else if (comando === 'telas') await telas(opcoes);
```

e na mensagem de uso troque `rodar|relatorio` por `rodar|relatorio|telas` e acrescente `[--rotas /a,/b/{id}]`.

- [x] **Step 6: rodar e confirmar que passa**

Rode: `cd BQ && node --test tests/rodar.test.mjs tests/cli.test.mjs`
Esperado: todos pass

### Task 3: SKILL.md com a seção "Mapa do sistema" e a referência do mapa

**Arquivos:**
- Criar: `BQ/references/mapa.md`
- Alterar: `BQ/SKILL.md`
- Teste: `BQ/tests/skill.test.mjs`

**Depende de:** Task 2

- [x] **Step 1: escrever o teste que falha**

No fim de `BQ/tests/skill.test.mjs`:

```js
test('o mapa: só atualiza a pedido, parte do docs/project e usa o comando telas', () => {
  for (const trecho of ['## Mapa do sistema', '**Só atualize quando o usuário pedir.**', 'docs/project/inventory.json',
    'QA telas --raiz', 'references/mapa.md', 'parta do mapa']) assert.ok(SKILL.includes(trecho), trecho);
  const ref = plano('references/mapa.md');
  for (const trecho of ['| Tela | O que faz | Ações | Abriu | Fluxo |', 'precisa de id', 'git rev-parse --short HEAD']) {
    assert.ok(ref.includes(trecho), trecho);
  }
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd BQ && node --test tests/skill.test.mjs`
Esperado: FALHA com `## Mapa do sistema`

- [x] **Step 3: SKILL.md**

Na seção 2, o trecho `Sem o arquivo, leia as rotas e telas do projeto (rotas do backend, páginas do front, menu),`
vira `Sem o arquivo, parta do mapa (seção "Mapa do sistema"; sem mapa, ofereça fazê-lo) e` (o resto da frase,
"proponha de 3 a 6 fluxos…", fica). Antes de `## Não faz`:

```markdown
## Mapa do sistema

`docs/e2e/mapa.md` diz quais telas o sistema tem, o que cada uma faz e quais já têm fluxo. Faça quando o usuário pedir
("faz o mapa", "atualiza o mapa") ou ofereça antes de propor fluxos, se ele não existir. **Só atualize quando o
usuário pedir.**

1. Liste as URLs das telas. Com `docs/project/inventory.json` (sw-codebase-guide), a seção `superficie` aponta os
   arquivos de rota: leia só esses. Sem ele, procure as rotas no código (backend e páginas do front).
2. Pergunte o alvo e rode `QA telas --raiz . --alvo <url> --rotas /a,/b/{id}`. Ele abre cada tela sem janela (logado,
   se o `fluxos.yml` tiver `login`) e imprime título, botões, links e campos; `{id}` é resolvido pela lista.
3. Escreva o mapa no formato de `references/mapa.md`.

Ao usar o mapa, diga de quando ele é e quantos commits tem de atraso (`git rev-list --count <commit>..HEAD`).
```

- [x] **Step 4: a referência**

Arquivo inteiro `BQ/references/mapa.md`:

````markdown
# `docs/e2e/mapa.md` — o mapa do sistema

Você escreve a partir do que o `QA telas` imprimiu.

```markdown
# Mapa do sistema
> feito em 2026-12-21 · commit a1b2c3d · alvo http://localhost:8080

| Tela | O que faz | Ações | Abriu | Fluxo |
|---|---|---|---|---|
| /clientes | lista e busca clientes | Novo cliente, Buscar | ✓ | Cadastro de cliente |
| /clientes/{id} | detalhe e edição do cliente | Salvar, Excluir | ✓ (via /clientes/7) | — |
| /pedidos/{id} | — | — | ✗ precisa de id | — |
```

- **Cabeçalho:** a data, o commit (`git rev-parse --short HEAD`) e o alvo conferido.
- **Tela:** a rota como está no código, com `{id}`.
- **O que faz:** uma frase a partir do título, dos botões e dos campos. Sem inventar regra de negócio; na dúvida, `—`.
- **Ações:** os botões que fazem algo (não "Fechar" nem "Voltar").
- **Abriu:** `✓`, `✓ (via <url usada no {id}>)` ou `✗ <motivo>`.
- **Fluxo:** o nome do fluxo do `fluxos.yml` que passa por essa tela (`abrir` ou navegação até ela); `—` quando
  nenhum: é o que falta testar.
````

- [x] **Step 5: rodar e confirmar que passa**

Rode: `cd BQ && node --test tests/skill.test.mjs`
Esperado: todos pass

### Task 4: Fechamento

**Arquivos:**
- Alterar: `docs/specs/2026-12-21-mapa-do-sistema/plan.md` (log), `CHANGELOG.md`
- Teste: suíte completa

**Depende de:** Tasks 1-3

- [x] **Step 1: suíte completa e dependências**

Rode: `cd BQ && node --test && grep -n "VERSOES =" scripts/deps.mjs`
Esperado: 52 pass (48 + 3 + 1); `VERSOES = { playwright: '1.65.2', yaml: '2.9.1' }`

- [x] **Step 2: code review por subagente** (template `~/.claude/skills/sw-plan/code-review-subagent-prompt.md`), mostrar
os achados e perguntar o que corrigir e se publica.

```bash
diff -ruN <scratchpad>/bq-base3 ~/.claude/skills/sw-browser-qa -x node_modules
```

- [ ] **Step 3: publicar com o sim**

```bash
make sync SKILL=sw-browser-qa BUMP=minor && make check
```

## Ajustes durante a execução

- **2026-12-21** — base da revisão final: cópia da skill em `<scratchpad>/bq-base3` antes da Task 1.
- **2026-12-21** — task 2: o Chrome lança erro (`ERR_HTTP_RESPONSE_CODE_FAILURE`) em página 4xx/5xx sem corpo, em vez de devolver o status. O `telas.mjs` ganhou `ir(page, url)`, que guarda o status da navegação e só relança quando nem houve resposta; a lista que responde 4xx vira "precisa de id".
- **2026-12-21** — code review (1 médio, 3 leves): corrigidos com teste a tela que redireciona (sai `abriu: false`, `motivo: redirecionou para <caminho>`) e o id com aspas (`CSS.escape`); o comentário do `ir` passou a dizer que erro depois da resposta (inclusive tempo de imagem) vale como aberta. Fica como está: rota sem barra inicial com alvo em subcaminho não resolve o `{id}` (o SKILL.md ensina a rota com barra). 53 testes.
