---
titulo: sw-study-buddy formatos novos de figura
slug: 2026-12-18-sw-study-buddy-formatos-novos-de-figura
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-study-buddy-figuras-ricas-e-variadas
fatia: 3
---

# sw-study-buddy formatos novos de figura

> Fatia 3 do mapa [2026-12-18-sw-study-buddy-figuras-ricas-e-variadas](../2026-12-18-sw-study-buddy-figuras-ricas-e-variadas/spec.md).

## Objetivo & outcome

A página de estudo só tem três formatos de figura (fluxo, memória, camadas) [visto:
plugins/sw-study-buddy/skills/sw-study-buddy/scripts/figura.py:250], e o dono reclamou de formatos repetidos
[usuário]. Outcome: seis tipos novos no `data-figura`, todos no estilo A e legíveis no celular, para o agente
escolher o desenho que o conceito pede.

## Arquitetura

Módulo novo `scripts/formatos.py` com um renderizador por tipo, usando as peças da fatia 1 (`_no`, `_cartao`,
`_icone`, `_seta`, `_texto`, `_svg`, tokens de papel) [visto:
plugins/sw-study-buddy/skills/sw-study-buddy/scripts/figura.py:152]. `figura.RENDER` passa a incluir os seis; os
ids de `<defs>` continuam numerados por `_figura` [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/figura.py:253].
Tudo cresce na vertical [usuário: abordagem A]; largura até 400 (revisão de 2026-12-19).

| Tipo | Entrada | Desenho | Limites |
|---|---|---|---|
| `linha-do-tempo` | `itens:[{quando, rotulo, sub?, icone?, papel?}]` | trilho vertical, `quando` numa pílula à esquerda, cartão à direita | 2–8 itens; `quando` até 10 caracteres |
| `comparacao` | `colunas:[{titulo, papel?, itens:[…]}]` | colunas de cartões com título na cor do papel; com 2 colunas, seta `→` entre elas | 2 colunas, 1–6 itens cada (3 ou mais: bloco "Comparação lado-a-lado" do blocos.md) |
| `arvore` | `raiz:{rotulo, filhos?:[…]}` (filho texto ou objeto) | recuo por nível, conectores em "L" | até 3 níveis abaixo da raiz, 12 nós |
| `ciclo` | `itens:[…]`, `centro?` | pista de duas colunas: a direita desce, a esquerda sobe, setas no sentido horário pelos vãos, `centro` no meio | 3–6 itens |
| `pilha` | `modo: "pilha"\|"fila"`, `itens:[…]` (o primeiro é o topo / a frente) | cartões empilhados; pilha marca `push/pop` no topo; fila marca `sai` em cima e `entra` embaixo | 1–7 itens |
| `sequencia` | `atores:[…]`, `mensagens:[{de, para, rotulo, volta?}]` (índices) | atores no topo com linha de vida tracejada; mensagens numeradas descendo; `volta` tracejada | 2–3 atores, 1–8 mensagens; `de ≠ para`; o rótulo usa a linha inteira |

Antes/depois é `comparacao` com 2 colunas [usuário]. Item de qualquer tipo aceita o que o `_no` aceita.

## Erro

Tipo, quantidade fora do limite, índice de ator inexistente, `de == para`, árvore funda demais ou `modo` desconhecido:
`ValueError` com o motivo, que `_figura` já transforma em `fig-erro` e aviso no terminal. Texto longo corta com …
e avisa, como na fatia 1.

## Testes

Em `tests/test_formatos.py`, para cada tipo com dados no máximo do limite e textos longos: todo texto cabe no seu
cartão ou faixa (`_textos_cabem` da fatia 1), cartões não se sobrepõem, largura ≤ 560, nenhuma cor literal. Um teste
por limite estourado, com a mensagem. Duas figuras novas na mesma página com ids únicos. Foto clara e escura de
todos no fim (conferência visual, fora da suíte).

## Não-objetivos

Animação (fatia 4), tipo próprio de antes/depois, checagem no Chrome (o layout é calculado e testado), layout
horizontal, mais de 3 atores, comparação de 3 colunas.

## Restrição de simplicidade

Python stdlib; um módulo novo; nenhuma peça visual nova fora do que a fatia 1 já tem, salvo a pílula de data e a
linha de vida.

## Appetite

Um dia; tamanho M.

## Decisões

- **Seis tipos, antes/depois dentro de comparação** [usuário], entre os 7 do mapa (descartado: um tipo a mais que
  repete a comparação) e só 4 (descartado: árvore e ciclo aparecem muito em estudo).
- **Tudo na vertical** [usuário], em vez de formas clássicas na horizontal (encolhem ou rolam no celular) ou dois
  layouts por tamanho (o dobro para manter). Consequência: a árvore é recuada, como uma árvore de arquivos.
- **Módulo `formatos.py`**, para o `figura.py` não passar de 600 linhas.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Nenhuma figura nova passa de 400 de largura | teste com dados no máximo de cada tipo |
| Nenhum texto sai do cartão | `_textos_cabem` em cada tipo |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| Sequência com 4 atores cabe em 560 com rótulos legíveis | rótulos cortados demais | primeira task: render com 4 atores e rótulos de 20 caracteres, foto no celular |
| Ciclo com 6 cartões em pista cabe em 560 com as setas nos vãos | cartões encostando ou seta escondida | teste de sobreposição com 6 itens longos e foto |

## Revisões do spec

- **2026-12-18** — ciclo vira pista de duas colunas em vez de anel: 6 cartões de ~200 num anel que cabe em 560 se sobrepõem ou escondem as setas atrás dos cartões (conta feita ao planejar).
- **2026-12-19** — limite de 400 em vez de 560 (suposição derrubada na Task 1: a sequência em 560 vira letra de ~6 px no celular; as figuras da fatia 1 têm ~400). Sequência até 3 atores, com o rótulo da mensagem na linha inteira; comparação só com 2 colunas; cartão estreito perde o ícone. [usuário]

## Decisões da execução

- **Limite de 400** para os formatos novos [usuário]: 12 px × 300/400 = 9 px no celular, a mesma régua da cena (fatia 2). Sequência até 3 atores, com o rótulo da mensagem na linha inteira; comparação só com 2 colunas (3 ou mais vão para o bloco "Comparação lado-a-lado").
- **Texto medido pelo cartão**: os formatos novos recebem o nó sem corte (`_no(..., cortar=False)`) e `_encaixar` quebra o rótulo em até 2 linhas pela largura real, corta o resto com … e avisa uma vez por item, citando o texto inteiro.
- **Ícone sai só quando cortaria o texto** (e sem ele cabe, ou sobram menos de 110 px), com aviso "ícone omitido".
- **Ciclo como pista** de duas colunas, com `centro` de até ~10 caracteres (vão de 104 no máximo).
- **Campos simples validados** com o nome do campo; `None`, bool, lista e objeto onde se espera texto são recusados.
