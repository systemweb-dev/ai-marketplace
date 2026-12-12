---
name: sw-codebase-guide
description: Lê um projeto que você acabou de receber e escreve a documentação dele em docs/project/ — como entrar, o que depende do quê e o que o sistema faz, com o nível de confiança de cada afirmação e a lista do que ficou sem resposta.
---

# Codebase Guide — ler um projeto e escrever a documentação dele

Você recebeu um projeto que ninguém da casa conhece. Esta skill varre o código e o histórico e
grava em `docs/project/` um guia que responde **como está organizado**, **como as partes se
conectam**, **o que cada arquivo faz** e **o que o sistema faz** — e termina com as perguntas
que ela não conseguiu responder.

**Anuncie no início:** "Estou usando a skill sw-codebase-guide para documentar este projeto."

Dois arquivos de apoio, para ler quando precisar:
- [`references/inventario.md`](references/inventario.md) — o que cada chave do `inventory.json`
  carrega e o quanto confiar nela;
- [`references/por-que-assim.md`](references/por-que-assim.md) — a medição por trás de cada
  regra. Leia antes de contornar uma regra que parece estranha.

## Regra: toda decisão é via AskUserQuestion

**Toda pergunta ao usuário usa `AskUserQuestion` (menu clicável) — nunca pergunta em texto
solto, e nunca termine um turno com pergunta escrita.**

Mas **pergunta serve para decisão e autorização, não para suprir leitura que você não fez.**
Não pergunte o que o código responde: qual é a stack, quantos arquivos há, se existe teste,
o que depende do quê. Isso a varredura descobre, e perguntar é pedir a quem acabou de receber o
projeto que faça o trabalho da skill.

| Momento | O que perguntar |
|---|---|
| **Antes de gravar** (obrigatório) | o guia vai para dentro do repositório do projeto — confirmar o caminho, ou gravar fora dele |
| Já existe `guide.md` ali | regerar por cima, ou gravar em outro lugar para comparar |
| O inventário saiu **mudo** (sem stack, sem histórico, sem superfície) | seguir assim, ou apontar para outra raiz |
| **No fim** | gerar o PDF? as perguntas em aberto viram pauta para alguém? |

Para resposta aberta, ofereça as opções prováveis e conte com o campo **"Other"**.

**Sem usuário para decidir** (subagente, automação, sem a ferramenta): **decida você, siga
adiante e escreva a decisão e o motivo** no relato do fim. Os padrões: **gravar fora do
repositório do projeto**, **escopo = o projeto todo**, **tema `claro`** e **PDF só se o
Chromium existir**.

## Garantias

- **Não altera nada do projeto.** Só lê, e só escreve em `docs/project/`.
- **Avalia com limiar escrito, nunca com nota.** Cada opinião mostra o número que a sustenta e o
  limiar que a decidiu. **Nota não existe**: número único vira meta, e meta vira teatro. Bug
  específico continua sendo trabalho da `sw-code-review`.
- **Nenhum segredo sai.** De cada `.env` só os **nomes** das variáveis; do `docker-compose`, o
  bloco `environment:` nem é aberto. O código embutido no painel tem o **valor literal** de todo
  segredo trocado por `••••••`, e o aviso diz quantos.
- **Nunca afirma ausência de dependentes.** O grafo não enxerga injeção de dependência, rota
  como string, reflexão nem template — então "nada depende disso" não existe neste documento.
- **Não apurado ≠ não existe.** O que não deu para ler vira lacuna com motivo.

## Fluxo

### 0. Confirmar onde grava — antes de escrever qualquer coisa

O projeto é de terceiro, e esta skill **escreve** nele. Pergunte via `AskUserQuestion` antes:

- **`<projeto>/docs/project/`** — o padrão. Mora junto do código, e o próximo dev acha sozinho.
- **Fora do repositório** — quando o repositório não é seu, sem push, ou quando é só um teste.

Se já houver `guide.md` no destino, pergunte antes de sobrescrever.

### 0b. Perguntar o escopo — antes de varrer

O projeto inteiro, uma **área** (*onde*) ou uma **funcionalidade** (*o quê*): são documentos
diferentes, e descobrir isso depois custa a varredura toda. Ofereça os dois eixos no mesmo menu,
junto com a pergunta do destino.

```bash
python3 <skill-dir>/scripts/scan.py --projeto . --areas
python3 <skill-dir>/scripts/scan.py --projeto . --funcionalidades
```

Nenhum dos dois grava nada. Monte o menu com **"o projeto todo"** primeiro e as três primeiras
áreas, imprimindo a lista completa antes para o dev achar a dele no "Other". O `caminho` vai no
`--area`; o `termo`, no `--funcionalidade`. `commits_recentes` **`null`** quer dizer "não
medido", não zero commits.

O rótulo é **descritivo** (`funil · pasta · 7 arquivos · 12 commits no último mês`), nunca
**semântico** (`funil · rota do App Router`): rótulo semântico é a afirmação que a skill não
consegue provar. Num monorepo as áreas já são os sub-repositórios — não pergunte duas vezes.

O recorte por funcionalidade sai em **núcleo** (leva o nome no caminho), **alcance** (o que o
núcleo importa e quase ninguém usa) e **compartilhado** (o que o núcleo importa e o resto também,
com a contagem ao lado). Termo que pega o projeto inteiro é área, e o documento diz isso.

### 1. Apurar os fatos

```bash
python3 <skill-dir>/scripts/scan.py --projeto . --out docs/project \
    [--area <caminho> | --funcionalidade <termo>]
```

Grava `docs/project/inventory.json`. Por onde olhar, em ordem: `estrutura` (camadas, papéis,
ligações, fichas e padrões), `julgamento.perigo`, `textos`, `historia.co_mudanca` e
`superficie`. Não leia o projeto inteiro: o inventário existe para isso. O detalhe de cada chave
está em [`references/inventario.md`](references/inventario.md).

Se nenhuma stack apareceu, o histórico é lacuna e a superfície está vazia ao mesmo tempo, a raiz
provavelmente está errada: **pergunte** se segue assim ou aponta para outra.

### 2. Escrever a interpretação

Leia o `knowledge.toml`, se existir: ele traz o que alguém já respondeu. Depois escreva
`docs/project/interpretation.toml`. O formato é fechado — você preenche campos, não escreve
um texto livre.

#### `[[afirmacao]]` — o relatório técnico

```toml
[[afirmacao]]
secao = "o-que-faz"          # como-entrar | depende-de | o-que-faz | superficie
texto = "Pedido só fecha com pagamento confirmado"
nivel = "deducao"            # fato | declarado | deducao | lacuna
evidencia = ["app/Pedido.php:88"]
motivo = ""                  # obrigatório quando nivel = "lacuna"
```

Afirmação sem evidência e sem ser lacuna é **recusada** pelo `build.py`. Escreva nas quatro
seções. **Propósito e público só com fonte textual** (README, ADR, commit, texto de tela); sem
ela, `lacuna`. **README é `declarado`, nunca `fato`** — se ele discorda do `docker-compose`,
mostre os dois.

#### `[[narrativa]]` — o documento humano

```toml
[[narrativa]]
parte = "o-que-e"            # o-que-e | percurso | orientacoes | padroes | mapa
ordem = 1
texto = "É um sistema de pedidos usado por uma rede de padarias"
trecho = "Sistema de pedidos para padarias, instalação única por cliente"
fonte = "CLAUDE.md"
evidencia = ["CLAUDE.md"]
```

| Parte | Título no documento | Campos obrigatórios |
|---|---|---|
| `o-que-e` | O que o produto faz | `texto` · `evidencia` — e o **primeiro** bloco também `trecho` · `fonte` |
| `percurso` | O percurso de uma funcionalidade | `texto` · `evidencia` · **`saltos`** · **`onde`** |
| `orientacoes` | Para mexer | `texto` · `evidencia` |
| `padroes` | Padrões do projeto | `texto` · `evidencia` · **`padrao`** (um `id` de `estrutura.padroes`) |
| `mapa` *(opcional)* | nota em "Como está organizado" | `texto` · `evidencia` |

As três primeiras são obrigatórias: a que faltar aparece no documento em **"Falta escrever"**.
A organização, as conexões e as classes centrais **não** precisam de texto seu — saem dos
fatos. Use `mapa` só para o que os números não dizem ("aqui `middleware/` é validação, não
filtro HTTP"). Em `padroes`, comece o `texto` pelo nome do padrão e dois-pontos: é o título do
cartão (`"Controller fino: só chama o service e devolve a resposta"`).

**O percurso é uma sequência de PASSOS.** Cada bloco é um passo com `onde` fechado em
`navegador · servidor · fila · banco · externo`; a fronteira entre camadas é derivada, não
declarada. Orçamento de **10 arquivos abertos**; o que não resolver vira `saltos`, e
`saltos = []` afirma "segui do clique até o banco sem buraco". Mesmo com o projeto todo, escolha
**uma** funcionalidade representativa — a seção `percursos` do inventário propõe as entradas que
alcançam mais papéis distintos.

**Quatro guardas recusam o `build.py` inteiro**, e nenhum documento é escrito:

1. **Frase de ausência** ("a pasta não é usada").
2. **Trecho literal**: o `trecho` do primeiro `o-que-e` tem que aparecer de fato na `fonte`.
   Só o primeiro bloco cita; a frase mais valiosa costuma ser dedução de código, sem `trecho`.
3. **Caminho inventado**: toda `evidencia` existe (`app/x.py`, `app/x.py:88`, `app/`,
   `commit 3c5aabb`).
4. **Linha que não existe**: `:linha` é conferida contra o tamanho do arquivo. Cite a linha
   onde a coisa está, não a vizinhança.

#### `[[arquivo]]` — o que cada arquivo faz

O painel abre cada arquivo num painel lateral com três respostas. Escreva um bloco para **cada
caminho de `estrutura.explicar`**: as classes centrais, o mapa de perigo, os exemplos de cada
padrão e até 3 portas de entrada por pasta (num projeto de 350 arquivos, cerca de 50). A lista já
vem pronta, sem teste nem arquivo gerado. Explicar outro arquivo é permitido, mas não é cobrado:
o resto mostra a frase calculada.

Para cada um, leia a ficha em `inventory.arquivos` (`tipo`, `metodos`, `doc`) e quem o importa
(`imports.arestas` com `para` igual ao caminho). Abra o arquivo quando a ficha for rala — model
sem método e `doc` vazio são o caso comum — e não adivinhe o domínio pelo nome: o que você não
confirmou no código vai como dúvida no próprio texto ("parece gerar o relatório X; confirmar").

```toml
[[arquivo]]
caminho = "jobs/LembretePedidoAtrasado.php"
faz = "Avisa a padaria, por e-mail, dos pedidos de encomenda que passaram da data de retirada."
quando = "Roda pelo agendador, toda manhã. Nenhum arquivo o chama pelo código."
cuidado = "Mexer no filtro de datas muda quem recebe o aviso: `PedidoRepository` é quem monta a lista."
```

| Campo | Responde |
|---|---|
| `faz` | o que o arquivo faz **no negócio**, numa frase ou duas — não "Controller com 5 ações" |
| `quando` | quem o aciona: rota, agendador, outra classe, o usuário numa tela |
| `cuidado` | o que quebra ou muda se alguém mexer nele — pode nomear quem o chama |

O `caminho` tem que existir na árvore. Arquivo sem `[[arquivo]]` não é recusa: o painel mostra
uma frase calculada, rotulada como tal, e o `check.py` lista os centrais que faltam.

### 2b. Conferir a interpretação — antes de montar

```bash
python3 <skill-dir>/scripts/check.py --dir docs/project --projeto .
```

Não escreve nem recusa nada: lista o que está fraco e devolve **1** quando achou algo, **0**
quando não achou e **2** quando não conseguiu conferir. **Rode com `--projeto`** — sem ele a
linha citada não é conferida. Ela adianta a recusa do `build.py` e cobra **oito conferências**:

| Conferência | O que ela pega |
|---|---|
| saída da própria skill | `evidencia = ["docs/project/inventory.json"]`: circular |
| linha sem conteúdo | `README.md:12` apontando uma linha em branco ou só ` ```bash ` |
| seção vazia | das quatro do relatório técnico |
| parte vazia | das três obrigatórias da narrativa |
| percurso plano | passos todos na mesma camada |
| perigo sem frase | arquivo do mapa de perigo sem uma linha da interpretação |
| centro do grafo sem frase | o arquivo mais importado do recorte, sem uma linha a respeito |
| arquivo sem explicação | caminho de `estrutura.explicar` sem `[[arquivo]]` |

"Nada a apontar" não é "está certo": ela não lê se a frase diz algo que o leitor não saberia.

### 3. Montar os documentos

```bash
python3 <skill-dir>/scripts/build.py --dir docs/project
```

Grava `guide.md` (o relatório técnico, com a evidência de cada afirmação) e `readme.md` (o
documento humano). São função pura das mesmas entradas, byte a byte, e a recusa de qualquer
guarda não escreve nenhum dos dois. Havendo `inventory.prev.json`, os dois **abrem** pelo que
mudou desde a rodada anterior.

### 4. Gerar o painel — HTML e, se pedirem, PDF

```bash
python3 <skill-dir>/scripts/render.py --dir docs/project --raiz . [--estilo claro|escuro] [--pdf]
```

Grava `readme.html`, um painel em forma de documento, nesta ordem: o que mudou, o que o produto
faz, **como está organizado** (cada pasta num cartão, agrupada pelo papel: por onde o sistema é
chamado, o coração, o meio do caminho), **como as partes se conectam** (as 8 ligações mais
fortes em setas e a tabela de quem usa quem, com as 12 pastas mais ligadas; o `readme.md`
leva a tabela inteira), padrões do projeto, **as classes
centrais**, o percurso, para mexer, como rodar, as perguntas em aberto e "Falta escrever". O
detalhe técnico fica num anexo fechado no fim.

Tudo é clicável: pasta, número da tabela, seta, classe e caminho abrem um painel lateral largo
com o que aquilo é, quem usa, o que usa e os arquivos. No arquivo aparecem as três respostas do
`[[arquivo]]` e o botão **Ver código**, que abre o fonte num modal com a navegação pelos
métodos. O `--raiz` diz de onde ler o código embutido (o padrão é o diretório atual); arquivo
acima de 200 KB fica de fora.

O painel abre no tema **claro**, com botão para o escuro. O botão **Exportar** gera o PDF do
documento e o PNG ou o SVG das conexões. É **self-contained**: fontes em base64, nenhuma
requisição de rede. **Ofereça o PDF no fim, via `AskUserQuestion`**; sem Chromium, entregue o
HTML e avise.

### 4b. As perguntas em aberto não são só as suas

O documento deriva perguntas **dos números já medidos** e as imprime junto com as suas `lacuna`
— *"`X` tem 55 dependentes e mudou 35 vezes: quem mexe nele hoje?"*. Você não precisa escrevê-las.
O que você escreve são as `lacuna`: o que *você* tentou apurar e não conseguiu.

O que alguém responder entra no `knowledge.toml`, o **único** arquivo que não se regenera:

```bash
python3 <skill-dir>/scripts/record.py --dir docs/project --sobre <caminho> \
    --pergunta "…" --resposta "…" --quem <nome>
```

A resposta sai da lista de perguntas e volta a ser destacada se o arquivo mudar depois dela.

### 5. Informar

Diga onde ficaram os arquivos, quantos foram lidos, quais stacks apareceram, quantos arquivos
centrais ficaram sem explicação e **leia em voz alta as perguntas em aberto** — elas são a pauta da
conversa com quem conhece o sistema. Feche oferecendo, via `AskUserQuestion`, levar essas
perguntas adiante (pauta de reunião, mensagem para o cliente, issue).

## Limites desta versão

- **Grafo de import para Python, PHP, JavaScript, TypeScript e Vue**, resolvido por evidência
  (o arquivo que existe). No PHP entra também a classe da mesma pasta usada sem `use`. Abaixo de
  **70%** de resolução numa linguagem, as dependências e as ligações dela viram lacuna.
- **O grafo não vê** injeção de dependência, rota como string, reflexão e include de template.
- **A ficha do arquivo é lida por regex**, sem parser: método que a regex não vê some da lista.
- **O recorte por funcionalidade só enxerga o que tem nome** no caminho.
- **O que mudou compara duas rodadas**, não o histórico.
- **A conferência não lê o texto** e não confere se a evidência sustenta a frase.
- **Sem extração de regra de negócio** — só propósito com fonte textual citada.

A medição por trás de cada limite está em
[`references/por-que-assim.md`](references/por-que-assim.md).
