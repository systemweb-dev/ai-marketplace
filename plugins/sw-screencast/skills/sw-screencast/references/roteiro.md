# Roteiro da demo (`roteiro.yml`)

## Formato

| Campo | Obrigatório | O que é |
|---|---|---|
| `titulo` | sim | título da demo, usado no guia e no PDF |
| `publico` | não | `interno` (padrão), `cliente` ou `apresentacao`; diz quanto detalhe técnico entra e sugere o estilo |
| `estilo` | não | `conversa`, `tutorial`, `apresentacao` ou `direto`; sem ele, vale o sugerido pelo `publico` |
| `mascarar` | não | lista de seletores borrados no vídeo, nos prints e no PDF |
| `passos` | sim* | lista de passos da demo |
| `capitulos` | sim* | alternativa a `passos`: lista de `{ titulo, passos }`; com mais de um capítulo, cada um vira também um vídeo curto |

\* Use `passos` **ou** `capitulos[].passos`. Se houver `capitulos`, o `passos` da raiz é ignorado.

Cada passo tem exatamente dois campos:

- `fala`: o que a narração diz (não pode ficar vazia);
- `acao`: um mapa com **um único verbo** do vocabulário abaixo. Dois verbos no mesmo passo, ou um
  verbo fora da lista, fazem o roteiro ser recusado.

Os passos são numerados em sequência (`01`, `02`...) atravessando os capítulos. O texto
`{{rodada}}` em qualquer valor da ação é trocado por um código aleatório a cada gravação.

```text
titulo: Cadastro de cliente
publico: cliente
mascarar: ["#cpf", ".email-cliente"]
capitulos:
  - titulo: Abrir o cadastro
    passos:
      - { fala: "Abre a lista de clientes.", acao: { abrir: "/clientes" } }
  - titulo: Preencher e salvar
    passos:
      - { fala: "Coloca o nome da empresa.", acao: { preencher: { "#nome": "Padaria {{rodada}}" } } }
```

## Vocabulário

| Verbo | Argumento | O que faz |
|---|---|---|
| `abrir` | caminho ou URL | navega; caminho relativo é resolvido contra `alvo.url`; precisa ficar num host permitido |
| `clicar` | seletor | espera o elemento, leva o cursor até ele e clica |
| `preencher` | `{ seletor: valor }` | para cada campo: leva o cursor, clica, limpa e digita letra a letra |
| `selecionar` | `{ seletor: valor }` | escolhe a opção num `<select>` |
| `esperar` | seletor ou segundos | espera o elemento aparecer (até 10 s) ou espera o número de segundos |
| `rolar` | seletor ou pixels | rola até o elemento ficar visível, ou rola a página pelo número de pixels |
| `destacar` | seletor, ou `{ alvo: seletor, texto: "até 60 caracteres" }` | holofote por 2,5 s: escurece o resto da tela, recorta o elemento com um anel suave e mostra o balão com `texto`. Vale o **primeiro** que casa: para o item recém-criado numa lista, use `#lista li:last-child`. Use o `texto` no que é importante ("Novo cliente aqui") |
| `pausa` | segundos | fica parado na tela |
| `tecla` | nome da tecla | pressiona a tecla (`Enter`, `Tab`, `Escape`, `Control+A`...) |
| `passar` | seletor | leva o cursor até o elemento e deixa o mouse em cima (menus de hover) |

Um exemplo por verbo:

```yaml
- { fala: "Primeiro, abre a lista de clientes.", acao: { abrir: "/clientes" } }
- { fala: "Agora clica em Novo cliente.", acao: { clicar: "text=Novo cliente" } }
- { fala: "Coloca o nome da empresa.", acao: { preencher: { "#nome": "Padaria Bom Dia {{rodada}}" } } }
- { fala: "Aqui é pessoa jurídica.", acao: { selecionar: { "#tipo": "PJ" } } }
- { fala: "Espera um segundinho... ele valida na hora.", acao: { esperar: ".toast-sucesso" } }
- { fala: "Descendo um pouco, tem o histórico.", acao: { rolar: "#historico" } }
- { fala: "Repare no total, que soma os impostos.", acao: { destacar: "#total" } }
- { fala: "Pronto!", acao: { pausa: 1 } }
- { fala: "E confirma com Enter.", acao: { tecla: "Enter" } }
- { fala: "Passa o mouse em Relatórios, que o menu abre.", acao: { passar: "nav >> text=Relatórios" } }
```

O passo dura pelo menos o tempo da fala: se a ação termina antes, a tela espera a narração acabar.
Quando há mais de um elemento com o mesmo seletor, vale o primeiro.

## Seletores

Prefira, nesta ordem:

- `text=Salvar`: o texto visível, que é o que a narração descreve;
- `role=button[name="Salvar"]`: papel de acessibilidade com nome;
- `#id`: quando o campo tem id estável;
- `[data-testid=salvar]`: quando o projeto usa `data-testid`.

Para restringir a uma região, encadeie com `>>`: `nav >> text=Relatórios`.

Evite classe gerada por build (`.css-1x2y3z`, `.sc-bdVaJa`, `._a8f3`): muda a cada deploy e quebra
o roteiro. Evite também caminho posicional (`div > div:nth-child(3)`).

## Falas por estilo

| Estilo | Como escrever | Exemplo |
|---|---|---|
| `conversa` | fala com "você", usa "olha", "repara" e "pronto", encadeia com vírgula | "Olha, pra cadastrar um cliente é bem simples. Clica aqui em Novo, coloca o nome dele e o e-mail, e já pode salvar." |
| `tutorial` | um passo por frase, com "primeiro", "depois" e "por último" | "Primeiro, clique em Novo. Depois, preencha o nome e o e-mail. Por último, clique em Salvar." |
| `apresentacao` | o ganho vem antes do clique; frases curtas que vendem | "Cadastrar um cliente leva segundos. Novo, nome, e-mail, e pronto!" |
| `direto` | só a ação e o efeito, sem enfeite | "Clique em Novo. Preencha nome e e-mail. Salve." |

## Detalhe por público

| Público | Quanto detalhe | Exemplo |
|---|---|---|
| `interno` | explica o porquê técnico | "O CNPJ é validado no backend antes de salvar." |
| `cliente` | linguagem de tarefa, sem jargão | "Digite o CNPJ da empresa e clique em Salvar." |
| `apresentacao` | curto, mostra o resultado | "Cliente salvo em segundos." |

### Fala com consequência

Diga o que fazer e onde afeta, a partir do que o código mostra:

| Público | Exemplo |
|---|---|
| `interno` | "Ao salvar, o cliente entra na tabela `clientes` e já aparece no select de Vendas > Novo pedido." |
| `cliente` | "Depois de salvar, você já encontra este cliente ao criar um pedido." |
| `apresentacao` | "Salvou, já está disponível para vender." |

Passo que mostra a consequência principal e de onde ela veio:

```text
- { fala: "Veja: ele já aparece na lista de clientes do pedido.", acao: { abrir: "/pedidos/novo" },
    efeito: true, origem: "app/Pedidos/Form.vue:42 carrega clientes ativos" }
```

`efeito` (true/false) marca o passo no storyboard; `origem` é só para quem escreve o roteiro e nunca
é narrada. No storyboard, passo com alvo (clicar, passar, preencher, selecionar, destacar) mostra um
recorte 16:9 em volta do elemento, para dar para ler; os outros mostram a tela inteira.

Regras para toda fala:

- uma fala por passo, de 1 a 2 frases curtas, escritas como se fala (veja abaixo);
- nunca cite valores de credencial (usuário, senha, token);
- nunca leia o `{{rodada}}` nem o código que entra no lugar dele: diga "coloca o nome", não o nome.

### Escrever como se fala

A voz imita o ritmo do texto. A pontuação vira pausa, e o estilo decide quanto: na Conversa, frases
curtas seguidas saem num fôlego só e o ponto pausa 0,2 s; no Tutorial, cada frase sai separada e o
ponto pausa 0,5 s (valores de todos em `references/voz.md`). Reticências dão uma pausa curta
(0,15 s) no meio da ideia.

| De manual (sai robótico) | Falada |
|---|---|
| "Clicamos no botão Novo." | "Clica em Novo." |
| "Preenchemos o campo nome e clicamos em Salvar." | "Coloca o nome... e salva." |
| "O cliente é exibido na lista de pedidos." | "Pronto! Ele já aparece lá na lista de pedidos." |

Na `conversa` vale "pra", "tá", "olha só"; no `tutorial`, na `apresentacao` e no `direto`, o mesmo
ritmo curto, mas sem gíria.

## Fora do vocabulário

A skill não cobre, e o roteiro deve evitar:

- **nova aba ou popup**: a gravação para com erro no passo que abriu a aba;
- **upload de arquivo**: não há verbo para escolher arquivo;
- **diálogos `confirm()`/`alert()` do navegador**: não há verbo para aceitar ou recusar;
- **código livre** (JavaScript, chamadas de API): o roteiro só aceita os dez verbos.

Se a tela depende de um desses, prepare o estado antes (comando em `antes_de_gravar` no
`config.yml`) ou grave o trecho de outro jeito.

## Tela

A tela da gravação é definida no `docs/demos/config.yml` do projeto, não no roteiro:

```text
tela: desktop     # padrão
tela: mobile
```

- `desktop`: janela de 1920x1080, vídeo em 1920x1080.
- `mobile`: emula um iPhone 15 (tela, toque e user agent); o vídeo sai em 2x a tela, para ficar nítido.

No `mobile`, o sistema precisa ter `<meta name="viewport" content="width=device-width, initial-scale=1">`.
Sem ela, a página renderiza a 980 px e aparece reduzida; a skill avisa ao fim da gravação
("a pagina renderizou com 980 px numa tela de ... px").
