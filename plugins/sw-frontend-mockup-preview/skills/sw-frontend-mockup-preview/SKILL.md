---
name: sw-frontend-mockup-preview
description: >-
  Cria mockups HTML descartáveis de qualquer tela ou componente de UI usando os
  design tokens REAIS do projeto (cores, espaçamento, fonte), serve com
  live-reload para iteração visual instantânea via URL no navegador, e ao
  aprovar converte a variação escolhida em código real seguindo as regras do
  projeto. Stack-agnostic (CSS variables, Tailwind, SCSS). Use SEMPRE que o
  usuário quiser ver/explorar/comparar um design antes de implementar — frases
  como "cria um mockup", "preview da tela", "ver variações antes de codar",
  "mockup do card/modal/dashboard", "como ficaria se...", "me mostra umas
  opções de layout", "quero ver antes de aplicar". Também decide a DIREÇÃO
  VISUAL vendo: lê o pedido em uma linha, gera variações que diferem de verdade
  (hierarquia, layout, tipografia, cor, densidade), roda um detector de visual
  genérico de IA e dá knobs para ajustar ao vivo — use também para "deixa menos
  cara de IA", "tá genérico, dá personalidade", "define a direção de design",
  "que vibe dar nisso", "deixa mais ousado/mais calmo", "refaz do zero",
  "redesenha a tela", "algo completamente diferente". Dispare mesmo que o
  usuário não diga "mockup" explicitamente, sempre que a intenção for visualizar
  ou decidir um design antes de mexer no código de produção. NÃO use para: gerar os
  componentes de produção do projeto (isso é a sw-frontend-component-kit), nem para diagrama
  de arquitetura ou de fluxo. Interação em português (PT-BR).
---

# Mockup Preview

Mostrar antes de implementar. Esta skill gera um mockup HTML rápido e
**descartável** de uma tela/componente, fiel ao design system do projeto, e o
serve com auto-reload para que o usuário veja e peça ajustes em tempo real. Só
quando o usuário aprova uma variação é que o código vira componente de verdade.

Ela também **decide a direção visual** — vendo, não por entrevista: lê o pedido,
gera variações que diferem de verdade, barra o visual genérico de IA com um
detector e deixa o usuário ajustar ao vivo com knobs.

## Por que existe

Iterar no código de produção para "ver como fica" é caro: rebuild, navegar até
a tela, desfazer se não gostou. Um mockup HTML isolado é instantâneo de editar e
não corre risco de sujar o repo. A chave é **fidelidade**: o mockup usa os
tokens reais (mesmas CSS vars / cores Tailwind / variáveis SCSS), então o que o
usuário vê é o que vai aparecer no app.

Princípio central: **o mockup é descartável no código, nunca no acabamento.** Ele não precisa seguir as
convenções do projeto (kebab-case e estilos inline são OK nele); só o código aplicado no passo final segue as
regras e passa pelo sw-code-review. Mas **o mockup é a vitrine**: toda variação chega com acabamento de produto,
**sem perder a ousadia** (polido não é genérico), na tela inteira e com toda ação levando a algum lugar. O usuário
não deveria precisar pedir "deixa mais bonito", "tira a cara de IA" nem "deixa clicável": se pediu, o primeiro
render falhou.

## Regra: TODA pergunta é via AskUserQuestion

**Toda pergunta que você fizer ao usuário nesta skill usa a ferramenta `AskUserQuestion`
(menu clicável) — nunca texto solto pedindo pra ele digitar a opção, e NUNCA termine um
turno com uma pergunta em texto** (tipo "qual tema?" / "aplico no `X.vue`?").
Errar o palpite desperdiça o tempo do usuário; e uma pergunta em texto solto trava o
fluxo. Pergunta curta clicável é barata; refazer não é.

Vale para todo ponto de decisão (escopo, tokens, variações e tema, direção, vencedora, aplicar no código); a lista com exemplos: `references/perguntas.md`.

**Única exceção:** o feedback livre de iteração (passo 6) — quando o usuário olha o preview
e descreve o ajuste que quer ("aumenta o card", "tom mais sóbrio"). Isso é o usuário
dirigindo, não você perguntando; não force menu aí.

Não pergunte o que dá pra inferir com segurança do contexto/código (aí só siga e mencione a
suposição). O alvo é: zero retrabalho por palpite errado, e zero pergunta em texto solto.

## As skills irmãs (arsenal)

A direção visual é decidida **aqui** (passos 1b e 2b) — não há skill separada para isso. Depois que
o usuário aprova, ofereça a irmã (via `AskUserQuestion`), se instalada; senão, recomende
`/plugin install <skill>@ai-marketplace`:

- **Depois (aprovou) → `sw-frontend-component-kit`.** No passo 7/9, quando o usuário aprova uma
  variação, ofereça *"quer gerar o resto do kit de componentes nesse estilo?"* — a component-kit
  materializa o padrão como código de produção no projeto.

## Workflow

### 1. Escopo

Identifique o alvo: qual tela ou componente o usuário quer explorar. Se ele
anexou um print do estado atual, use-o como referência de estrutura/layout.
Localize o arquivo real do componente se já existir (`grep`/glob pelo nome) — vai
ser preciso no passo 7, e ajuda a replicar a estrutura atual no mockup.

### 1b. Leitura do pedido e direção

Antes de gerar, declare em **uma linha** como leu o pedido:

> *Lendo como: \<tipo de tela> para \<público>, em linguagem \<vibe>, no modo \<modo>.*

O **modo** diz o que é sucesso nesta tela, e vem da **tela pedida**, não do produto (a landing
de uma ferramenta é *convencer*; o painel dela é *operar*):

Modos: **convencer** (landing, preço), **operar** (painel, admin, formulário), **ler** (docs, artigo), **experimentar** (portfólio, vitrine). A tabela: `references/direcao.md`.

Em *operar*, legibilidade, consistência e densidade útil vencem expressão — a marca mora nos
detalhes precisos. Em *convencer*, a ousadia é bem-vinda, gasta num lugar só.

**Uma pergunta, uma só, e só quando a leitura diverge de verdade** (ex.: "mais perto de um
painel sóbrio ou de um produto de consumo?"). Se dá para inferir do contexto, do print ou do
design system, **não pergunte**: declare a leitura e siga. A pergunta, quando houver, vai junto
com as do passo 3, no mesmo menu.

Refinando uma tela que já existe, ou com o usuário pedindo para entender as escolhas: `references/direcao.md`.

### 2. Extrair os design tokens (stack-agnostic)

A fidelidade depende disso. Detecte o sistema de design do projeto e monte um
bloco de tokens para injetar no mockup. Procure, em ordem, CSS variables, Tailwind, SCSS e a fonte real; onde olhar em cada stack: `references/token-extraction.md`.

**Projeto sem design system:** os tokens do harness são de exemplo, nunca design; as variações entram em **nova direção** (passo 2b), cada uma com paleta e par de fontes próprios. Como declarar: `references/token-extraction.md`.

### 2b. Trava de identidade e modo de variação

**Trava de identidade.** Com os tokens reais em mãos (passo 2) e, se houver, a tela atual,
escreva UMA frase com o que está na tela de fato: cor de superfície e acento (valores reais, não "quente"), o par de fontes
carregado, a topologia (empilhado / lado a lado / grade / assimétrico / sobreposto), o
tratamento de superfície (cantos, bordas, sombras, densidade de enfeite) e o tom da cópia. É a
trava: toda variação tem que parecer a mesma marca, lado a lado.

O quanto pode mudar é o **nível** da pergunta 2 do passo 3; sem design system, é **Direção nova** sem perguntar. O detalhe: `references/direcao.md`.

### 3. Perguntas de abertura

Antes de gerar, **dispare um `AskUserQuestion`** com estas perguntas numa só chamada. São sempre **3 variações**: não pergunte quantas.

1. **Tema** — **Claro** / **Escuro** / **Ambos** (sugira **Ambos**). **Ambos** abre no claro com o toggle pronto e o
   passe de polimento fotografa os dois temas; **Claro**/**Escuro** só fixam qual abre primeiro.
2. **Quanto mudar** (só quando o projeto tem padrão visual) — **Manter o padrão** (sugerido; o piso de
   `references/visual-moderno.md` vale, cores e fontes ficam) / **Modernizar mantendo a marca** (fica a cor principal,
   o logo e o nome) / **Direção nova**.
3. **Revisão do mockup antes de te mostrar?** — **Não** (padrão, mais rápido) / **Sim, um revisor de fora olha as
   fotos** (+1 a 2 min). Com Sim, veja o passo 5b.

Junto, **quem usa e onde** (pergunta 4 de `references/perguntas.md`): define densidade. O menu aceita 4 perguntas; se
a do passo 1b também entrar, ela toma o lugar desta.

### 4. Montar o mockup (scaffold)

Copie `assets/harness.html` para o diretório de trabalho (passo 5) e preencha:

- O `<title>` com o nome do componente.
- O bloco TOKENS com os valores reais extraídos, nos **dois** blocos
  `[data-theme="light"]` e `[data-theme="dark"]`.
- O `<link>` da fonte, se diferente.
- Uma **`<section class="variation">` por variação** (passo 3), cada uma com
  `data-title` (rótulo da aba) e `data-desc` (a frase de trade-off). O harness as
  exibe como **abas no topo — uma tela por vez, sem empilhar**. Cada variação = ideia genuinamente distinta, não
  quase-iguais — ver "Variações que diferem de verdade" em `references/primeiro-render.md`.
- **Não mexa na casca do harness** (barra, painel, knobs, comentários e detector já vêm prontos). O que ela oferece, para citar ao usuário, as fontes e o estado na URL: `references/tela-do-preview.md`.

**Antes de escrever o markup, leia `references/primeiro-render.md`**: consistência com o app (ícones exatos, blocos reaproveitados, padrão de navegação), dimensionamento generoso, dados realistas, imagens, os defaults de IA a evitar e as variações que diferem de verdade. É ali que mora o nível do primeiro render.

Leia também `references/piso-e-recusas.md` (o que conferir no resultado e o que recusar).

**Fuja do visual de IA (obrigatório, mesmo sem abrir as references).** Cada variação parte de um **referente
concreto do mundo do assunto** (a etiqueta de envio, o prontuário, o painel do carro, a vitrine da loja) e, em nova
direção, traz paleta e par de fontes próprios, vindos desse referente. Recuse os 3 defaults que a IA repete em
qualquer assunto, salvo quando o brief pede: (1) fundo creme + serifa de alto contraste + acento terracota;
(2) layout "jornal", com fios finos, raio zero e colunas densas; (3) slate + azul-500 + Inter, os tokens de
exemplo do próprio harness. O moderno tem piso: respiro, um destaque visual por tela e blocos separados por tom, não
por contorno (`references/visual-moderno.md`). E nada de **borda de
enfeite**: moldura grossa ou colorida em volta do card em destaque, tracejado decorativo, borda e sombra juntas;
borda separa, não destaca (destaque é fundo, tamanho ou posição). Antes de servir, dois testes:
**tampe o logo** (dá para dizer de que produto e de que assunto é?) e **"eu produziria isto para qualquer pedido
parecido?"** (se sim, é default, não escolha: refaça a parte que é default).

**Knobs (ajuste ao vivo).** De 0 a 4 por variação, no eixo em que o usuário diria "um pouco mais...". Formato, quantos por tamanho e o `?k=`: `references/tela-do-preview.md`.

**Ações e destinos (obrigatório).** Antes de escrever o markup, liste as ações de cada tela: todo botão, link,
item de menu, aba e linha clicável. Cada uma ganha um destino real, **1 nível**:

| A ação... | vira | marcação |
|---|---|---|
| leva a outra página (menu, "ver todos", "detalhe") | outra tela na mesma variação | `<button data-ir="pedidos">` + `<div data-tela="pedidos" hidden>` |
| abre filtro, edição ou detalhe lateral | gaveta | `<button data-abre="filtros">` + `<aside data-gaveta="filtros" hidden>` |
| pede confirmação ou formulário curto | modal | `<button data-abre="novo">` + `<div data-modal="novo" hidden>` |
| alterna conteúdo no lugar | aba, toggle, expandir | JS do próprio mockup |
| iria um nível além | aviso de próxima tela | `data-ir` sem `data-tela` correspondente: o toast mostra `próxima tela: <texto do botão>` |

**Fluxo** (login, cadastro, checkout, recuperar senha): o pedido é ver os **estados**, não só a tela feliz. Antes de
montar, pergunte via `AskUserQuestion` quais estados ver (multiSelect, com os prováveis já listados: erro, sucesso,
carregando, bloqueado...; modelo em `references/perguntas.md`). Cada estado é um `data-tela` com `data-nome` em
português (e `data-tom="erro"` ou `"ok"` no erro e no sucesso, que colore a miniatura); o caminho real funciona (senha errada leva ao erro) e o painel ganha **Telas do fluxo** sozinho.

O harness faz o roteamento: `data-ir` mostra a tela e marca o botão com `aria-current="page"`; `data-abre` abre a
gaveta ou o modal sobre um fundo; o fundo, `Esc` e qualquer `[data-fecha]` fecham. A primeira tela fica sem
`hidden`; as outras, as gavetas e os modais, com `hidden`. A aparência da gaveta e do modal (fundo, raio, sombra,
padding) é do mockup, com os tokens dele; o harness só posiciona. Para confirmar uma ação sem destino (salvo,
copiado, enviado), chame `mkToast('Pedido salvo')`.

Comportamento no lugar (toggle que alterna estado, delete que remove o card com fade, contador) é JS vanilla
inline, sempre com `querySelectorAll` + `closest()`: há **múltiplas instâncias** (vários cards, e o JS roda sobre
todas as variações, inclusive as abas inativas no DOM), e um seletor singular ligaria só uma. Botão que de
propósito não faz nada (o "Ajuda" do rodapé) leva `data-checar="ignorar"`, com parcimônia: o passe de polimento
(passo 5b) acusa todo o resto.

**Animações** (quando pedidas ou quando agregam): sempre com o guard de `prefers-reduced-motion`; durações, curvas e a nota sobre entrada × abas em `references/animacoes.md`.

### 4b. Rodar o detector (antes de servir)

```bash
python3 <skill-dir>/scripts/detectar.py /tmp/mockup-preview/<slug>/index.html
```

Varredura **determinística** (sem LLM, sem rede) atrás dos tells de IA, com linha, trecho e
dica. Saída **0** = sem falha (avisos aparecem, mas não bloqueiam); **2** = há falha.

**Falha** se conserta antes de servir; **aviso** se decide pelo brief. Exceção justificada, o que ele olha e a saída 1: `references/detector.md`.

### 5. Servir com live-reload

Trabalhe num diretório temporário **fora do repo** para nunca commitar mockups:
`/tmp/mockup-preview/<slug-do-componente>/`. Salve o HTML como `index.html` ali.

Suba o servidor self-contained (Python stdlib, sem dependências, com SSE) em
background:

```bash
python3 <skill-dir>/scripts/serve.py /tmp/mockup-preview/<slug>
```

Ele escolhe uma porta livre e imprime `MOCKUP_PREVIEW_URL=` e `MOCKUP_PREVIEW_PID=`: leia a porta dessa saída (não assuma 8765) e guarde o PID para o passo 9. Detalhes: `references/tela-do-preview.md`.

### 5b. Passe de polimento (obrigatório, antes de entregar a URL)

O primeiro render é o que o usuário julga. Não entregue a URL sem este passe, e não pergunte se deve fazê-lo:

1. **Cliques e largura**, sem abrir janela:

   ```bash
   python3 <skill-dir>/scripts/checar.py /tmp/mockup-preview/<slug>/index.html
   ```

   Ele abre o mockup no Chrome headless em 390, 1280 e 1920 px, clica em tudo dentro de cada variação e mede a
   largura. Passe o **caminho do arquivo**, não a URL do `serve.py` (o live-reload trava a checagem). Saída **0** =
   passou (avisos não reprovam); **2** = há clique morto ou conteúdo passando da tela; **1** = não conseguiu rodar.
   Como tratar clique morto, estouro, aviso de largura e não alcançado: `references/passe-de-polimento.md`.

2. **Fotos**, também sem janela, de cada variação no desktop e no mobile (e no escuro, se o tema é **Ambos**); o
   comando e o que olhar nelas: `references/passe-de-polimento.md`. Além do acabamento, olhe a cara: cada variação
   tem um traço que ninguém confundiria com template, e nenhuma caiu num dos 3 defaults do passo 4, e o piso de `references/visual-moderno.md` (respiro, destaque visual, tom em vez de contorno) se cumpre?

3. **Corrija tudo de uma vez e confira de novo uma vez** (o `checar.py` e as fotos das telas afetadas). Depois pare.
4. **Revisor** (só com **Sim** no passo 3), antes de apagar as fotos: despache um subagente com o prompt de
   `references/revisor.md`, corrija o que fizer sentido e confira de novo uma vez. Sem subagente na ferramenta, pule e diga.
5. Entregue a URL com uma linha do que o passe conferiu (ex.: "3 variações, 41 cliques, 390 a 1920 px, sem falha").

Sem Chrome na máquina (`checar.py` sai 1), diga ao usuário que o passe ficou sem prova automática; não pule em
silêncio. Não use o Playwright MCP aqui: ele abre janela e atrapalha quem está usando a máquina. Apague as fotos
ao terminar.

### 6. Iterar

O usuário olha no navegador e pede ajustes. Para cada pedido, **edite o
`index.html`** — o servidor detecta a mudança e o navegador recarrega sozinho
(o usuário não precisa fazer nada). Pode misturar ideias ("a 2 com o rodapé da
1") — refine no mesmo arquivo.

**Ouça a tela.** Depois de entregar a URL, rode `python3 <skill-dir>/scripts/esperar.py <MOCKUP_PREVIEW_URL>` e diga
ao usuário que ele pode marcar partes (Redesenhar, Corrigir ou um pedido) e clicar em **Aplicar tudo**. Preview no ar
é agente ouvindo: rode de novo até encerrar o mockup. O ciclo e cada pedido: `references/iterar.md`.

**Knobs antes de regenerar.** Se o pedido é "um pouco mais..." num eixo que a variação já
expõe, aponte o knob em vez de gerar de novo.

**Pedido vago, pergunta de leigo.** "Deixa mais lindo", "mais moderno", "melhora", "tá estranho": não adivinhe. Pergunte
via `AskUserQuestion` o que incomoda e com que cara deveria ficar, e quanto mudar, em palavras de quem não é designer
(opções descrevem o que a pessoa vê, nunca a técnica): `references/perguntas.md`. A tradução de cada resposta para
a direção técnica: `references/iterar.md`.

### 6b. Convergir numa variação (funil)

Confira primeiro
`/tmp/mockup-preview/<slug>/.mockup/escolha.json`: se o usuário clicou **Seguir com esta** na
tela, ali estão a `variacao` (1-based), o `titulo`, os valores dos `knobs` naquele momento, a
largura, o tema e as fontes que ele testou. Com a escolha gravada, **confirme em uma linha** e
siga (os knobs viram os valores fixos da vencedora; as fontes testadas, se houver, viram
proposta para os tokens). Gostou de pedaços de várias? Use a pergunta 5 de `references/perguntas.md` (misturar).
Sem escolha gravada, **dispare um `AskUserQuestion`** ("Qual variação
seguimos?") listando as variações como opções (+ "Other" pra misturar, ex.: "a 2 com o
rodapé da 1"). Escolhida uma, **descarte as demais** e reescreva o canvas só com a vencedora
— agora o foco é aprofundá-la.

### 6c. Registrar a direção (quando ela é nova)

Sem design system, ou com nova direção, a variação escolhida define a identidade: ofereça via `AskUserQuestion` registrá-la no `DESIGN.md` do projeto. O formato: `references/iterar.md`.

### 7. Aplicar no componente real

Só com um sim explícito via `AskUserQuestion` (aprovar no preview não é autorização). Antes de tocar no projeto, leia `references/aplicar-e-fidelidade.md`: regras do projeto, tokens no tema, interações no idioma do framework e a verificação de fidelidade (passo 8), que não se pula.

### 9. Encerrar

Ao terminar, pare o servidor de preview matando o PID capturado no passo 5
(`kill <MOCKUP_PREVIEW_PID>`). Os arquivos em `/tmp` podem ficar — somem no
reboot e estão fora do repo (inclusive `.mockup/`, com os comentários e a escolha).

## Checklist de fidelidade (confira nos momentos-chave)

Estas são as regras mais fáceis de atropelar na execução. Confira:

**Ao montar e servir:** a lista está no fim de `references/primeiro-render.md`.

**Antes de aplicar no código (passo 7):** a lista está em `references/aplicar-e-fidelidade.md`.

**Em qualquer pergunta:** foi via `AskUserQuestion` (menu), sem terminar turno em texto solto?

## Notas

- Mantenha o ciclo leve: o valor está na velocidade de ver→ajustar→ver. Não
  burocratize o mockup.
- Se o usuário só quer explorar ideias e não aplicar, pare no passo 6 — o passo
  7 é opcional e guiado pela decisão dele.
- **Em sessões longas de iteração**, vá registrando as decisões de design e os
  aprendizados num arquivo de notas (ex.: em `specs/`), para depois revisar e
  decidir o que vira regra permanente da skill ou requisito do projeto (ex.:
  novos campos de API que o layout novo passou a exigir).
