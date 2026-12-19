---
titulo: sw-study-buddy figura passo a passo
slug: 2026-12-19-sw-study-buddy-figura-passo-a-passo
criado: 2026-12-19
estado: concluido
mapa: 2026-12-18-sw-study-buddy-figuras-ricas-e-variadas
fatia: 4
---

# sw-study-buddy figura passo a passo

> Fatia 4 do mapa [2026-12-18-sw-study-buddy-figuras-ricas-e-variadas](../2026-12-18-sw-study-buddy-figuras-ricas-e-variadas/spec.md).

## Objetivo & outcome

O dono reclamou que a figura é "parada, sem interação" [usuário]. Outcome: toda figura de `data-figura` (e a cena
livre que o agente marcar) ganha um botão "▶ passo a passo" que percorre a figura em ordem, com uma frase por passo;
na impressão, no PDF e sem JS ela continua completa.

## Arquitetura

**Marcação no build.** Cada renderizador embrulha os elementos de um passo em `<g data-passo="N">` (N a partir de 1)
e a `<figure>` ganha `data-passos='[…]'` com as frases (JSON escapado). Renderizadores: `_fluxo`, `_memoria`,
`_camadas` [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/figura.py:179] e os seis de
`scripts/formatos.py`; `_figura` monta o atributo [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/figura.py:259].

| Tipo | Um passo | Frase de reserva |
|---|---|---|
| fluxo, camadas, linha-do-tempo | cada cartão, com número, nota, pílula e a seta que chega nele | `rótulo — sub` (ou só o rótulo) |
| memoria | cada variável com a sua seta; valores sempre visíveis | `a aponta para obj1` |
| sequencia | cada mensagem; atores e linhas de vida sempre visíveis | o rótulo da mensagem |
| ciclo | cada cartão com a seta que sai dele; centro sempre visível | `rótulo — sub` |
| pilha | cada item na ordem em que entrou (pilha: de baixo para cima; fila: da frente para trás) | `push: rótulo` / `entra: rótulo` |
| comparacao | cada coluna; a seta vai com a segunda | o título da coluna |
| arvore | cada nó na ordem de cima para baixo, com o seu galho | `rótulo — sub` |

**Frases** [usuário]: campo opcional `"passos": ["…", …]` no JSON; o que faltar usa a reserva.

**Cena livre** [usuário]: o agente marca elementos com `data-passo="N"` e a figure com `data-passos='[…]'`;
`scripts/cena.py` [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/cena.py:180] confere e copia o
atributo para a figure montada. Sem marcação, a cena fica parada.

**Na página** [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/theme.py:187]: `theme.JS` acha
`.fig[data-passos]` e põe embaixo a barra `▶ passo a passo`; ativa, ela vira `◀ 2/5 ▶ ✕` com a frase num
`aria-live="polite"`. Passo atual destacado, futuro com opacidade 0,15, passado normal [usuário: abordagem A]; setas
do teclado com a figura em foco. `theme.BLOCKS` [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/theme.py:76]
ganha o CSS da barra, `@media print` (barra some, tudo opaco) e o corte de transição em `prefers-reduced-motion`.

## Erro

`passos` que não é lista de textos: aviso e reserva em todos. Tamanho diferente do número de passos: aviso, o excedente
é ignorado e o que falta usa a reserva. Cena com `data-passo` fora de 1..N contíguo, ou sem `data-passos` do mesmo
tamanho: aviso e a cena entra parada (sem `data-passos`).

## Testes

- `tests/test_passos.py`: por tipo, quantidade de `data-passo` e o conteúdo de cada um (o cartão certo, a seta certa);
  frases de reserva; `passos` do agente; avisos de tamanho e de tipo; cena marcada e mal marcada.
- Página: o CSS de impressão e o JS existem no HTML gerado.
- Chrome sem janela (pulado sem Chrome): abre uma figura, clica ▶, avança, confere a opacidade do futuro, o contador e
  a frase; ✕ volta tudo opaco.
- Os testes das fatias 1–3 continuam verdes.

## Não-objetivos

Autoplay, som, vídeo, traço sendo desenhado, passo a passo dentro do flashcard/ficha (só nas páginas de tópico se o JS
já estiver lá; a ficha herda a figura completa).

## Restrição de simplicidade

Python stdlib e JS sem biblioteca, inline em `theme.JS`; nenhum arquivo de asset novo.

## Appetite

Um dia; tamanho M.

## Decisões

- **Agente escreve a frase, com reserva** [usuário], em vez de só automática (repete o cartão) ou só escrita (figura
  sem `passos` ficaria parada).
- **Cena anima se o agente marcar** [usuário], em vez de nunca animar.
- **Esmaecer o futuro** [usuário], entre esconder o futuro (figura com buracos) e holofote (passado e futuro iguais).
- **Começa completa**: o passo a passo é opcional, então impressão, PDF e quem não usa o botão veem a figura inteira.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Na impressão a figura sai completa e sem barra | teste do CSS `@media print` e foto com `--print-to-pdf` |
| Cada tipo tem tantos passos quanto itens da sua regra | teste por tipo em `tests/test_passos.py` |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| Embrulhar elementos em `<g data-passo>` não muda a geometria nem quebra os testes das fatias 1–3 | regressão visual | suíte inteira verde e foto antes/depois |
| Opacidade num `<g>` com sombra (`filter`) funciona igual no claro e no escuro | passo futuro ainda forte no escuro | foto do passo 2 nos dois temas |

## Decisões da execução

- **Marcação com frase junto**: `figura._passo(n, frase, svg)` escreve `<g data-passo data-frase>`; o `_figura` recolhe as frases, aplica `passos` e tira o `data-frase`. Os renderizadores não mudaram de assinatura.
- **A ficha também ganha o ▶**: ela carrega o mesmo `theme.JS`; o player funciona igual e foi mantido.
- **Foco do teclado**: ao esconder ou desativar o botão clicado, o foco vai para o próximo controle ou para a figura, para as setas seguirem valendo.
- **Cena**: `data-passo` vale em qualquer elemento (não só `<g>`); marcação que não fecha avisa e a cena fica parada.
