---
titulo: sw-study-buddy figuras ricas e variadas
slug: 2026-12-18-sw-study-buddy-figuras-ricas-e-variadas
criado: 2026-12-18
estado: concluido
tipo: mapa
---

# Mapa — sw-study-buddy figuras ricas e variadas

**Objetivo geral:** as figuras das páginas de estudo deixam de ser uma caixa cinza por página: mais figuras, formatos variados, visual de ilustração de livro bom e passo a passo animado, sem biblioteca externa [usuário].

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Visual novo | os 3 tipos atuais com ícones, cor por papel, anotações e destaque; regra muda de "máx. 2" para "uma por conceito que pede" | — | concluido | [2026-12-18-sw-study-buddy-figuras-com-visual-novo](../2026-12-18-sw-study-buddy-figuras-com-visual-novo/spec.md) | |
| 2 | Ilustração livre | o agente desenha uma cena no estilo A quando o conceito pede (ex.: event loop como restaurante); um script renderiza sem janela e recusa texto sobreposto ou fora da borda | 1 | concluido | [2026-12-18-sw-study-buddy-ilustracao-livre-com-checagem](../2026-12-18-sw-study-buddy-ilustracao-livre-com-checagem/spec.md) | |
| 3 | Formatos novos | linha do tempo, antes/depois, comparação, árvore, ciclo, pilha/fila, sequência entre atores | 1 | concluido | [2026-12-18-sw-study-buddy-formatos-novos-de-figura](../2026-12-18-sw-study-buddy-formatos-novos-de-figura/spec.md) | |
| 4 | Figura que se mexe | botão ▶ passo a passo com frase por passo; impressão/PDF mostram a figura completa | 1, 3 | concluido | [2026-12-19-sw-study-buddy-figura-passo-a-passo](../2026-12-19-sw-study-buddy-figura-passo-a-passo/spec.md) | |

## Decisões que valem para todas as fatias

- Sem biblioteca externa (Mermaid, D3): o build gera o SVG com Python stdlib [usuário, dossiê 2026-12-18-sw-study-buddy-figuras-ilustrativas].
- Cores só por tokens do tema: a figura segue claro e escuro.
- **Direção visual A, "livro ilustrado"** [usuário, amostras de 2026-12-18]: cartão com ícone, número do passo, cor por papel (entrada, processo, saída, dado) e nota curta ao lado. Descartadas: B esboço de quadro (cansa com várias figuras, depende de fonte manuscrita) e C metáfora como padrão (a metáfora pode entrar como texto de apoio).
- **Toda figura nova usa as peças da fatia 1** de `scripts/figura.py`: `_no` (item texto ou objeto), `_cartao`, `_icone`, `_seta` e os tokens de papel; texto longo corta com … e a figura cabe em 560 de largura; ids de `<defs>` saem numerados por `_figura`.
- **Imagem de referência feita pela IA = ilustração vetorial desenhada pelo agente, com checagem automática** [usuário]. Imagem raster de serviço externo fica fora.
- **Cena livre** (fatia 2): `<figure data-cena data-legenda>` com o `<svg>` e o kit de `scripts/cena.py`; o build confere no
  Chrome sem janela e recusa sobreposição, texto fora da caixa, saída da borda e letra < 9 px no celular. A fatia 4
  (animação) precisa decidir se a cena também ganha ▶ passo a passo.
- **Largura até 400** (fatia 3): a figura nova cabe em 400, para a letra de 12 ficar em 9 px no celular; `formatos._encaixar` mede o cartão, quebra em 2 linhas e corta com aviso. A fatia 4 (▶ passo a passo) anima os nove tipos de `data-figura`.
- **Passo a passo** (fatia 4): figura nova marca cada passo com `figura._passo(n, frase, svg)`; o player está em `theme.JS` e a impressão mostra tudo.

## Fora do mapa

- Imagem gerada por IA (raster) e imagens baixadas da web: custo, licença e nada offline.

## Revisões do spec

- **2026-12-18** — fatias reordenadas: ilustração livre com checagem subiu para a 2 (pedido do dono: imagens de referência feitas pela IA); formatos novos vira a 3 e a animação, a 4.
- **2026-12-19** — fora do mapa, pedido do dono: tabela do conteúdo ganha estilo (cartão, vira blocos no celular via data-label do scripts/tabela.py) e bloco novo 'macete' em cartões com selo da letra (0.10.0).
