# Plano de implementação — sw-browser-qa, fatia 2: limpeza e relatório

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** tirar as 7 duplicações da skill e criar o relatório por público (Markdown, HTML, PDF, slides Marp,
com logomarca) a partir de um `resumo.json` escrito pelo agente.

**Arquitetura:** `scripts/resumo.mjs` valida o resumo e monta Markdown, HTML e slides a partir de `resumo.json` +
`resultado.json`; o comando `qa.mjs relatorio` grava os arquivos e imprime o PDF do HTML com o Chrome headless.
A limpeza só move código e texto: nenhum comportamento muda.

**Stack:** Node 24, `playwright@1.65.2` e `yaml@2.9.1` em `~/.cache/sw-browser-qa/node`, `node --test`.
`BQ` = `~/.claude/skills/sw-browser-qa`. Testes rodam com `cd BQ && node --test` (35 hoje).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Sem dependência nova | Task 6, step 1: `grep -n "VERSOES" BQ/scripts/deps.mjs` continua com só `playwright` e `yaml` |
| HTML autocontido | Task 3, teste "o HTML só tem imagens embutidas" |
| Uma lista de telas | Task 2, step 4: o `grep -c` soma 1 |

---

### Task 1: Spike — PDF com o Chrome do sistema

**Arquivos:**
- Criar: `<scratchpad>/spike-pdf.mjs` (descartável; não vira produção)

**Depende de:** nada

Deu certo se: o arquivo começa com `%PDF`, o fundo vermelho sai no PDF (olhar a página 1) e 4 prints 1920x1080
somam menos de 5 MB. Se o `page.pdf` falhar com `channel: 'chrome'`: o plano muda para gerar só HTML e avisar que o
PDF sai pelo "imprimir" do browser (Tasks 4 e 5 perdem o formato `pdf`).

- [x] **Step 1: escrever e rodar o spike**

```js
// <scratchpad>/spike-pdf.mjs
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { readFileSync, statSync } from 'node:fs';

const { chromium } = createRequire(join(homedir(), '.cache/sw-browser-qa/node') + '/')('playwright');
const saida = process.argv[2];
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
await page.goto(pathToFileURL(join(homedir(), '.claude/skills/sw-browser-qa/tests/app/index.html')).href);
const img = `<img src="data:image/png;base64,${(await page.screenshot()).toString('base64')}" style="max-width:100%">`;
await page.setContent(`<style>*{-webkit-print-color-adjust:exact;print-color-adjust:exact}</style>
<h1 style="background:#b42318;color:#fff;padding:1rem">Não liberar</h1>${img.repeat(4)}`);
await page.pdf({ path: saida, format: 'A4', printBackground: true });
await browser.close();
console.log(readFileSync(saida).subarray(0, 4).toString(), `${(statSync(saida).size / 1e6).toFixed(2)} MB`);
```

Rode: `node <scratchpad>/spike-pdf.mjs <scratchpad>/spike.pdf`
Esperado: `%PDF 0.xx MB` (menos de 5). Abra `<scratchpad>/spike.pdf` página 1 e confirme o fundo vermelho.

- [x] **Step 2: registrar o resultado em "Ajustes durante a execução"**

```markdown
- **2026-12-20** — spike: `page.pdf` com `channel: 'chrome'` <funcionou/falhou>, 4 prints = <N> MB, fundo <sim/não>.
```

### Task 2: Limpeza das 7 duplicações

**Arquivos:**
- Alterar: `BQ/scripts/deps.mjs`, `BQ/scripts/executor.mjs`, `BQ/scripts/fluxos.mjs`, `BQ/scripts/qa.mjs`,
  `BQ/scripts/login.mjs`, `BQ/SKILL.md`, `BQ/references/fluxos.md`
- Teste: os 35 atuais (a limpeza não muda comportamento nem mensagem)

**Depende de:** nada

**Contrato que esta task publica:** `limpar(msg) -> string` em `deps.mjs`; `TELAS_VALIDAS` e
`problemaDeTela(valor) -> string | null` em `fluxos.mjs`.

- [x] **Step 1: `limpar` vai para `deps.mjs`**

Em `BQ/scripts/deps.mjs`, depois de `export const erro = …`:

```js
// primeira linha da mensagem do Playwright, sem as cores do terminal
export const limpar = (msg) => msg.split('\n')[0].replace(/\x1b\[[0-9;]*m/g, '');
```

Em `BQ/scripts/executor.mjs`, apague as linhas 19-20 (o comentário e o `export const limpar`) e troque o import:

```js
import { dep, erro, limpar } from './deps.mjs';
```

Em `BQ/scripts/qa.mjs`, linhas 8-9:

```js
import { CACHE, VERSOES, erro, limpar } from './deps.mjs';
import { abrirBrowser, logarPorFormulario, rodarFluxo, telasDe } from './executor.mjs';
```

- [x] **Step 2: telas num lugar só e `limpar` no YAML inválido**

Em `BQ/scripts/fluxos.mjs`: import `import { dep, erro, limpar } from './deps.mjs';`, e depois de `const CRITERIOS`:

```js
export const TELAS_VALIDAS = ['desktop', 'mobile', 'ambas'];
export const problemaDeTela = (valor) => (TELAS_VALIDAS.includes(valor) ? null
  : `use desktop, mobile ou ambas (veio ${valor})`);
```

No `validar`, troque o bloco do `cfg.tela` por:

```js
  const tela = cfg.tela === undefined ? null : problemaDeTela(cfg.tela);
  if (tela) problemas.push(`tela: ${tela}`);
```

No `carregar`, troque `${e.message.split('\n')[0]}` por `${limpar(e.message)}`. Em `BQ/scripts/qa.mjs`, import
`import { carregar, problemaDeTela } from './fluxos.mjs';` e troque o bloco do `--tela` por:

```js
  const problema = tela === undefined ? null : problemaDeTela(tela);
  if (problema) throw erro(2, `--tela: ${problema}`);
```

- [x] **Step 3: versão do codegen vem de `VERSOES`**

Em `BQ/scripts/login.mjs`: `import { VERSOES } from './deps.mjs';` e na última linha:

```js
  return { tipo: 'pedir', comando: `npx playwright@${VERSOES.playwright} codegen --save-storage=${relative(raiz, destino)} ${alvo}` };
```

- [x] **Step 4: rodar os testes e conferir a lista única**

Rode: `cd BQ && node --test && grep -c "'desktop', 'mobile', 'ambas'" scripts/*.mjs`
Esperado: 35 pass; `scripts/fluxos.mjs:1` e `0` nos outros.

- [x] **Step 5: texto sem repetição no SKILL.md e na referência**

Em `BQ/SKILL.md`:
- passo 3.2: `**Desktop** / **Celular** / **Ambos**` → `**Desktop** / **Mobile** / **Ambas**`;
- passo 3.5, a frase das larguras vira:

```markdown
   nada de Playwright MCP. As larguras de cada tela estão em `references/fluxos.md`; com janela, o desktop usa a
   janela maximizada.
```

- seção 4: `(fluxo · desktop · celular)` → `(fluxo · desktop · mobile)` e apague a oração
  `; relatório e sessão nunca vão para o git` (o fim fica `O `relatorio.html` da mesma pasta é a versão legível.`).
  A `description` mantém "celular" (decisão do spec).

Em `BQ/references/fluxos.md`, linha 8: `# padrão; se o arquivo existe, usa` → `# padrão`; e na linha 5:

```yaml
tela: ambas          # desktop (1920x1080, padrão; com --ver, a janela maximizada) | mobile (iPhone 15, 393 px) | ambas
```

- [x] **Step 6: testes da área**

Rode: `cd BQ && node --test`
Esperado: 35 pass (o `skill.test.mjs` não cita "Celular").

### Task 3: `resumo.mjs` — validar e montar Markdown, HTML e slides

**Arquivos:**
- Criar: `BQ/scripts/resumo.mjs`
- Alterar: `BQ/scripts/relatorio.mjs:2` (`esc` exportado para não duplicar)
- Teste: `BQ/tests/resumo.test.mjs`

**Depende de:** Task 2

**Contrato que esta task publica:** `PUBLICOS`, `validarResumo(r) -> string[]`, `dataUrl(arquivo) -> string | null`,
`paraMarkdown(resumo, resultado) -> string`, `paraSlides(resumo, resultado) -> string`,
`paraHtml(resumo, resultado, { pasta, logo }) -> string`.

- [x] **Step 1: escrever os testes que falham**

```js
// BQ/tests/resumo.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { validarResumo, paraMarkdown, paraSlides, paraHtml } from '../scripts/resumo.mjs';

const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
const RESULTADO = { alvo: 'http://127.0.0.1:8080', quando: '20/12/2026 17:00', resultados: [
  { fluxo: 'Cadastro', tela: 'desktop', ok: true, console: [], rede: [], estouros: [] },
  { fluxo: 'Checkout', tela: 'mobile', ok: false, passo: 3, motivo: 'conferir', erro: 'o texto "Pago" não apareceu',
    url: 'http://127.0.0.1:8080/checkout', print: 'checkout-mobile-passo3.png',
    console: ['TypeError: x is undefined'], rede: ['500 POST http://127.0.0.1:8080/api/pagar'], estouros: [] },
] };
const resumo = (publico, achados) => ({ publico, veredito: 'nao liberar', recomendacao: 'Corrigir o checkout antes de liberar.',
  achados: achados ?? [{ titulo: 'Pagamento não conclui no mobile', impacto: 'o cliente não consegue pagar', fluxo: 'Checkout', tela: 'mobile' }] });

test('resumo válido passa e o inválido lista cada campo', () => {
  assert.deepEqual(validarResumo(resumo('gestor')), []);
  assert.deepEqual(validarResumo({ publico: 'chefe', veredito: 'talvez', recomendacao: ' ', achados: [{ titulo: 'x' }] }), [
    'publico: use gestor, cliente, tecnico',
    'veredito: use liberar, liberar com ressalvas, nao liberar',
    'recomendacao: escreva uma frase',
    'achados[0]: precisa de titulo e impacto',
  ]);
});

test('o gestor não vê console nem rede; o técnico vê', () => {
  // Act
  const gestor = paraMarkdown(resumo('gestor'), RESULTADO);
  const tecnico = paraMarkdown(resumo('tecnico'), RESULTADO);
  // Assert
  for (const md of [gestor, tecnico]) {
    for (const trecho of ['## Não liberar', '- 1 de 1 fluxos ok no desktop', '- 0 de 1 fluxos ok no mobile',
      '![Pagamento não conclui no mobile](checkout-mobile-passo3.png)', '- Checkout: ✗ mobile']) assert.ok(md.includes(trecho), trecho);
  }
  assert.doesNotMatch(gestor, /TypeError|500 POST/);
  assert.match(tecnico, /## Detalhes técnicos[\s\S]*console: TypeError[\s\S]*rede: 500 POST/);
});

test('o HTML só tem imagens embutidas, com print e logo', () => {
  // Arrange
  const pasta = mkdtempSync(join(tmpdir(), 'qa-resumo-'));
  writeFileSync(join(pasta, 'checkout-mobile-passo3.png'), PNG);
  // Act
  const html = paraHtml(resumo('cliente'), RESULTADO, { pasta, logo: 'data:image/png;base64,AAAA' });
  // Assert
  const fontes = [...html.matchAll(/src="([^"]*)"/g)].map((m) => m[1]);
  assert.equal(fontes.length, 2);
  assert.ok(fontes.every((f) => f.startsWith('data:image/png;base64,')));
  assert.ok(fontes.includes(`data:image/png;base64,${PNG.toString('base64')}`));
  assert.match(html, /relatório para Cliente/);
});

test('os slides são Marp: capa, veredito, um por achado e próximo passo', () => {
  const slides = paraSlides(resumo('gestor'), RESULTADO);
  assert.ok(slides.startsWith('---\nmarp: true\npaginate: true\n---\n'));
  assert.equal(slides.split('\n\n---\n\n').length, 4);
  assert.match(slides, /## Próximo passo\n\nCorrigir o checkout antes de liberar\./);
});

test('achado sem fluxo sai sem imagem', () => {
  const md = paraMarkdown(resumo('gestor', [{ titulo: 'Menu confuso', impacto: 'demora para achar relatórios' }]), RESULTADO);
  assert.match(md, /### Menu confuso\n\ndemora para achar relatórios\n/);
  assert.doesNotMatch(md, /!\[Menu confuso\]/);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd BQ && node --test tests/resumo.test.mjs`
Esperado: FALHA com `Cannot find module '…/scripts/resumo.mjs'`

- [x] **Step 3: exportar o `esc` do relatório técnico**

Em `BQ/scripts/relatorio.mjs:2`, `const esc =` vira `export const esc =`.

- [x] **Step 4: escrever o `resumo.mjs`**

```js
// Relatório por público: o resumo.json do agente + o resultado.json viram Markdown, HTML e slides Marp.
import { readFileSync } from 'node:fs';
import { extname, join } from 'node:path';
import { esc } from './relatorio.mjs';

export const PUBLICOS = { gestor: 'Quem decide', cliente: 'Cliente', tecnico: 'Equipe técnica' };
const VEREDITOS = { liberar: 'Liberar', 'liberar com ressalvas': 'Liberar com ressalvas', 'nao liberar': 'Não liberar' };
const COR = { Liberar: '#1e7b45', 'Liberar com ressalvas': '#9a6700', 'Não liberar': '#b42318' };
const MIME = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp' };

export function validarResumo(r) {
  if (!r || typeof r !== 'object') return ['resumo.json precisa ser um objeto'];
  const problemas = [];
  if (!PUBLICOS[r.publico]) problemas.push(`publico: use ${Object.keys(PUBLICOS).join(', ')}`);
  if (!VEREDITOS[r.veredito]) problemas.push(`veredito: use ${Object.keys(VEREDITOS).join(', ')}`);
  if (typeof r.recomendacao !== 'string' || !r.recomendacao.trim()) problemas.push('recomendacao: escreva uma frase');
  if (!Array.isArray(r.achados)) problemas.push('achados: use uma lista (pode ser vazia)');
  else r.achados.forEach((a, i) => { if (!a?.titulo || !a?.impacto) problemas.push(`achados[${i}]: precisa de titulo e impacto`); });
  return problemas;
}

export const dataUrl = (arquivo) => {
  const mime = MIME[extname(arquivo).toLowerCase()];
  return mime ? `data:${mime};base64,${readFileSync(arquivo).toString('base64')}` : null;
};

const detalhesDe = (r) => [...r.console.map((c) => `console: ${c}`), ...r.rede.map((c) => `rede: ${c}`),
  ...r.estouros.map((e) => `largura: ${e.largura}px numa tela de ${e.tela}px em ${e.url}`)];

function montar(resumo, { alvo, quando, resultados }) {
  const telas = [...new Set(resultados.map((r) => r.tela))];
  return {
    alvo, quando, para: PUBLICOS[resumo.publico], veredito: VEREDITOS[resumo.veredito], recomendacao: resumo.recomendacao,
    contagem: telas.map((t) => {
      const daTela = resultados.filter((r) => r.tela === t);
      return `${daTela.filter((r) => r.ok).length} de ${daTela.length} fluxos ok no ${t}`;
    }),
    // o print do achado: casa fluxo e tela com o resultado; sem tela, a primeira tela que falhou
    achados: resumo.achados.map((a) => ({ ...a,
      print: resultados.find((r) => !r.ok && r.fluxo === a.fluxo && (!a.tela || r.tela === a.tela))?.print ?? null })),
    testados: [...new Set(resultados.map((r) => r.fluxo))].map((fluxo) => `${fluxo}: ${resultados
      .filter((r) => r.fluxo === fluxo).map((r) => `${r.ok ? '✓' : '✗'} ${r.tela}`).join(' · ')}`),
    detalhes: resumo.publico === 'tecnico' ? resultados.filter((r) => detalhesDe(r).length) : [],
  };
}

export function paraMarkdown(resumo, resultado) {
  const d = montar(resumo, resultado);
  const linhas = [`# QA no browser · ${d.alvo}`, '', `${d.quando} · relatório para ${d.para}`, '',
    `## ${d.veredito}`, '', d.recomendacao, '', ...d.contagem.map((c) => `- ${c}`), ''];
  if (d.achados.length) linhas.push('## O que encontramos', '');
  for (const a of d.achados) linhas.push(`### ${a.titulo}`, '', a.impacto, '', ...(a.print ? [`![${a.titulo}](${a.print})`, ''] : []));
  linhas.push('## O que foi testado', '', ...d.testados.map((t) => `- ${t}`), '');
  if (d.detalhes.length) linhas.push('## Detalhes técnicos', '');
  for (const r of d.detalhes) linhas.push(`### ${r.fluxo} (${r.tela})`, '', ...detalhesDe(r).map((l) => `- ${l}`), '');
  return linhas.join('\n');
}

export function paraSlides(resumo, resultado) {
  const d = montar(resumo, resultado);
  const slides = [`# QA no browser\n\n${d.alvo} · ${d.quando}`, `## ${d.veredito}\n\n${d.contagem.map((c) => `- ${c}`).join('\n')}`,
    ...d.achados.map((a) => `## ${a.titulo}\n\n${a.impacto}${a.print ? `\n\n![w:900](${a.print})` : ''}`),
    `## Próximo passo\n\n${d.recomendacao}`];
  return `---\nmarp: true\npaginate: true\n---\n\n${slides.join('\n\n---\n\n')}\n`;
}

export function paraHtml(resumo, resultado, { pasta, logo = null }) {
  const d = montar(resumo, resultado);
  const achados = d.achados.map((a) => `<article><h3>${esc(a.titulo)}</h3><p>${esc(a.impacto)}</p>`
    + `${a.print ? `<img src="${dataUrl(join(pasta, a.print))}" alt="${esc(a.titulo)}">` : ''}</article>`).join('');
  const detalhes = d.detalhes.map((r) => `<h3>${esc(r.fluxo)} (${esc(r.tela)})</h3><ul>${detalhesDe(r)
    .map((l) => `<li>${esc(l)}</li>`).join('')}</ul>`).join('');
  return `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QA no browser · ${esc(d.alvo)}</title>
<style>@page{size:A4;margin:14mm}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#17171a}
.logo{max-height:56px}.veredito{color:#fff;background:${COR[d.veredito]};border-radius:8px;padding:1rem 1.25rem}
.veredito h2{margin:0}article{break-inside:avoid;border:1px solid #e3e3e5;border-radius:8px;padding:1rem;margin:1rem 0}
article img{max-width:100%;border:1px solid #e3e3e5}</style>
${logo ? `<img class="logo" src="${logo}" alt="logomarca">` : ''}
<h1>QA no browser · ${esc(d.alvo)}</h1><p>${esc(d.quando)} · relatório para ${d.para}</p>
<section class="veredito"><h2>${d.veredito}</h2><p>${esc(d.recomendacao)}</p><p>${esc(d.contagem.join(' · '))}</p></section>
${achados ? `<h2>O que encontramos</h2>${achados}` : ''}
<h2>O que foi testado</h2><ul>${d.testados.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
${detalhes ? `<h2>Detalhes técnicos</h2>${detalhes}` : ''}</html>`;
}
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `cd BQ && node --test tests/resumo.test.mjs`
Esperado: 5 pass

### Task 4: comando `qa.mjs relatorio` (arquivos e PDF)

**Arquivos:**
- Alterar: `BQ/scripts/qa.mjs`
- Teste: `BQ/tests/relatorio.test.mjs`

**Depende de:** Tasks 1 e 3

**Contrato que esta task publica:** `qa.mjs relatorio --pasta <p> --formato md,html,pdf,slides [--logo <img>]` grava
`relatorio-<publico>.{md,html,pdf}` e `relatorio-<publico>-slides.md`, imprime os caminhos; sai 0 ou 2.

- [x] **Step 1: escrever os testes que falham**

```js
// BQ/tests/relatorio.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const QA = join(dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'qa.mjs');
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
const qa = (args) => spawnSync('node', [QA, ...args], { encoding: 'utf8' });

function rodada({ comResumo = true } = {}) {
  const pasta = mkdtempSync(join(tmpdir(), 'qa-relatorio-'));
  writeFileSync(join(pasta, 'resultado.json'), JSON.stringify({ alvo: 'http://127.0.0.1:8080', quando: '20/12/2026',
    resultados: [{ fluxo: 'Checkout', tela: 'mobile', ok: false, passo: 3, motivo: 'conferir', erro: 'x', url: 'u',
      print: 'checkout.png', console: [], rede: [], estouros: [] }] }));
  writeFileSync(join(pasta, 'checkout.png'), PNG);
  writeFileSync(join(pasta, 'marca.png'), PNG);
  if (comResumo) {
    writeFileSync(join(pasta, 'resumo.json'), JSON.stringify({ publico: 'gestor', veredito: 'nao liberar',
      recomendacao: 'Corrigir o checkout.', achados: [{ titulo: 'Pagamento falha', impacto: 'não vende', fluxo: 'Checkout' }] }));
  }
  return pasta;
}

test('gera os quatro formatos, com PDF de verdade', () => {
  // Arrange
  const pasta = rodada();
  // Act
  const r = qa(['relatorio', '--pasta', pasta, '--formato', 'md,html,pdf,slides', '--logo', join(pasta, 'marca.png')]);
  // Assert
  assert.equal(r.status, 0, r.stderr);
  assert.deepEqual(r.stdout.trim().split('\n').map((l) => l.slice(pasta.length + 1)),
    ['relatorio-gestor.md', 'relatorio-gestor-slides.md', 'relatorio-gestor.html', 'relatorio-gestor.pdf']);
  assert.equal(readFileSync(join(pasta, 'relatorio-gestor.pdf')).subarray(0, 4).toString(), '%PDF');
  assert.match(readFileSync(join(pasta, 'relatorio-gestor.html'), 'utf8'), /class="logo" src="data:image\/png;base64,/);
});

test('sem resumo, com formato errado ou sem formato sai com 2', () => {
  const pasta = rodada({ comResumo: false });
  const semResumo = qa(['relatorio', '--pasta', pasta, '--formato', 'md']);
  const errado = qa(['relatorio', '--pasta', rodada(), '--formato', 'docx']);
  const semFormato = qa(['relatorio', '--pasta', rodada()]);
  assert.equal(semResumo.status, 2);
  assert.match(semResumo.stderr, /não consegui ler .*resumo\.json/);
  assert.equal(errado.status, 2);
  assert.match(errado.stderr, /--formato: use um ou mais de md, html, pdf, slides \(veio docx\)/);
  assert.equal(semFormato.status, 2);
});

test('logo em formato que não é imagem sai com 2', () => {
  const pasta = rodada();
  writeFileSync(join(pasta, 'marca.txt'), 'x');
  const r = qa(['relatorio', '--pasta', pasta, '--formato', 'html', '--logo', join(pasta, 'marca.txt')]);
  assert.equal(r.status, 2);
  assert.match(r.stderr, /logo: use png, jpg, svg ou webp/);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd BQ && node --test tests/relatorio.test.mjs`
Esperado: FALHA: sai com 2 e `ERRO: use: qa.mjs preparar|validar|rodar …` (comando desconhecido)

- [x] **Step 3: escrever o comando**

Em `BQ/scripts/qa.mjs`, import `import { dataUrl, paraHtml, paraMarkdown, paraSlides, validarResumo } from './resumo.mjs';`
e, antes do `try` final:

```js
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
  const pagina = paraHtml(resumo, resultado, { pasta, logo: marca });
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
```

No `parseArgs`, acrescente `pasta: { type: 'string' }, formato: { type: 'string' }, logo: { type: 'string' }`; no
despacho, antes do `else throw`:

```js
  else if (comando === 'relatorio') await relatorio(opcoes);
```

e a mensagem de uso vira:

```js
  else throw erro(2, 'use: qa.mjs preparar|validar|rodar|relatorio --raiz <projeto> [--alvo <url>] [--fluxo <nome>] '
    + '[--tela desktop|mobile|ambas] [--ver] [--pasta <p> --formato md,html,pdf,slides --logo <img>]');
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd BQ && node --test tests/relatorio.test.mjs tests/cli.test.mjs`
Esperado: todos pass

### Task 5: SKILL.md pergunta o público e o formato; referência do resumo

**Arquivos:**
- Criar: `BQ/references/relatorio.md`
- Alterar: `BQ/SKILL.md`
- Teste: `BQ/tests/skill.test.mjs`

**Depende de:** Task 4

- [x] **Step 1: escrever o teste que falha**

Acrescente em `BQ/tests/skill.test.mjs`:

```js
test('pergunta para quem é o relatório e manda escrever o resumo pela referência', () => {
  for (const trecho of ['**Relatório.**', '**para quem**', 'QA relatorio --pasta', 'references/relatorio.md']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
  assert.ok(!SKILL.includes('**Celular**'));
  const ref = plano('references/relatorio.md');
  for (const trecho of ['`gestor`', '`cliente`', '`tecnico`', '`nao liberar`', 'sem jargão']) assert.ok(ref.includes(trecho), trecho);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd BQ && node --test tests/skill.test.mjs`
Esperado: FALHA com `**Relatório.**`

- [x] **Step 3: escrever a seção e a referência**

No fim da seção 4 do `BQ/SKILL.md` (antes de `## Não faz`):

```markdown
**Relatório.** Depois de mostrar o resultado, sempre pergunte numa chamada só: **para quem** (Quem decide / Cliente /
Equipe técnica / Não precisa), o **formato** (multiSelect: Markdown, HTML, PDF, Slides) e se há **logomarca** (o
caminho da imagem no "Other"). Com público escolhido, grave `resumo.json` na pasta da rodada seguindo
`references/relatorio.md` e rode `QA relatorio --pasta <pasta> --formato md,html,pdf,slides [--logo <imagem>]`, só com
os formatos pedidos. Mande os arquivos impressos ao usuário. O `relatorio.html` técnico continua na pasta.
```

````markdown
# `resumo.json` — o texto do relatório por público

Fica na pasta da rodada, ao lado do `resultado.json`. O script monta os formatos; o texto é seu.

```json
{ "publico": "gestor", "veredito": "nao liberar", "recomendacao": "Corrigir o checkout antes de liberar.",
  "achados": [{ "titulo": "Pagamento não conclui no mobile", "impacto": "o cliente não consegue pagar",
                "fluxo": "Checkout", "tela": "mobile" }] }
```

| Campo | Valores |
|---|---|
| `publico` | `gestor` (quem decide), `cliente`, `tecnico` (equipe técnica) |
| `veredito` | `liberar`, `liberar com ressalvas`, `nao liberar` |
| `recomendacao` | uma frase: o próximo passo |
| `achados` | lista (pode ser vazia) de `titulo` e `impacto`; `fluxo` e `tela` puxam o print da falha |

**Como escrever.** Para `gestor` e `cliente`, sem jargão: nada de seletor, status HTTP, console ou nome de arquivo;
o impacto é o que a pessoa perde ("o cliente não consegue pagar"). Um achado por problema, do mais grave para o
menor. Para `tecnico`, pode citar o motivo, o erro e a URL; console, rede e largura entram sozinhos. Falha por "a
tela mudou" não é achado de sistema: diga isso na recomendação ("ajustar o teste do cadastro").
````

(O segundo bloco é o arquivo inteiro `BQ/references/relatorio.md`.)

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd BQ && node --test tests/skill.test.mjs`
Esperado: 5 pass

### Task 6: Fechamento

**Arquivos:**
- Alterar: `docs/specs/2026-12-20-limpeza-e-relatorio/plan.md` (log), `CHANGELOG.md`
- Teste: suíte completa

**Depende de:** Tasks 1-5

- [x] **Step 1: suíte completa e dependências**

Rode: `cd BQ && node --test && grep -n "VERSOES =" scripts/deps.mjs`
Esperado: 44 pass (35 + 5 + 3 + 1); `VERSOES = { playwright: '1.65.2', yaml: '2.9.1' }`

- [x] **Step 2: code review por subagente** (template `~/.claude/skills/sw-plan/code-review-subagent-prompt.md`;
diff entre `<scratchpad>/bq-base` e `BQ`), mostrar os achados e perguntar o que corrigir e se publica.

```bash
diff -ruN <scratchpad>/bq-base ~/.claude/skills/sw-browser-qa -x node_modules
```

- [x] **Step 3: publicar com o sim** (`make sync SKILL=sw-browser-qa BUMP=minor`, CHANGELOG, `make check`, commit e push)

```bash
make sync SKILL=sw-browser-qa BUMP=minor && make check
```

## Ajustes durante a execução

- **2026-12-20** — base da revisão final: cópia da skill em `<scratchpad>/bq-base` antes da Task 2 (a skill fica fora do git).
- **2026-12-20** — spike: `page.pdf` com `channel: 'chrome'` funcionou, 4 prints 1920x1080 = 0,02 MB, fundo vermelho saiu (conferido em imagem da página 1).
- **2026-12-20** — code review (1 médio, 3 baixos) + 1 da fatia 1, todos corrigidos com teste: o HTML só é montado quando pedem html ou pdf, e print ausente sai sem imagem; `validarResumo` usa `Object.hasOwn`; SKILL.md cita `playwright@<versão>`; comentário do `qa.mjs` cita `relatorio`; o nome do print tira o acento (`botao-…`, não `bota-o-…`). 48 testes.
- **2026-12-20** — com a máquina em carga 13-15, testes com `tempo: 1` e o de `--ver` (espera 2 s) falharam por tempo; sozinhos e com a carga normal, 48 de 48.
