---
titulo: Editor na tela do mockup
slug: 2026-12-22-editor-na-tela-do-mockup
criado: 2026-12-22
estado: aprovado
tipo: mapa
---

# Mapa — Editor na tela do mockup

**Objetivo geral:** dar a quem não é técnico um editor dentro do preview da sw-frontend-mockup-preview. A pessoa clica na parte que incomoda, escolhe o incômodo numa janela em linguagem simples, vê a técnica em doses no lugar e escolhe, sem escrever pedido no terminal e sem o modelo mexer no que não foi pedido. O que a tela consegue fazer sozinha ela faz; o agente entra só para refazer e para gerar variações. Substitui a sw-frontend-polish como skill separada. Origem: exploração de ideias de 2026-12-22 e o mapa [2026-12-21-skill-de-tecnicas-de-design-com-fiscal](../2026-12-21-skill-de-tecnicas-de-design-com-fiscal/spec.md).

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Janela do editor | Clicar numa parte (ou na tela toda) e abrir a janela com dois blocos. Redesenhar: o agente devolve 1, 3 ou 5 versões, listadas na aba "Partes" do painel, com troca no lugar e "Usar esta". Incômodos: 5 a tela resolve na hora em Leve, Média e Forte, sem o modelo; 6 viram pedido ao agente com o nome da técnica | nada | concluido | [2026-12-22-janela-de-incomodos-com-doses](../2026-12-22-janela-de-incomodos-com-doses/spec.md) | |
| 2 | Mover e ajuste fino | Subir ou descer uma parte e dar um pouco mais ou menos de espaço e tamanho, na hora, sem o modelo | 1 | a fazer | | |
| 3 | Aposentar a polish | O cardápio mora só na de mockup; a skill separada e a ligação "veio da polish" saem | 1 | concluído | | feita sem dossiê em 2026-12-23: a ligação saiu na 0.12.0 da de mockup e a skill local foi apagada |
| 4 | Design no opencode (modelo menor) | Agente `design` especialista no opencode (raciocínio 0,99) e comando `/design`: com o mockup aberto e feio, tira print por script, sugere 3 problemas com o nome da técnica ou recebe o incômodo pelo menu, aplica no mockup aberto (live-reload) e só leva ao código com o sim; roda o detector de cara de IA e confere o CSS calculado da receita. Versão curta (< ~5 mil tokens) para o Inkling-2-Mini | 1 | aprovado | [2026-12-22-design-no-opencode-modelo-menor](../2026-12-22-design-no-opencode-modelo-menor/spec.md) | usa o print da tela para o modelo, que o mapa anterior deixou de fora (decisão do dono de 2026-12-22) |

## Decisões que valem para todas as fatias

- Mudança simples de uma parte (espaço, tamanho, cor, borda, mover) é feita pela própria tela, na hora, sem o modelo. Só "refazer" e "gerar variações" vão para o agente. `[usuário]`
- Toda mudança feita na tela fica registrada para o agente saber o que mudou. `[usuário]`
- Dois níveis: as abas do topo são as variações da tela inteira; as variações de uma parte vivem dentro da aba ativa e trocam no lugar, com o resto parado. `[usuário]`
- Várias partes pendentes aparecem numa lista no painel lateral, não em botões por cima do desenho. `[usuário]`
- A janela mostra as opções pelo incômodo, em frase de leigo, com o nome da técnica e o que ela faz. `[usuário]`
- Quantidade de variações: 1, 3 ou 5, com 3 recomendado. `[usuário]`
- Só texto (HTML, CSS, JS, Python stdlib), sem dependência nova e sem foto. `[usuário]`

## Fora do mapa

- Editor completo de arrastar e redimensionar à mão livre.
- Editar o código real do projeto pela tela: o editor mexe no mockup; o código continua no passo 7 da skill, com o sim.
- Fiscal e estilos inteiros (fatias 2 e 3 do mapa anterior).

## Revisões do spec

- **2026-12-22** — fatias 1 (incômodos) e 2 (variações pelo agente) juntadas numa só, a pedido do dono: ele quer os dois blocos da janela de uma vez. O bloco de redesenhar (outro arranjo, outro estilo) entrou a pedido dele. O mapa fica com 3 fatias.
- **2026-12-22** — fatia 4 nova, 'Design no opencode (modelo menor)', a pedido do dono; origem: ~/ideas/2026-12-21-skill-de-design-para-modelo-que-nao-obedece.md, ideia 'Polish de bolso no opencode'. Diferente das outras fatias, manda o print da tela ao modelo.
- **2026-12-23** — fatia 3 concluída sem dossiê próprio, a pedido do dono: os restos da polish saíram da sw-frontend-mockup-preview na 0.12.0 e a skill local sw-frontend-polish (nunca publicada) foi apagada.
