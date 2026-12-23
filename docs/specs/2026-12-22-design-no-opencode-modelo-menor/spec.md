---
titulo: Design no opencode (modelo menor)
slug: 2026-12-22-design-no-opencode-modelo-menor
criado: 2026-12-22
estado: aprovado
mapa: 2026-12-22-editor-na-tela-do-mockup
fatia: 4
---

# Design no opencode (modelo menor)

Fatia 4 do mapa [Editor na tela do mockup](../2026-12-22-editor-na-tela-do-mockup/spec.md). Origem:
`~/ideas/2026-12-21-skill-de-design-para-modelo-que-nao-obedece.md`, ideia "Polish de bolso no opencode". Caminhos
`<skill>/` = `~/.claude/skills/sw-frontend-mockup-preview/` (a local, onde a fatia 1 está sendo feita).

## Objetivo e outcome

No opencode, o Inkling-2-Mini cria o mockup e melhora o design dele com técnicas de verdade, sem cara de IA, e só
leva ao código com o sim do dono. Hoje a skill de mockup (SKILL.md de 20 KB + ~68 KB de referências) é grande demais
para ele `[visto: ~/.claude/skills/sw-frontend-mockup-preview/SKILL.md:1]`. **Sucesso:** num projeto
do dono, pelo opencode: `/design` cria o mockup; ele melhora 1 parte pela janela e 1 pelo `/design` com print; as
duas passam no fiscal; o detector não acusa falha; o dono aprova a página de exemplos. `[usuário]`

## Peças

| Peça | O que faz |
|---|---|
| `<skill>/references/modelo-menor.md` (novo, ≤ 16 KB) | Roteiro curto em passos fixos. **Criar:** tokens do projeto + trava de identidade (resumo), 2–3 variações no harness, `detectar.py`, `checar.py`, `serve.py` em segundo plano. **Melhorar:** ouvir a tela, aplicar, `print.py`, `fiscal.py`, até 2 voltas |
| `<skill>/references/agente-design.md` (novo) | Prompt fixo do agente: designer sênior, as 11 técnicas (nome + 1 linha), os padrões de IA proibidos, o ciclo print → fiscal |
| `<skill>/scripts/print.py` (novo) | Foto da variação (desktop e moldura mobile) com o mesmo comando do passe de polimento `[visto: ~/.claude/skills/sw-frontend-mockup-preview/references/passe-de-polimento.md:19]`; imprime os caminhos dos PNG |
| `<skill>/scripts/fiscal.py` (novo) + modo `?fiscal=` no harness | Abre o mockup no Chrome headless; o harness mede a parte (`data-parte`) contra o critério da técnica e grava o resultado no DOM, como o `?checar=1` `[visto: ~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html:1937]`. Saída: aprovado, ou a lista do que falta |
| Critérios do fiscal na tabela `TECNICAS` | Campo novo `fiscal` por técnica na tabela que já existe `[visto: ~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html:1128]`: fonte única. Formato: lista de `{propriedade, regra}` (ex.: `padding`, múltiplo de 8) ou `"mudou"`; fechado na 1ª task do plano |
| `serve.py` grava `.mockup/url` | Hoje a URL só sai no stdout `[visto: ~/.claude/skills/sw-frontend-mockup-preview/scripts/serve.py:520]`. O `/design` de outra sessão usa o `.mockup/url` mais recente em `/tmp/mockup-preview/*/`; com mais de um respondendo, pergunta qual |
| Agente `design` e `/design` | No `~/.config/opencode`: agente `inkling-2-mini#xhigh` com `system` apontando para `agente-design.md`; comando que abre esse agente e manda ler **só** o `modelo-menor.md` `[doc: https://opencode.ai/docs/commands · v2 · 2026-12-22]` |
| Página de exemplos | Antes e depois das 11 técnicas numa tela de amostra, gerada pelo motor da tela (5) e pelo agente (6), em `referencias/exemplos/` deste dossiê |

## Fluxo

1. `/design <tela>` → variações → detector e `checar.py` → URL.
2. Não ficou legal: o dono clica na parte e escolhe o incômodo (fatia 1): 5 a tela faz; 6 e Redesenhar chegam ao
   agente pelo `esperar.py`. Ou `/design` de novo: o agente lê o print e sugere 3 problemas com o nome da técnica.
   Se a sugestão for uma das 5 da tela, ele **manda o dono para a janela** em vez de aplicar. `[usuário]`
3. Agente aplica no mockup e diz "pronto" → `fiscal.py`. Reprovou: corrige com a lista; 2 reprovações → para,
   mantém a tentativa (o Desfazer do lote já existe) e mostra o que o fiscal acusa. `[usuário]`
4. Dono aprova → passo 7 da skill (código real, com sim).

**Fiscal por técnica:** medida exata nas 8 mensuráveis (ex.: espaços múltiplos de 8; cores só dos tokens; animação
150–200 ms com `prefers-reduced-motion`); em assinatura, hierarquia e destilar, só "a parte mudou", o resto é aviso.
Nunca julga beleza. `[usuário]`

## Erros

Técnica sem efeito na parte: "nada para mudar aqui" e outra sugestão. Preview fora (`esperar.py` sai 2): subir o
`serve.py`. Sem Chrome: `print.py` e `fiscal.py` avisam e seguem sem prova, como o `checar.py`. Print não chega como
imagem ao modelo: plano B, sugerir pelos achados do detector e pelas medidas do fiscal.

## Testes

pytest de estrutura no padrão da skill: `modelo-menor.md` ≤ 16 KB e só cita scripts que existem; as 11 técnicas de
`agente-design.md` batem com `TECNICAS`; `fiscal.py` aprova um HTML com a técnica aplicada e reprova um sem;
`serve.py` grava `.mockup/url`. O teste do `fiscal.py` pula sem Chrome, como o `test_checar.py`.

## Não-objetivos

Mudar o fluxo completo da skill no Claude Code; trocar de modelo; editar código sem o sim; o fiscal julgar beleza;
escrever as receitas da polish (a fatia 3 aposenta a polish); usar o Playwright MCP (a skill já proíbe
`[visto: ~/.claude/skills/sw-frontend-mockup-preview/SKILL.md:252]`).

**Simplicidade:** nenhum script novo além de `print.py` e `fiscal.py`; nada instalado. **Appetite:** 1 a 2 dias de
agente. **MVP:** validar que o Inkling cria e melhora com prova; polimento de texto depois.

## Decisões

| Contexto | Decisão | Descartadas | Consequência |
|---|---|---|---|
| 88 KB de instruções derrubam o Inkling | Modo curto **dentro** da skill de mockup | Skill separada; tudo no prompt do opencode | Regras num lugar só; o curto acompanha a fatia 1 |
| Fatia 1: "a tabela vive só na tela" `[visto: docs/specs/2026-12-22-janela-de-incomodos-com-doses/spec.md:183]` | Critérios do fiscal na `TECNICAS` | 10 receitas da polish | Some a dependência das receitas |
| Modelo fraco se diz pronto sem aplicar | Fiscal a cada "pronto", até 2 voltas | Só no fim; sem fiscal | Ciclo mais longo, mas com prova |
| Mapa anterior deixou foto e detector fora | Esta fatia usa os dois `[usuário]` | Manter fora | Vale só aqui |

## Restrições verificáveis

- `agente-design.md` (o prompt fixo, sempre carregado) ≤ 8 KB (~2 mil tokens, dentro dos ~5 mil do mapa) (teste); `modelo-menor.md`, lido sob demanda, ≤ 16 KB (teste).
- Nenhuma técnica nomeada em `agente-design.md` fora de `TECNICAS` (teste).
- `fiscal.py` e `print.py` só com Python stdlib (teste de imports).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O Inkling cria um mockup no formato do harness só com o `modelo-menor.md` | O modo curto não serve; refazer o roteiro | Spike: pedir 1 tela no opencode e rodar `detectar.py` e `checar.py` |
| O PNG lido no opencode chega como imagem ao vLLM (`input: image` declarado `[visto: ~/.config/opencode/opencode.jsonc:73]`) | O "sugere 3 problemas pelo print" cai no plano B | Spike: pedir ao agente que descreva um print conhecido |
| `system: "{file:…}"` funciona no agente do opencode | Prompt precisa ir inline no config | Spike: `opencode debug agents` mostra o texto |
| Uma volta com raciocínio 0,99 cabe em ~2 min | Ciclo lento demais; usar 0,99 só na crítica | Medir no spike |

## Rollout

Local: o agente e o comando entram no opencode do dono com backup do `opencode.jsonc`; desfazer = restaurar o backup.
A skill sobe de versão no plugin como as fatias anteriores.
