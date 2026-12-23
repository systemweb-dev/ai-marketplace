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

**Ouvir a tela (passo 6).** `scripts/esperar.py <url> [--prazo 90]` fica parado até o usuário clicar em **Aplicar
tudo** e imprime os pedidos do lote em JSON. Cada um traz `id`, `acao` (`texto`, `remover`, `redesenhar` ou `corrigir`), `variacao`
(1-based), `titulo`, `seletor` (caminho do elemento dentro da `<section>`), `trecho` (o texto dele), `texto` (o
pedido), `vw` e `theme`.

- **refazer:** troque aquela parte por outra versão, na mesma direção · **remover:** tire a parte e feche o vão ·
  **texto:** faça o que o pedido diz.
- **corrigir** e **redesenhar** vêm da janela Editar: siga `references/editor-da-tela.md`.
- Depois de cada um, marque como feito e diga no chat, em uma linha, o que mudou. Não apague: o usuário vê o ✓ e
  clica em Resolver.
  ```bash
  curl -s -X POST -H 'Content-Type: application/json' <url>__comentarios/feito -d '{"id":<id>}'
  ```
- Rode o `esperar.py` de novo, sempre. `[]` = nada no prazo: rode de novo. **Preview no ar é agente ouvindo:** a
  escuta só acaba quando o mockup é encerrado (passo 9); o usuário não tem botão para desligá-la e não deve achar a
  tela surda. Onde a ferramenta deixar, rode-o em segundo plano para o chat continuar livre.
- Dê ao comando um timeout de pelo menos `prazo + 30` segundos na ferramenta de terminal. Saída 2 = o preview caiu:
  suba o `serve.py` de novo.
- **"aplica" no chat** (sem escuta): `curl -s -X POST -H 'Content-Type: application/json' <url>__aplicar -d '{}'` e
  depois o `esperar.py`, que devolve o lote na hora (e o Desfazer ganha a cópia de antes). O `curl` responder 409 (a
  tela já mandou o lote) ou 400 (nada na fila) não é erro: siga para o `esperar.py`.
- O **Desfazer** da tela volta o `index.html` de antes do último lote; não é com você. O arquivo de comentários fica
  fora do live-reload: gravar pedido não recarrega a página.
