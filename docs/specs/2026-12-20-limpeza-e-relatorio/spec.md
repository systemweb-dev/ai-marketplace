---
titulo: Limpeza e relatório
slug: 2026-12-20-limpeza-e-relatorio
criado: 2026-12-20
estado: concluido
mapa: 2026-12-19-sw-browser-qa-testar-o-sistema-no-browser
fatia: 2
---

# sw-browser-qa — fatia 2: limpeza e relatório

## Objetivo & outcome

Depois de uma rodada, o dono escolhe para quem é o relatório e em que formato, e recebe um arquivo pronto para
mostrar: Markdown, HTML, PDF e/ou slides, com a logomarca se quiser [usuário]. Junto, a skill perde as 7 duplicações
achadas no review, para crescer nas fatias 3 e 4 sem repetir regra em dois lugares.

## Exploração & decisões

Veio da exploração de ideias de 2026-12-20 (documento fora do repositório). Pesquisa: relatório de teste para quem
decide se lê em 30 a 60 segundos e termina numa recomendação de liberar ou não
[doc: https://www.testrail.com/blog/qa-report-template/ · consultado 2026-12-20]. O `page.pdf()` do Playwright gera
PDF A4 só no Chromium e precisa de `print-color-adjust: exact` para manter o fundo
[doc: https://www.checklyhq.com/docs/learn/playwright/generating-pdfs/ · consultado 2026-12-20].

## Arquitetura

**Na conversa** (SKILL.md, seção 4): depois do resultado, sempre pergunta numa chamada o público (Quem decide /
Cliente / Equipe técnica / Não precisa), o formato (multiSelect: Markdown, HTML, PDF, Slides) e se há logomarca
[usuário]. Com público, o agente grava `resumo.json` na pasta da rodada e roda o comando.

```json
{ "publico": "gestor", "veredito": "nao liberar", "recomendacao": "Corrigir o checkout antes de liberar.",
  "achados": [{ "titulo": "Checkout não conclui no mobile", "impacto": "cliente não consegue pagar",
                "fluxo": "Checkout", "tela": "mobile" }] }
```

`publico`: `gestor | cliente | tecnico`; `veredito`: `liberar | liberar com ressalvas | nao liberar`; `achados` pode
ser vazio. Para gestor e cliente, sem jargão (nada de seletor, status HTTP, console).

**Comando:** `qa.mjs relatorio --pasta <p> --formato md,html,pdf,slides [--logo <imagem>]`. Lê `resumo.json` e
`resultado.json` e grava `relatorio-<publico>.md`, `.html` (autocontido: prints e logo em base64), `.pdf` (A4, do
HTML, pelo `page.pdf` com o Chrome headless) e `relatorio-<publico>-slides.md` (Marp: capa, veredito, um slide por
achado, próximo passo). `--formato` é obrigatório (o agente passa o que o usuário escolheu). Conteúdo: topo com veredito, recomendação e "X de Y fluxos ok" por tela; achados com o print
da falha do fluxo citado (casa `fluxo` e `tela` com o `resultado.json`; sem `tela`, a primeira tela que falhou;
sem print, sem imagem); o que foi testado (✓/✗ por fluxo e tela); só no `tecnico`, console, rede e estouros.

**Arquivos:** `scripts/resumo.mjs` (novo: validar e montar md, html e slides); `qa.mjs` ganha o comando e o PDF.
`relatorio.html` e `resultado.json` continuam saindo em toda rodada [usuário].

**Limpeza** (cada coisa num lugar só):

| Duplicação | Fica em |
|---|---|
| lista e validação das telas (`fluxos.mjs` e `qa.mjs`) | `TELAS_VALIDAS` e `problemaDeTela(valor)` em `fluxos.mjs` (devolve `use desktop, mobile ou ambas (veio X)`); o YAML prefixa `tela:`, o `qa.mjs` prefixa `--tela:` |
| primeira linha do erro (`limpar` e `split('\n')[0]`) | `limpar` sai de `executor.mjs` para `deps.mjs`; `fluxos.mjs`, `executor.mjs` e `qa.mjs` importam de lá |
| `1.65.2` escrito no comando do codegen (`login.mjs`) | `VERSOES.playwright` |
| larguras 1920 / 393 no SKILL.md (2 vezes) | código e `references/fluxos.md` |
| ordem do login no SKILL.md e na referência | SKILL.md; a referência fica com o formato |
| "fora do git" na seção 1 e na 4 | seção 1 |
| "Celular" na conversa e `mobile` no YAML | `mobile` nas opções, tabelas e no YAML [usuário]; a `description` mantém "celular" porque é como o usuário pede |

## Erro

`resumo.json` ausente ou inválido, formato ausente ou desconhecido, logo inexistente ou pasta sem `resultado.json`: sai com 2 e
lista o problema. Chrome que não abre para o PDF: sai com 2; os outros formatos pedidos já ficaram gravados.

## Testes

`node --test`: resumo inválido (cada campo) sai com 2; gestor sem console e técnico com; o PDF começa com `%PDF`; os
slides começam com o cabeçalho do Marp; o HTML não tem `src` relativo (prints e logo em `data:`); achado sem fluxo
não quebra. Os 35 testes atuais continuam verdes: a limpeza não muda comportamento nem mensagem.

## Não-objetivos

Converter slides em PDF ou PPTX; enviar o relatório; modelo visual configurável; relatório de várias rodadas juntas.

## Restrição de simplicidade

Sem dependência nova: Markdown, HTML e slides são texto montado pelo script; o PDF usa o Playwright do cache.

## Appetite

Meio dia; tamanho M (duas entregas pequenas).

## Decisões

- **Resumo escrito pelo agente, formatos pelo script** [usuário: abordagem A]. Descartados: Markdown livre convertido
  (parser novo, visual variável) e modelo automático (sem recomendação nem diagnóstico).
- **Relatório técnico continua sempre** [usuário]; o novo é a mais, na mesma pasta, e fica fora do git como ela.
- **`mobile`** e não `celular` [usuário]: o YAML publicado não muda.
- **Logomarca e slides entram** [usuário], como no Briefing da sw-brainstorming.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Sem dependência nova | `VERSOES` em `deps.mjs` continua com `playwright` e `yaml` |
| HTML autocontido | teste: nenhum `src="` que não comece com `data:` |
| Uma lista de telas | `grep -c "'desktop', 'mobile', 'ambas'" scripts/*.mjs` soma 1 |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| `page.pdf` funciona com `channel: 'chrome'` (Chrome do sistema) em headless | sem PDF | spike: task 1 gera um PDF de uma página simples |
| Prints em base64 deixam o PDF de tamanho aceitável | PDF pesado para enviar | teste com 4 prints mede o arquivo (< 5 MB) |

## Decisões da execução

- Spike: `page.pdf` com o Chrome do sistema funcionou; 4 prints 1920x1080 deram 0,02 MB e o fundo colorido saiu.
- O HTML só é montado quando o formato pede (`html` ou `pdf`); print que não existe mais sai sem imagem.
- `validarResumo` aceita só as chaves próprias (`Object.hasOwn`); o SKILL.md cita `playwright@<versão>`.
- Correção da fatia 1: o nome do print tira o acento em vez de trocá-lo por hífen.
