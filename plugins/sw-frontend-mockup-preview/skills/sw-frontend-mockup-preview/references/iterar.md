# Iterar e registrar a direção

Comentários da tela, vocabulário de refino e o `DESIGN.md` (passos 6, 6b e 6c).

**Vocabulário de refino.** Depois do primeiro render, quando o usuário não sabe para onde ir
("melhora", "tá quase"), ofereça via `AskUserQuestion` a direção — e cada escolha gera novas
variações **na dimensão dela**, cada uma mexendo numa faceta diferente:

| Direção | As variações mexem em... |
|---|---|
| **mais ousado** | escala · saturação · mudança estrutural (uma em cada) |
| **mais calmo** | cor · ornamento · espaçamento |
| **enxugar** | ruído visual · conteúdo redundante · estrutura aninhada |
| **polir** | ritmo · hierarquia · microdetalhe |
| **tipografia** | par de fontes diferente E razão de escala diferente em cada |
| **cor** | família de matiz diferente em cada, variando croma e contraste |
| **layout** | arranjo estrutural diferente, não ajuste de espaçamento |
| **movimento** | vocabulário diferente: cascata, recorte, escala e foco, transformação (catálogo: `references/animacoes.md`) |
| **adaptar** | contexto diferente: mobile primeiro, tablet, desktop |

**Da resposta de leigo para a direção** (perguntas 1 e 2 de `references/perguntas.md`):

| A pessoa respondeu | Direção |
|---|---|
| Apertado ou bagunçado | **enxugar** e espaçamento do **mais calmo** |
| Sem graça, cara de modelo | **mais ousado**, com referente novo (o bloco anti-IA da SKILL.md) |
| Não sei onde olhar | **polir** pela hierarquia: um elemento comanda, o resto recua |
| Letra ou cor esquisita | **tipografia** ou **cor**, conforme ela disser |
| App de banco | **mais calmo**: pouca cor, muito respiro, densidade confortável |
| App de delivery | **mais ousado** em cor e escala, foto, botões grandes |
| Planilha de bolsa | densidade compacta, números em destaque, tabela |
| Site de hotel | tipografia de display fina, imagem grande, muito respiro |

O pedido que traz intenção sem vocabulário ("com cara de banco", "mais premium") vale como
direção livre, com as palavras do usuário. Rode o detector (passo 4b) de novo antes de servir.

Quando o projeto **não tinha** design system, ou o usuário pediu **nova direção**, a variação
escolhida acabou de **definir** a identidade. Ofereça via `AskUserQuestion` registrá-la no
projeto — **Registrar no `DESIGN.md`** / **Só o documento, sem aplicar código** / **Não
precisa** — e só escreva com o "sim" (é arquivo do projeto, não do `/tmp`).

O `DESIGN.md` é curto e concreto:

- **Paleta** — 4 a 6 cores nomeadas, em hex, com o papel de cada (fundo, superfície, texto,
  texto secundário, acento), nos dois temas.
- **Tipografia** — display + corpo (+ utilitária, se houver), com escala e pesos.
- **Densidade e ritmo** — a escala de espaçamento e o eixo que a variação escolheu.
- **Movimento** — nível (nenhum, sutil, orquestrado) e onde, sempre com `prefers-reduced-motion`.
- **Profundidade** — o tratamento de superfície (sombra, borda, raio), um ou dois, com propósito.
- **Assinatura** — a UMA coisa memorável desta direção.
- **Evitar** — o que o detector barrou e o que o usuário recusou nas outras variações.

É esse arquivo que a `sw-frontend-component-kit` lê para gerar o kit na mesma direção — e,
numa interface grande (um painel inteiro), é ele que torna a direção **regra** para todas as
telas, em vez de um capricho por tela.

**Leia os comentários da tela a cada turno.** O usuário pode apontar o ajuste direto no
elemento (botão **Comentar**, ou tecla K). Antes de responder, leia
`/tmp/mockup-preview/<slug>/.mockup/comentarios.json`: cada item traz `variacao` (1-based),
`titulo`, `seletor` (caminho do elemento dentro da `<section>`), `trecho` (o texto dele),
`texto` (o pedido), `vw` e `theme`. Aplique cada um no `index.html` e diga, em uma linha por
comentário, o que mudou. Ao terminar um, apague-o com
`curl -s -X POST -H 'Content-Type: application/json' localhost:<porta>/__comentarios/apagar -d '{"id":<id>}'`
(ou deixe o usuário clicar em Resolver). O arquivo fica fora do live-reload: gravar
comentário não recarrega a página.

Ajuda a renderizá-la com vários itens de exemplo (estados variados) pra refinar
no contexto real. Iterar com 3 variações vivas depois da escolha só dispersa.
Com **uma só variação** desde o início, não há esse passo — vá refinando sob
demanda.
