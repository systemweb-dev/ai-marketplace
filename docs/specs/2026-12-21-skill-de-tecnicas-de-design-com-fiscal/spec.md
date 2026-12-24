---
titulo: Skill de técnicas de design com fiscal
slug: 2026-12-21-skill-de-tecnicas-de-design-com-fiscal
criado: 2026-12-21
estado: concluido
tipo: mapa
---

# Mapa — Skill de técnicas de design com fiscal

**Objetivo geral:** fazer um modelo de IA mais fraco aplicar técnicas de design de verdade. Hoje ele entrega sempre a mesma cara genérica e diz que aplicou o estilo sem aplicar, e o dono não sabe o nome das técnicas para pedir. A skill traduz o incômodo dito em português simples para a técnica com nome, explica o termo em linguagem simples e aciona a sw-frontend-mockup-preview, que desenha a tela com a técnica em 3 doses e aplica com o sim do dono.

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Cardápio de técnicas | O dono escolhe o incômodo num menu; a skill traduz para a técnica com nome, explica em 3 linhas e aciona a de mockup, que desenha 3 doses da técnica e aplica no código com o sim | nada | concluido | [2026-12-21-cardapio-de-tecnicas-de-design](../2026-12-21-cardapio-de-tecnicas-de-design/spec.md) | |
| 2 | Fiscal | Script que confere se a receita está na tela e se a tela mudou de verdade, e devolve a lista do que falta; regras de beleza só como aviso | 1 | a fazer | | em espera desde 2026-12-22: a fatia 1 tirou a medição por comando; decidir depois de o dono usar a skill |
| 3 | Estilos inteiros e padrão do projeto | Receitas completas dos estilos curtidos na galeria, e receitas escritas com os tokens do projeto quando ele já tem padrão | 1, 2 | a fazer | | |

## Decisões que valem para todas as fatias

- Skill nova e curta, com prefixo `sw-`; SKILL.md de até ~100 linhas e passos fixos, porque modelo fraco se perde em skill longa. `[usuário]`
- O centro é um cardápio de técnicas: incômodo em português simples, técnica com nome, receita exata com CSS. `[usuário]`
- A skill leva só texto (HTML, CSS, Markdown, Python stdlib). Nenhuma foto. `[usuário]`
- As receitas saem do que o dono aprovou na galeria de gosto; as telas originais ficam fora do repositório. `[usuário]`
- O dono julga vendo: a polish é ajudante e sempre aciona a sw-frontend-mockup-preview, que desenha, mostra e aplica; nada do projeto muda antes do sim. `[usuário]`
- O fiscal não julga beleza: reprova só por desobediência; respiro, destaque e contraste entram como aviso. `[usuário]`
- Toda escolha do dono é por menu (`AskUserQuestion`). `[usuário]`
- Não serve sozinha: depende da sw-frontend-mockup-preview instalada (decisão de 2026-12-22, troca a anterior). `[usuário]`

## Fora do mapa

- Detector de cara de IA (a Impeccable já faz).
- Mandar foto da tela ao modelo.
- Biblioteca de blocos de terceiros (shadcn e parecidas).
- Comandos em inglês ou dezenas de referências em prosa, no molde das skills do mercado.

## Revisões do spec

- **2026-12-22** — o mapa 2026-12-22-editor-na-tela-do-mockup ganhou a fatia 4 (design no opencode), que usa print da tela e o detector de cara de IA, dois itens que este mapa deixou fora; vale para aquela fatia, não muda este mapa.
- **2026-12-23** — mapa encerrado: substituído pelo mapa 2026-12-22-editor-na-tela-do-mockup; a skill sw-frontend-polish foi apagada.
