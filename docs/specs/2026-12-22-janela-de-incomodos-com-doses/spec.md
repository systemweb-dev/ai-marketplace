---
titulo: Janela do editor
slug: 2026-12-22-janela-de-incomodos-com-doses
criado: 2026-12-22
estado: concluido
mapa: 2026-12-22-editor-na-tela-do-mockup
fatia: 1
---

# Janela do editor

Fatia 1 do mapa [Editor na tela do mockup](../2026-12-22-editor-na-tela-do-mockup/spec.md). Os caminhos abaixo são da
skill `sw-frontend-mockup-preview`, em `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/`
(a cópia publicada). O trabalho é feito na skill local; ela é igual à publicada nos arquivos citados com `[visto:]`
e difere só no `SKILL.md`, em `tests/test_skill_md.py` e em `references/vindo-da-polish.md`, que vieram da polish.

## Objetivo e outcome

Quem não é técnico corrige ou redesenha uma parte do mockup clicando nela, sem escrever pedido no terminal e sem o
modelo mexer no resto. **Sucesso:** num mockup do dono, corrigir uma parte e redesenhar outra sem digitar, e o diff
do `index.html` mostra mudança só nessas duas partes e no bloco de correções. `[usuário]`

## O que o usuário vê

- O botão **Comentar** passa a mostrar **Editar** (só o rótulo: o atalho K e o nome interno continuam). Clicar numa
  parte abre a **janela**, no lugar do balão de hoje `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:532]`. **Tela toda** troca o alvo
  para a variação inteira.
- Bloco **Redesenhar** (sempre o agente): **Mudar a disposição**, **Mudar o visual**, **Mudar os dois**; **Versões**
  1 · 3 · 5, com 3 marcado. `[usuário]`
- Bloco **Corrigir**: 11 incômodos em frase de leigo. `[usuário]`

  | Incômodo | Técnica | Quem faz |
  |---|---|---|
  | Tá apertado, colado | Respiro (whitespace) | tela, 3 doses |
  | Cheio de borda | Elevação por tom (tonal elevation) | tela, 3 doses |
  | Tá chapado | Sombra direcional (directional shadow) | tela, 3 doses |
  | Letras sem personalidade | Contraste tipográfico (type contrast) | tela, 3 doses |
  | Números bagunçados | Números tabulares (tabular figures) | tela, liga e desliga |
  | Tá desalinhado | Grid de 8px e proximidade | agente |
  | Tá carregado demais | Destilar | agente |
  | Tudo com o mesmo peso | Hierarquia visual | agente |
  | Tá sem cor, sem graça | Regra 60-30-10 | agente |
  | Falta um destaque | Elemento-assinatura | agente |
  | Tá parado, sem vida | Movimento deliberado | agente |

- Rodapé da janela: pedido livre e **Remover**, como hoje. O botão **Refazer** sai: Redesenhar o substitui (o
  servidor continua aceitando `refazer` de pedidos antigos).
- **Corrigir pela tela:** cartão com nome da técnica, o que é, por que melhora e **Leve · Média · Forte** trocando no
  lugar (abre na Média). **Usar esta** grava; **Voltar** desfaz a prévia. Técnica sem efeito na parte: "nada para
  mudar aqui", sem doses.
- **Corrigir pelo agente:** o mesmo cartão com **Pedir ao agente**; o pedido entra na fila da aba Notas e sai no
  **Aplicar tudo**.
- **Redesenhar:** pedido na mesma fila. Na volta, a aba nova **Partes** lista cada parte com os botões das versões
  e **Usar esta**; clicar na linha rola até a parte. A versão 1 é sempre a original, mesmo com Versões = 1 (original
  mais uma nova). `[suposição de produto: o dono pode trocar no gate]` Com **Tela toda**, o redesenho vira novas
  abas de variação no topo.
- A aba Partes lista também cada correção gravada, com **Desfazer** próprio e o aviso **perdeu o alvo**.
- Nome: o que a tela grava chama-se **correção** em todo lugar (rota, arquivo, bloco), para não confundir com a
  aba **Ajustes** dos knobs, que já existe.

## Por dentro

**Tela (`assets/harness.html`).** Janela; tabela única das 11 técnicas (nome, o que é, por que melhora, passos das 6
do agente, doses das 5 da tela); motor de doses; aba Partes.

- O motor lê o estilo computado da parte e dos filhos diretos e devolve, por dose, uma lista de regras
  `{sufixo, declaracoes}`. O sufixo é de uma lista fechada: vazio (a própria parte) ou ` > *` (todos os filhos
  diretos). Nenhuma regra usa seletor posicional.
- Casos sem base (`gap: normal`, padding 0, elemento inline) usam um piso fixo da escala de 8 px ou caem em "nada
  para mudar aqui".
- Regras gravadas não congelam o tema: cor relativa (`color-mix` com `currentColor`, sombra em `rgb(0 0 0 / x)`),
  nunca a cor computada. Espaço horizontal vem limitado (`min(32px, 8vw)`).
- `section.variation [data-parte][hidden] { display: none !important; }`, pelo mesmo motivo da regra que já existe
  para telas, gavetas e modais `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:379]`.
  Elemento com `data-tela`, `data-gaveta` ou `data-modal` não pode virar parte com versões.
- A versão em exibição de cada parte vem só de `.mockup/partes.json` (uma fonte; sem estado na URL). Aberto como
  arquivo, aparece a versão 1.

**Servidor (`scripts/serve.py`).**

- `GET /__correcoes`, `POST /__correcoes`, `POST /__correcoes/apagar`. Guarda em `.mockup/correcoes.json`
  `{id, variacao, tecnica, dose, alvo, regras}` e reescreve, a partir do JSON, um bloco no fim do `index.html`:

  ```html
  <style data-hz-correcoes>
  /* c3 · Respiro (média) · variação 2 */
  [data-hz="h2"] { padding: 24px min(32px, 8vw) !important; gap: 16px !important; }
  [data-hz="h2"] > * { border: none !important; }
  </style>
  ```
- **Carimbo.** `alvo` é o carimbo do elemento (`h2`), e toda regra começa por `[data-hz="<alvo>"]`. O seletor
  posicional de hoje `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:1087]`
  erra o alvo quando o agente insere versões irmãs, por isso não serve para regra que fica gravada. Como carimbar:
  - A tela manda: a variação, a tag em minúsculas, o **número de ordem** do elemento entre os de mesma tag **dentro
    daquela variação**, o **total** dessa tag na variação e as classes. Ela não conta nós da casca (classe iniciada
    por `hz-` ou `mk-`).
  - O servidor percorre o arquivo com `HTMLParser` (como já faz `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/scripts/detectar.py:440]`),
    conta as aberturas daquela tag dentro da `<section class="variation">` certa, incluindo tags autofechadas e
    ignorando o conteúdo de `<template>`, com a tag comparada em minúsculas.
  - Recusa com 409 se o total divergir ou se alguma classe do arquivo não estiver entre as da tela. Senão, insere
    ` data-hz="hN"` logo depois de `<tag` (atributos em várias linhas não importam).
  - Elemento que já tem `data-hz` reaproveita o carimbo: várias correções podem apontar para o mesmo. Apagar uma
    correção tira a regra; o atributo fica.
  - Leitura e gravação com `newline=''`, por arquivo temporário e troca.
- Lista fechada de propriedades (padding, margin, gap, border e variantes, background-color, box-shadow, font-size,
  font-weight, line-height, letter-spacing, font-variant-numeric) e de caracteres no valor; `{ } < > ;` e `/*`
  recusados. Fora disso, 400 e nada é gravado.
- `POST /__correcoes` responde 409 só enquanto um lote **entregue a um agente que está ouvindo** estiver em
  andamento (o agente está escrevendo no arquivo). Lote enviado sem ninguém ouvindo não bloqueia.
- **Reconciliar** é uma função só, chamada no `GET /__correcoes`, a cada `feito` e depois do Desfazer do lote
  `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/scripts/serve.py:259]`: correção cujo
  carimbo não está mais no arquivo fica marcada "perdeu o alvo" (não recarimba); o bloco é reescrito a partir do
  JSON; entrada de `partes.json` sem `data-parte` correspondente é removida.
- `GET/POST /__partes`: versão escolhida por parte em `.mockup/partes.json`.
- `/__comentarios` aceita `acao` `corrigir` (campos `tecnica`, `passos`) e `redesenhar` (campos `modo`:
  `disposicao`, `visual` ou `tudo`; `versoes`: 1, 3 ou 5). O limite de 10 caracteres de `acao` comporta os dois
  `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/scripts/serve.py:37]`.

**Detector (`scripts/detectar.py`).** Ignora o bloco `data-hz-correcoes`: é saída do motor, não escolha do desenho.

**Instrução do agente.**

- `references/editor-da-tela.md` (novo), apontado a partir de "Ouvir a tela" em `references/iterar.md`. O `SKILL.md`
  **não muda** e segue com 320 linhas; a linha da polish fica até a fatia 3. O arquivo novo não repete a frase
  "Por que importa:", reservada a `references/tecnicas-de-design.md` por `tests/test_sem_duplicacao.py`.
- `corrigir`: aplicar os passos que vêm no pedido, só dentro do `seletor`.
- `redesenhar` numa parte: manter a original com `data-parte="p<id>" data-versao="1"` e escrever as novas logo depois,
  com `data-versao` 2 em diante e `hidden`; sem `id` nem `data-abre` repetido entre versões. Na tela toda: novas
  `<section class="variation">`.
- Em qualquer pedido: não apagar o bloco `data-hz-correcoes` nem os atributos `data-hz` que já existem, e não
  copiar `data-hz` para elemento novo.
- `references/aplicar-e-fidelidade.md`: antes de levar ao código, ler `.mockup/partes.json`, remover as versões
  não escolhidas e levar junto as regras do bloco de correções.

## Erros

| Situação | Comportamento |
|---|---|
| Aberto como arquivo, sem `serve.py` | Editar desligado |
| Ninguém ouvindo | Corrigir pela tela funciona; pedidos ficam na fila |
| Agente ouvindo e aplicando um lote | Corrigir pela tela avisa "o agente está aplicando, tente em seguida" |
| Menos versões que o pedido | A aba Partes mostra as que vieram |
| O agente mexeu fora da parte | Desfazer do lote |
| Carimbo sumiu (o agente reescreveu a parte, ou o lote foi desfeito) | "perdeu o alvo" na aba Partes, com apagar |
| Carimbo recusado (contagem ou classes não batem) | "não consegui gravar aqui"; nada gravado |
| Propriedade ou valor recusado | Nada gravado; a tela avisa |

## Testes

Unit (servidor, `unittest`) e tela em Chrome headless, como os testes atuais; sem e2e com modelo.

- Servidor: gravar, listar e apagar correção; carimbo no elemento certo em cartões repetidos, tabela, SVG e com
  `<template>` no arquivo; recusa quando o total ou as classes não batem; recusa de propriedade, valor e sufixo;
  fora do bloco e do atributo `data-hz` o `index.html` fica byte a byte igual, inclusive com CRLF; 409 só com lote
  entregue; reconciliar depois do Desfazer do lote; novos pedidos.
- Tela: a janela abre no clique; cada técnica de 3 doses dá 3 resultados diferentes; a correção gravada no claro
  mantém contraste de texto de pelo menos 4,5 no escuro; `[data-parte][hidden]` vence um `display` do mockup; a aba
  Partes troca a versão, grava e sobrevive a uma recarga; gaveta aberta não atrapalha o carimbo.

## Não-objetivos

- Mover e ajuste fino de "um pouco mais" (fatia 2). Apagar a `sw-frontend-polish` e
  `references/vindo-da-polish.md` (fatia 3).
- Arrastar com o mouse, editar texto na tela, mexer no código real pela tela.
- Regra de dose em neto ou em filho específico. Recarimbar sozinho o que perdeu o alvo. Remoção automática das
  versões perdedoras a cada escolha. Versão escolhida na URL.

## Simplicidade e appetite

A menor solução: um arquivo de tela, um servidor, Python stdlib, sem dependência e sem foto. Nada de motor de
layout nem de parser de CSS: o motor só multiplica medidas e troca estilos de uma lista fechada. Appetite: uma
fatia grande, 16 a 20 tasks; se estourar, o primeiro corte é **Tela toda** no Redesenhar.

## Decisões

| Decisão | Alternativas descartadas | Consequência |
|---|---|---|
| A tela corrige sozinha o que é só medida e estilo `[usuário]` | Tudo pelo agente | O modelo sai do caminho em 5 das 11 técnicas |
| A correção é gravada no `index.html`, num bloco próprio `[usuário]` | Camada em JSON reaplicada pela tela; o agente gravar | Uma fonte só; o servidor passa a escrever no arquivo do mockup |
| A regra aponta para um carimbo `data-hz` | Seletor posicional com aviso de alvo perdido | O servidor edita a abertura de uma tag; exige o spike 1 |
| Regra só na parte ou em todos os filhos diretos | Regra por filho, com seletor próprio | Nenhum seletor livre chega ao arquivo |
| Versões de parte lado a lado, escondidas, com escolha em JSON | Uma aba de tela inteira por versão; escolha na URL | A limpeza das perdedoras fica para o passo 7 |
| O pedido carrega os passos da técnica | O agente abrir a receita num arquivo | Modelo fraco não precisa procurar nada; a tabela vive só na tela |
| Dois blocos na mesma fatia `[usuário]` | Incômodos primeiro, redesenho depois | Fatia maior |

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| `SKILL.md` da de mockup | 320 linhas, sem alteração |
| Gravar uma correção | Fora do bloco `data-hz-correcoes` e do atributo `data-hz`, o `index.html` fica byte a byte igual |
| Seletores do bloco | Todo seletor começa por `[data-hz="…"]` e termina em vazio ou ` > *` |
| Lista fechada | Propriedade ou valor fora dela: 400 |
| Largura | O fixture de teste com as 5 correções gravadas na dose Forte passa no `scripts/checar.py` (saída 0) |
| Dependências | Nenhum import fora da stdlib; nenhum arquivo novo em `assets/` |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| A contagem da tela bate com a do arquivo e o carimbo cai no elemento clicado | A gravação pela tela não é confiável; as correções viram pedido ao agente | Spike 1: 20 de 20 no elemento clicado, em 2 mockups reais, incluindo cartão repetido, linha de tabela, item de lista criada por JS, SVG e gaveta aberta. Recusa conta como acerto; carimbo no vizinho é falha |
| As doses calculadas pela tela ficam boas numa parte qualquer | As 5 técnicas viram pedido ao agente | Spike 2: o dono julga Respiro, Elevação por tom e Sombra direcional em 2 mockups dele, no claro, no escuro e em 390 px; passa se ele usaria pelo menos 2 das 3 |
| O modelo local escreve 3 versões lado a lado com `data-parte`, sem mexer no resto | Redesenhar passa a uma versão por vez | Spike 3: 3 pedidos com o modelo do dono; passa com 2 de 3 em que o diff fica dentro da parte |
| O agente preserva o bloco de correções e os `data-hz` ao reescrever | Correções somem a cada lote | Conferido no spike 3; a reconciliação a cada `feito` marca o que se perdeu |

## Rollout

Bump minor da `sw-frontend-mockup-preview`. Mockup antigo, sem bloco de correções nem `data-parte`, abre igual. Volta:
republicar a versão anterior.

## Revisões do spec

- **2026-12-22** — decisão do dono na execução: sem doses Leve, Média e Forte. Cada uma das 5 correções da tela tem uma intensidade só; o cartão mostra a correção já aplicada e o usuário confirma com Usar esta ou volta. O campo dose saiu do servidor. Onde este spec fala em doses, vale isto. Também: a lista fechada de sufixos tem três itens (o terceiro alcança os títulos, para o Contraste tipográfico); o teste de tema confere que o motor não grava cor fixa, no lugar da medida de contraste.
