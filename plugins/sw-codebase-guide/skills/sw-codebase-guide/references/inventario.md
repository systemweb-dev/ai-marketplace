# O inventário — o que cada chave carrega

Leia quando precisar de uma chave específica do `inventory.json`. O `SKILL.md` diz o fluxo;
aqui está o conteúdo, e o quanto confiar em cada parte.

O `scan.py` grava **vinte** chaves de primeiro nível: `stacks`, `arvore`,
`linhas_por_arquivo`, `historia`, `retrato`, `imports` (que carrega `arestas`, `indisponivel`,
`resolucao` e `barris` **dentro** dela), `superficie`, `percursos`, `execucao`, `ambiente`,
`mencoes`, `textos`, `julgamento`, `arquivos`, `estrutura`, `escopo`, `caminhos_do_projeto`,
`mudanca_por_arquivo`, `projeto` e `gerado_em_versao`. **Confira no arquivo, não aqui**: esta
lista já ficou defasada antes, e um agente que confiou nela quase perdeu a seção que responde
"como rodar isto". O inventário é determinístico — sem carimbo de tempo, ordem estável — para
o documento dar diff.

Também é gravado `inventory.prev.json`: o inventário da rodada **anterior**, girado antes de
sobrescrever, e **só quando o conteúdo difere** (varrer duas vezes sem mudança apagaria em
silêncio a única referência que existia).

## As duas chaves da estrutura

- **`arquivos`** — uma ficha por arquivo de código que não é teste nem gerado: `tipo`
  (controller, middleware, agendado, service, repositorio, helper, enum, regra, job, comando,
  model, interface, trait, rotas, componente, tela, estado, config ou `arquivo`), `metodos`
  (`[nome, linha]` dos métodos públicos), `doc` (o comentário da classe, até 300 caracteres),
  `extends`, `implements` e `so_estaticos`. Lida por regex, sem parser: erra **para menos** —
  o método que a regex não vê some da lista, e nunca aparece método inventado. É esta ficha que
  você lê para escrever o `[[arquivo]]` de cada um.
- **`estrutura`** — calculada a partir do grafo de import, sem abrir arquivo:
  - `aplicacoes`: uma por aplicação do monorepo (`raiz`), cada uma com `camadas`, `ligacoes`
    (`[de, para, imports]`) e `ciclos` (pares que se usam nos dois sentidos);
  - cada camada: `nome`, `arquivos`, `papel`, `usada_por` (arquivos de fora que a importam),
    `usa` (`[camada, imports]`), `quem` e `portas` (rota, job, comando, agendado);
  - o `papel` é **medido**: `entrada` (ninguém importa e tem porta, ou ninguém importa),
    `coracao` (recebe de 15% ou mais dos arquivos que importam algo), `meio` e `fora` (nenhum
    import a liga). A camada é a pasta, aberta em subpastas quando passa de 30% da aplicação;
    subpasta com menos de 3 arquivos junta em `<pasta>/(outros)`;
  - `camada_de`: a camada de cada arquivo;
  - `fichas`: as classes centrais — as 10 mais importadas mais as do mapa de perigo — com
    `caminho`, `camada`, `usada_por`, `por_camada` e `usa`;
  - `padroes`: o que se repete pelo menos 5 vezes, com `id` (`heranca:<Base>`,
    `tipo:<tipo>`, `estatico`, `prefixo:<letra>`), `n`, `evidencia` e `exemplos`;
  - `lacunas`: linguagem abaixo do piso de 70% de resolução — nela nenhuma ligação é afirmada;
  - `explicar`: os arquivos que o agente explica com `[[arquivo]]` — fichas, perigo, exemplos de
    padrão e as 3 portas de entrada por pasta que mais importam.

## As outras chaves

- **`stacks`** — um componente por manifesto encontrado (`package.json`, `composer.json`,
  `pyproject.toml`…). A stack que **domina o projeto sem manifesto nenhum** também é detectada,
  por **contagem de extensão**: nesse caso `manifesto` vem `None` e o campo `por` diz como foi
  contada. Diretório de dependência e de build (`node_modules`, `vendor`, `.next`, `target`,
  `coverage`…) é podado antes de qualquer contagem.
- **`arvore`** — caminho, tamanho, linguagem e marca de arquivo gerado.
- **`historia`** — co-mudança do git. Quando a raiz **não é** repositório git, a skill procura
  sub-repositórios **um nível abaixo** (`/projeto/api`, `/projeto/admin`): monorepo por
  justaposição é o formato normal de projeto recebido, e os caminhos saem prefixados pelo
  sub-repo. Sem amostra suficiente, vira lacuna com motivo.
- **`imports`** — `arestas` e `indisponivel`. O grafo de import existe **só para Python** (pelo
  `ast` da stdlib); cada outra stack entra em `indisponivel` **com o motivo escrito**. Quando
  não há nenhuma aresta e há indisponibilidade declarada, o documento diz **"import não
  medido"** em vez de "0 por import" — repetir zero por símbolo trabalha contra a ressalva.
- **`superficie`** — rota, comando, job, agendado (`scheduler/`, `cron/`) e migration
  reconhecidos por **convenção de caminho**.
  É indício, não prova: no documento a seção inteira sai marcada como **dedução**.
- **`percursos`** — por onde começar a rastrear: as entradas que mais exercitam o sistema,
  quantas não alcançam nada pelo import, e até onde o grafo vai. Ver o passo 2.
- **`ambiente`** — por arquivo `.env`, **os nomes das variáveis e nada mais**. Saber que o
  projeto usa `STRIPE_SECRET_KEY` e `REDIS_URL` é uma das informações mais úteis do documento
  para quem vai subir o ambiente pela primeira vez; o valor nunca é lido para dentro.
- **`mencoes`** — grafo textual: onde cada símbolo aparece como texto. Fica no inventário para
  quem quiser olhar à mão; não entra no documento, porque casa PALAVRA e numa base em
  português devolve `banco` e `caminho` às centenas sem haver relação de código.
- **`imports.resolucao`** — por linguagem, **nove** números: `relativos`, `externos`,
  `sufixo_unico`, `base_provada`, `config_conferida`, `mesmo_namespace`, `ambiguos`, `pendurados`
  e `nao_resolvidos`. A taxa é `(relativos + sufixo_unico + base_provada + config_conferida +
  mesmo_namespace)` sobre tudo isso **menos `externos`**; denominador zero é "não medido", nunca
  0%. A conta mora num lugar só, `resolution.taxa`.
- **`retrato`** — quantas **pessoas** commitaram, quantos commits, idade e semanas parado. Sem
  git vem tudo `None` com a lacuna dizendo por quê: **`0 autores` se lê como "ninguém mexe
  nisso"**, e `1` como "uma pessoa só". Num monorepo por justaposição o retrato é do CONJUNTO —
  autores é a união (quem conhece o sistema, não um pedaço dele) — e a lacuna diz de onde veio.
  **Pessoa não é e-mail.** Contar e-mail distinto inflava o fator ônibus justamente onde ele
  precisa estar certo: num projeto real de uma pessoa, seis identidades — gmail pessoal, dois
  `@example.com` de máquina nova e o rodapé de co-autoria do Claude Code — viravam
  *"6 pessoas commitaram"*, e "há um time, alguém sabe disto" é o oposto do que o histórico
  dizia. A união é por **evidência**: o mesmo e-mail é sempre a mesma pessoa; o mesmo nome só
  une quando tem duas partes, porque `admin`, `root` ou o nome do repositório são tão prováveis
  como login de máquina quanto como pessoa. Identidade de ferramenta sai da conta (o commit
  continua contado; o que ela não é é segunda fonte), e o documento publica `identidades` ao
  lado de `autores` para dizer quantas foram agrupadas.
- **`textos`** — a única seção que carrega **conteúdo**, e por isso a única redigida linha a
  linha. São README, `CLAUDE.md`, ADR, `docs/` e tradução, **em qualquer profundidade** (num
  monorepo o README de cada aplicação não está na raiz) e também em pasta podada da árvore
  (`.claude/`, `.github/`), onde mora a única documentação de muitos projetos. **Não** entra
  dossiê de trabalho — `docs/specs/…/plan.md` descreve uma tarefa passada, não o sistema.
  A seção tem **teto** (32 arquivos, 384 KB): o que não coube continua na lista com
  `omitido` e o motivo, para você abrir à mão — e citá-lo no `trecho` é recusado com essa
  mensagem, não com "o trecho não aparece".
- **`julgamento`** — a única seção que **opina**, e a última a ser calculada, porque lê todas
  as outras. Quatro recortes do que já foi medido, cada um com limiar escrito: `perigo` (os
  três sinais juntos — muitos dependentes, muitos commits, nenhum teste de mesmo nome e mesma
  extensão), `sem_alcance` (arquivo que import nenhum alcança e que ninguém toca há mais de um
  ano, **só** nas linguagens acima do piso de 70%, e sem os papéis que o framework instancia
  por convenção), `risco` (o que se vê sem rede: `.env` **versionado**, credencial que o
  `.env.example` não declara) e `dossie` (os números da decisão "vale manter", **sem o
  veredito** — ele depende do custo de reescrita e do que o negócio depende, e nenhum dos dois
  está no código).
- **`mudanca_por_arquivo`** — a data da última alteração de cada arquivo. Existe para
  envelhecer resposta humana: respondida em outubro, arquivo mexido em dezembro, a pergunta
  pode ter voltado a valer. Invalidação por **evidência**, não por cronômetro.
- **`execucao`** — **como rodar isto**: os serviços de cada `docker-compose`/`compose.yaml`
  (com imagem, se constrói na máquina e as portas publicadas), os `scripts` de cada
  `package.json`/`composer.json` com o gerenciador **provado pelo lockfile**, os alvos de
  `Makefile`/`justfile` e a contagem de Dockerfiles. Três coisas a saber: o bloco
  `environment:` do compose **não é lido, nem os nomes** — num projeto real ele traz
  `SENHA_DO_BANCO: <valor literal>` em linha, e não abrir o bloco deixa a superfície de segredo
  deste módulo em zero (a seção `ambiente` extrai chave de `.env` na origem, que é o lugar
  certo); **dois arquivos de composição não são desempatados** — os dois aparecem e a escolha
  vira pergunta em aberto; e o comando que *parece* subir sai como **dedução**, porque
  `start`/`dev`/`serve` é convenção, não prova.
- **`linhas_por_arquivo`** — quantas linhas tem cada arquivo, para a guarda de evidência
  conferir a **linha** citada e não só o arquivo. Binário, arquivo acima do teto e o que não
  deu para ler ficam **fora** do mapa: ausência significa "não apurado", e nesse caso a guarda
  aceita a linha — recusar seria inventar a medida que o inventário declarou não ter.
- **`projeto`** — o nome da pasta do projeto, só isso. Existe para o `<title>` da aba e o nome
  do PDF serem um **nome**: o título saía da narrativa, e a aba de um projeto real ficou com
  *"O propósito que o próprio projeto declara é curto e é o único que tem fonte escrita."*
- **`escopo`** e **`caminhos_do_projeto`** — o recorte usado e a lista completa de caminhos do
  projeto **inteiro**. A segunda existe porque percentual de teste e autoria são do projeto,
  não da área: um `0% é teste` calculado na área recortada mentia num projeto com 44%. O
  percentual divide **código por código** e o documento escreve o denominador por extenso —
  `14% é teste` ao lado de "763 arquivos de código" só se lê como percentual deles, e era
  percentual de 1.946 arquivos, mil deles PNG e SVG.

**O que conta como arquivo de teste** é decidido num lugar só, e por **segmento de pasta e nome
de arquivo** — nunca por substring. `'test' in caminho` casava `Testemunha.php` e `'spec' in
caminho` casava `EAposentadoriaEspecial.php`: num sistema trabalhista em português, uma
testemunha e três enums entravam na cobertura. E o casamento *teste → arquivo testado* conhece
as convenções que existem: `HelperTest.php` cobre `Helper.php`, `test_parser.py` cobre
`parser.py`, `srv_test.go` cobre `srv.go`, `Pedido.test.js` cobre `Pedido.js`. Antes ele
conhecia só a do ponto, do JavaScript — então **todo projeto PHP, Python ou Go recebia "sem
teste" em todos os arquivos**, houvesse o que houvesse em `tests/`. A extensão continua
pareada, para que um `pedido.test.js` do painel não dê "tem teste" ao `Pedido.php` da API. A
coluna diz **"sem teste de mesmo nome"**, que é o que ela mede: `HelperCpfCheckDigitTest.php`
existe e não casa com `Helper.php`.
