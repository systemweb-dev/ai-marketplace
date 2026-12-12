# Por que a skill é assim — medições e decisões

O `SKILL.md` diz o que fazer. Este arquivo guarda **por que** cada regra existe, com a medição
que a decidiu. Leia quando uma regra parecer estranha antes de contorná-la.

## O recorte por funcionalidade

O terceiro grupo é o que paga o recorte. Medindo um cadastro real, o arquivo mais importante da
fatia era também o mais compartilhado: o helper onde mora a regra do formulário, com **29
importadores de fora**. Deixá-lo de fora perderia a regra; chamá-lo de "parte da funcionalidade"
seria mentira. Ele entra, e o documento diz a conta.

**Termo que pega o projeto inteiro é área, e a skill diz isso.** Núcleo acima de
`TETO_NUCLEO` arquivos sai com o aviso no documento, em vez de entregar 197 arquivos chamando-os
de uma funcionalidade — foi o que o termo mais largo fez no projeto medido: 148 de 760.

**Limite declarado:** a superfície pública de uma funcionalidade só aparece quando o arquivo que
a declara leva o nome dela. Rota declarada num `Rotas.php` de área **não entra** — se
ela importa para o que você está documentando, cite-a como evidência (o `caminhos_do_projeto`
tem o projeto inteiro) e registre o que faltou como `lacuna`.

## A conferência da interpretação (`check.py`)

Três coisas que ela **não** faz, cada uma decidida medindo contra três interpretações reais
escritas por agente contra projeto real (80 afirmações, 46 blocos, 198 citações com linha):

- **Evidência genérica não é defeito.** Cobrar afirmação cuja evidência é só pasta, ou só
  arquivo sem linha, apontaria doze itens — e quase todos estão certos: *"não é um projeto, são
  cinco repositórios justapostos"* citando as cinco pastas é a evidência exata. Bronca injusta
  ensina a ignorar a ferramenta.
- **Pasta citada endereça o arquivo, até um tamanho.** `src/identity/`, com 8 arquivos, diz
  onde o arquivo está; `backend/`, com 430, diz em que repositório ele mora. Contar a pasta
  grande zerava a cobrança exatamente no projeto onde ela é verdadeira.
- **"Nada a apontar" não é "está certo".** Ela olha citação, cobertura e estrutura — **não**
  olha se a frase diz algo que o leitor não saberia sozinho. Contra a frase fluente, verdadeira
  e inútil continua existindo uma guarda só: o `trecho` literal do `o-que-e`.

E a honestidade sobre a própria medição: a conferência da linha achou **1 em 198**, e isso não
mede raridade. O agente limpo da v0.13.0 relatou ter citado linha em branco e conferido as 60+
citações à mão antes de montar — o material em disco é pós-correção, e medição não vê o que foi
consertado antes de salvar.

## O que mudou desde a rodada anterior

Havendo `inventory.prev.json`, o documento **abre** pelo que mudou — commits novos, projeto que
voltou a andar ou que parou, quem entrou e saiu do mapa de perigo, par novo na co-mudança, rota,
variável de ambiente e serviço novos, e o volume. Primeira porque quem volta ao documento já leu
o resto; na primeira rodada ela diz uma linha e sai do caminho. Medido em duas rodadas reais com
um mês e 63 commits entre elas: **dez linhas**, e elas contam uma história só.

Três coisas que ela **não** faz, cada uma derrubada pela medição:

- **Número que se move em item que ficou na lista não vira linha.** O arquivo já estava lá; o
  leitor não age diferente porque `dependentes` foi de 59 para 62.
- **De lista cortada, só a ENTRADA é fato.** A co-mudança carrega 40 pares: quem some dela pode
  ter sido empurrado para fora por quem cresceu, e a linha diria que um acoplamento acabou sem
  ninguém ter tocado nele. A saída sai como lacuna, com o corte escrito na tela.
- **Rodadas de recortes diferentes não se comparam.** `--area api` contra projeto inteiro
  reportaria centenas de arquivos "saindo". A comparação é recusada inteira, com o motivo — linha
  de mudança errada afirma movimento no tempo, que é o que o leitor menos tem como conferir.

E a trava de sempre, na forma que ela assume aqui: **lista vazia na rodada anterior tem duas
causas opostas** — mediu e não achou, ou não pôde medir. Cada grupo declara o que a rodada
anterior precisava ter; quem não cumpre vira "não comparado", nunca "entrou tudo".

## As perguntas em aberto que nascem dos números

O documento deriva perguntas **dos números já medidos** e as imprime junto com as suas
`lacuna`, nos dois documentos. Elas chegam com o fato na mão — *"`X` tem 55 dependentes e
mudou 35 vezes: quem mexe nele hoje, e como sabe que não quebrou nada?"* — e é isso que
transforma a seção em pauta de reunião em vez de formulário.

Uma delas merece atenção na leitura: **o par que muda junto e não se importa**. Dois arquivos
que o histórico mostra mudando no mesmo commit, muitas vezes, e sem nenhuma aresta de import
entre eles — é o acoplamento que o grafo não vê (rota em string, injeção de dependência,
reflexão, template). Ela só nasce nas linguagens cuja resolução passou do piso: num grafo pela
metade, "não há aresta" quer dizer "não medi", e a pergunta viria de uma cegueira da skill em
vez de um fato do projeto.

**Você não precisa escrevê-las** — elas saem sozinhas. O que você escreve são as `lacuna`: o
que *você* tentou apurar e não conseguiu.

## Limites medidos

- **Grafo de import para Python, PHP, JavaScript, TypeScript e Vue.** A resolução é por
  **evidência** — o arquivo que existe —, não pela configuração declarada: num projeto real os
  apelidos moram num `vue.config.js`, que é JavaScript executando. A configuração entra só como
  atalho **conferido contra o disco**. Linguagem com sistema de módulos que esta versão não
  resolve aparece em `indisponivel` com o motivo.
- **Cada execução publica a própria taxa de resolução**, em nove números absolutos. Abaixo de
  **70%** resolvido numa linguagem, a seção de dependências dela volta a ser lacuna: ranking
  sobre metade do grafo tem cara de fato, e é o erro que a v0.1.1 custou.
- **O grafo continua sem ver** injeção de dependência, rota como string, reflexão e include de
  template. Grafo melhor não torna verdadeiro o que ele não vê, e a skill continua **nunca**
  afirmando ausência de dependentes.
- **O conhecimento humano sobrevive à regeração.** O `knowledge.toml` é o **único** arquivo
  que não se regenera: inventário, interpretação e documento se refazem, mas o que está ali só
  existe porque alguém respondeu. Grave com
  `python3 <skill-dir>/scripts/record.py --dir docs/project --sobre <caminho> --pergunta "…"
  --resposta "…" --quem <nome>`. O que foi respondido **sai** da lista de perguntas e passa a
  constar em "já perguntamos", com nome e data — e volta a ser destacado se o arquivo mudar
  depois da resposta.
- **O recorte tem dois eixos: `--area` (onde) e `--funcionalidade` (o quê).** O segundo acha a
  funcionalidade pelo vocabulário que o próprio código usa, e por isso **ele só enxerga o que
  tem nome**: funcionalidade cujos arquivos não compartilham palavra nenhuma no caminho não
  aparece no menu e não se recorta. O menu sai curto num projeto que nomeia por área em vez de
  por fatia — isso é retrato do código, não falha da varredura, e dizer isso vale mais que
  encher o menu.
- **O leitor de composição é por indentação**, porque a skill é stdlib pura e não há PyYAML.
  Medido contra os arquivos de composição de sete projetos reais: todos lidos, nenhum no nível
  errado, conferidos à mão. O que ele não modela — mais de um documento YAML no mesmo arquivo,
  bloco `services:` ausente — vira **lacuna com o motivo escrito**, nunca meia lista: serviço
  inventado manda alguém subir o que não existe.
- **O que mudou compara DUAS rodadas, não o histórico.** Existe só o `inventory.prev.json`, e
  ele é a rodada imediatamente anterior: não há série temporal, e varrer três vezes num dia perde
  a rodada da semana passada. Gravando a saída fora do repositório do projeto — que é o padrão —,
  a comparação existe enquanto aquele diretório existir.
- **A conferência da interpretação não lê o texto.** Ela olha citação, cobertura e estrutura;
  a frase fluente, verdadeira e inútil passa pelas sete. A única guarda contra essa é o `trecho`
  literal, e ele cobre uma parte do documento só. Ela também não confere **se** a evidência
  sustenta a frase — só que ela existe, aponta o projeto e tem conteúdo na linha.
- **Sem configuração de stack por TOML.** Manifestos, extensões e convenções de caminho são os
  que estão no código dos módulos; stack de nicho não é reconhecida.
- **Sem extração de regra de negócio** — só propósito com fonte textual citada.

## A estrutura e o painel (v0.17.0)

- **Por que a camada é calculada, e não a pasta de primeiro nível.** Num projeto PHP real,
  `app/` tinha 51% dos arquivos numa pasta só; num frontend, a pasta de primeiro nível dava 21 a
  28 camadas. A regra (abrir a pasta acima de 30% da aplicação, juntar subpasta com menos de 3
  arquivos, colapsar cadeia de pasta única) deu de 14 a 20 camadas nas 8 aplicações medidas, a
  maior com 14% a 30%.
- **Por que o PHP passou a ver o mesmo namespace.** Num projeto PHP real, `Empresa` usava
  `Cliente::` sem `use`, porque as duas moram na mesma pasta. A ficha da classe mostrava "usa 0".
  A ligação implícita só entra quando o arquivo `Nome.php` existe na mesma pasta: erra para menos.
- **Por que `scheduler/` e `cron/` são porta de entrada.** Ninguém os importa: quem chama é o
  agendador do sistema. Sem isso, a pasta caía em "fora do grafo".
- **Por que o agente explica os centrais, e não todos.** Só 47 de 277 arquivos de um projeto
  real tinham comentário de classe aproveitável, e a frase calculada ("Controller com 5 ações")
  não diz o que o arquivo faz no negócio. O plano era explicar todos. Medido: 26 arquivos em
  78 s, cerca de 3 s cada — 18 min num projeto de 353 arquivos e 31 min num de 621. O dono
  escolheu os centrais (`estrutura.explicar`): 52 e 47 arquivos nos dois projetos, cerca de
  2,5 min. Portas de entrada são só 3 por pasta porque num projeto com 92 rotas elas sozinhas
  passavam do resto somado.
- **Por que o código vai embutido no HTML.** O dono decidiu: o painel abre offline e por e-mail.
  O código só é lido quando alguém clica. Segredo é mascarado só no **valor literal** entre
  aspas, e o nome da variável fica: o `redact.py` antigo quebrava expressão como
  `$senha = $this->request->post(...)`.
