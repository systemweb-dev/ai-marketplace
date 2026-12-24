---
titulo: Cardápio de técnicas de design
slug: 2026-12-21-cardapio-de-tecnicas-de-design
criado: 2026-12-21
estado: concluido
mapa: 2026-12-21-skill-de-tecnicas-de-design-com-fiscal
fatia: 1
---

# Cardápio de técnicas de design

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

Skill nova `sw-frontend-polish`, ajudante da `sw-frontend-mockup-preview`. O dono diz o que incomoda numa tela que
já existe, em português simples; a polish traduz para o nome técnico da técnica de design, explica em 3 linhas e
sempre aciona a de mockup, que desenha a tela com a técnica em 3 doses, mostra no preview e aplica no código com o
sim do dono. `[usuário]`

Outcome: o dono aprende o termo, vê a tela inteira com a técnica aplicada antes de qualquer arquivo mudar e escolhe a
dose pelo que vê. Hoje o modelo dele entrega a mesma cara genérica, e o dono não sabe o nome das técnicas para
pedir. `[usuário]`

## Estrutura

```
sw-frontend-polish/
  SKILL.md                    até 100 linhas, 5 passos fixos
  references/cardapio.md      mapa área → incômodo → técnica → arquivo; menus em JSON; lista numerada de reserva
  references/tecnicas/        12 arquivos, até 40 linhas cada
  tests/                      unittest de estrutura (Python stdlib)

sw-frontend-mockup-preview/   (já existe; ganha o caminho "veio da polish")
  SKILL.md                    uma linha em "As skills irmãs", sem passar das 320 linhas
  references/vindo-da-polish.md   o que muda no fluxo quando o pedido vem da polish
```

## Cardápio (mapa fixo, 3 áreas + "Não sei")

| Área | Incômodo dito pelo dono | Técnica | Arquivo |
|---|---|---|---|
| Espaço e organização | Tá apertado, colado | Respiro e escala de espaçamento | `respiro.md` |
| Espaço e organização | Tá desalinhado | Grid de 8px e lei de proximidade | `grid-e-proximidade.md` |
| Espaço e organização | Tá carregado demais | Destilar | `destilar.md` |
| Espaço e organização | Tudo com o mesmo peso | Hierarquia visual | `hierarquia-visual.md` |
| Cor e profundidade | Tá sem cor, sem graça | Regra 60-30-10 e acento com significado | `cor-60-30-10.md` |
| Cor e profundidade | Cheio de borda, cara de IA | Elevação por tom | `elevacao-por-tom.md` |
| Cor e profundidade | Tá chapado | Sombra direcional | `sombra-direcional.md` |
| Cor e profundidade | Falta um destaque | Elemento-assinatura (3 opções fechadas, ex.: número-herói) | `elemento-assinatura.md` |
| Letras e movimento | Letras sem personalidade | Contraste tipográfico e escala modular | `contraste-tipografico.md` |
| Letras e movimento | Números bagunçados | Números tabulares | `numeros-tabulares.md` |
| Letras e movimento | Tá parado, sem vida | Movimento deliberado (easing, stagger) | `movimento.md` |
| Não sei | Só deixa mais moderno | 3 técnicas em ordem fixa, uma por variação | `nao-sei.md` |

## Passos do SKILL.md da polish

1. **Alvo.** Qual tela e o arquivo dela. Sem saber, perguntar.
2. **Menu.** Área, depois incômodo (`AskUserQuestion`, até 4 opções). Sem a ferramenta no cliente, a lista numerada
   de `cardapio.md` no chat. "Não sei" não tem segundo menu: ler `nao-sei.md`, que manda as 3 técnicas mais comuns.
3. **Ler só** o arquivo da técnica escolhida.
4. **Traduzir.** Três linhas no chat, copiadas da receita: `Nome`, `O que é`, `Por que melhora`.
5. **Acionar a de mockup** com um pedido de formato fixo: `Tela`, `Técnica`, `Passos`, `CSS`, `Doses`, copiados da
   receita sem resumir. Daí em diante vale o fluxo dela.

Regras: uma técnica por pedido; a polish nunca aplica a receita no projeto nem abre preview; sem a de mockup
instalada, mostra a tradução e a receita, recomenda instalar e para; técnica que não se aplica à tela volta ao menu.

## O que muda na de mockup quando o pedido vem da polish

Fica em `references/vindo-da-polish.md`, citado numa linha do `SKILL.md` dela
`[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md:68]`:

- a leitura do pedido cita a técnica e a direção não é perguntada;
- mesma identidade, e "Quanto mudar" não é perguntado (é Manter o padrão); tema e revisor continuam;
- as 3 variações são a tela atual com a técnica em 3 doses: Leve, Média, Forte. Só a técnica muda;
- pedido "Não sei": 3 técnicas, uma por variação, na dose média;
- ao aplicar, vai ao código só o que a técnica mudou; ao fechar, ela diz o nome da técnica e a dose escolhida.

O resto do fluxo dela (tokens reais, detector, servidor de preview, passe de polimento, comentários na tela, aplicar
só com o sim) não muda. O `SKILL.md` dela está no limite de 320 linhas
`[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md:320]`: a linha nova entra
encurtando o item vizinho.

## Formato fixo da receita (título + 7 rótulos, até 40 linhas)

Título com o nome em português e sete rótulos, nesta ordem: `Incômodo:`, `Nome:`, `O que é:`, `Por que melhora:`,
`Passos:`, `CSS:`, `Doses:`.

```markdown
# Elevação por tom
Incômodo: "cheio de borda, cara de IA"
Nome: Elevação por tom (tonal elevation)
O que é: separar os blocos pela cor do fundo e pelo espaço, não por contorno.
Por que melhora: menos linhas na tela deixam o conteúdo aparecer; o olho separa as áreas pelo tom.
Passos:
1. Fundo da página um tom abaixo do card.
2. Em card, filtro, busca e etiqueta: tire o contorno e use fundo, raio 16px e padding 24px.
3. Contorno fica só em campo de formulário.
CSS: .card{background:var(--surface-2, #ffffff);border:0;border-radius:16px;padding:24px}
Doses: leve: tira o contorno só dos cards · média: todos os passos · forte: todos os passos, com padding de 32px
```

`Nome` traz o termo em português e, entre parênteses, o termo em inglês que o mercado usa. `O que é` e `Por que
melhora` têm uma frase cada, sem jargão. `Doses` diz, numa linha, o que é leve, média e forte naquela técnica: são
as 3 variações que a de mockup desenha. Toda variável no CSS vem com valor literal de reserva
(`var(--nome, #valor)`).

Exceções ao formato: `nao-sei.md` traz só a lista ordenada de 3 técnicas (respiro, elevação por tom, hierarquia
visual), uma por variação; `elemento-assinatura.md` traz 3 opções fechadas, cada uma com seu CSS, e cada variação
mostra uma opção, no lugar das doses.

## Convivência com a sw-frontend-mockup-preview

- Corte na `description`: a polish entra quando a tela já existe e o pedido é um incômodo; ela traduz e passa
  adiante. Tela nova e redesenho do zero vão direto à de mockup, sem passar pela polish.
- Fonte dos valores: `visual-moderno.md` da de mockup `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/visual-moderno.md:24]`. As receitas repetem esses
  valores (raio 16px, padding 24px; linha de tabela 44px `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/visual-moderno.md:9]`) para a receita ser lida sozinha, sem abrir a de mockup.
- Outras fontes: curva de movimento `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/animacoes.md:22]`; números tabulares
  `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/layouts-dashboard.md:63]`. Os valores das demais receitas (escala tipográfica, proporções de
  cor, sombra) são `[suposição]` desta fatia, tirados das telas que o dono aprovou, e o dono os vê no preview.
- Nome único: "Elemento-assinatura"; o glossário da de mockup passa a usar o mesmo termo
  `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/tecnicas-de-design.md:66]`; `iterar.md` já diz "Assinatura" `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/iterar.md:50]`.
- A de mockup ganha uma linha em `iterar.md` indicando a polish para refinar tela real `[visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/iterar.md:14]`.
- As edições na de mockup (caminho "veio da polish", nome do glossário, linha em `iterar.md`) saem com bump de
  versão (minor) e linha no CHANGELOG, como manda o repositório.

## Erros

Tela não localizada: a polish diz isso e pergunta o caminho. A de mockup não está instalada: a polish mostra a
tradução e a receita, recomenda instalar e para, sem aplicar nada. Erros de preview, servidor e aplicação são da de
mockup e seguem as regras dela.

## Testes

Polish (unittest de estrutura): SKILL.md com até 100 linhas e citando a `sw-frontend-mockup-preview` e os 5 campos do
pedido; toda linha do cardápio aponta para arquivo existente; nenhuma área com mais de 4 incômodos; toda receita tem
o título e os 7 rótulos na ordem (com as duas exceções declaradas), até 40 linhas, `Nome` com termo entre
parênteses, `Doses` com leve, média e forte, e toda `var(` com reserva; `respiro.md` e `elevacao-por-tom.md` trazem
`24px` e `16px`; nenhuma imagem na pasta.

De mockup: um teste novo confere que o `SKILL.md` cita `references/vindo-da-polish.md` e que ele traz as 3 doses, a
mesma identidade e o caso das 3 técnicas; a suíte existente continua passando, inclusive o limite de 320 linhas.

## Não-objetivos

Medição por comando e script fiscal (fatia 2, em espera); preview próprio da polish (quem mostra é a de mockup); a polish aplicar sozinha; vidro, clay e estilos inteiros (fatia 3); receitas escritas com tokens do projeto além da
regra "use as variáveis que já existem" (fatia 3); fotos; detector de cara de IA; Tailwind e bibliotecas de terceiros.

## Restrição de simplicidade

Na polish, só Markdown e testes: nenhum script, nenhum HTML, nenhum servidor. Na de mockup, um arquivo de referência
novo e uma linha no `SKILL.md`; nenhum script dela muda. Nada de modos, níveis ou configuração.

## Appetite e corte

Um dia de trabalho. MVP: validar que o modelo do dono passa da polish para a de mockup com o pedido inteiro e que as
3 doses saem diferentes; se o spike falhar, o formato do pedido muda antes de se escreverem as 12 receitas.

## Decisões

| Contexto | Decisão | Descartado | Consequência |
|---|---|---|---|
| Skills de mercado dão vocabulário em prosa longa e não mostram o resultado | Cardápio de técnicas com receita exata `[usuário]` | Biblioteca de blocos de tela; comandos no molde da Impeccable | 12 arquivos curtos para manter |
| Modelo fraco se perde em skill longa | Skill nova e curta, fora da de mockup `[usuário]` | Modo dentro da de mockup (320 linhas) | Duas skills; corte declarado na description |
| O dono não conhece os termos e quer julgar vendo | Tradução em 3 linhas, e a de mockup desenha antes de aplicar `[usuário]` | Aplicar direto e mostrar número; duas fotos da tela rodando; aplicar e desfazer | Um passo a mais por técnica; nada muda sem o sim |
| Quem mostra o resultado | A polish sempre aciona a de mockup; a moldura própria de antes e depois saiu `[usuário]` | Moldura de antes e depois na polish; moldura dentro da de mockup | A polish não funciona sozinha; uma tela de preview só |
| A de mockup sempre gera 3 variações | 3 doses da mesma técnica: leve, média, forte `[usuário]` | Tela atual + 2; uma variação só; 3 técnicas diferentes (fica só no "Não sei") | Cada receita precisa dizer as doses |
| A de mockup é longa para modelo fraco | Acionar a de mockup inteira: o modelo do dono já a roda bem `[usuário]` | Pedido mastigado para sobrar menos decisão | Se o modelo se perder, volta-se a este ponto |
| A contagem por comando provava que o arquivo mudou | Sai a contagem `[usuário]` | Linha discreta de contagem; antes e depois em destaque | Sem prova automática de que o modelo aplicou no código real; o dono confere a tela |

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Skill curta | `wc -l SKILL.md` da polish ≤ 100; cada receita ≤ 40 |
| Menu cabe na ferramenta | nenhuma área com mais de 4 incômodos (teste) |
| Receita ensina e dá as doses | toda receita tem `Nome` com termo em inglês, `O que é`, `Por que melhora` e `Doses` com leve, média e forte (teste) |
| A polish passa adiante | o `SKILL.md` cita a de mockup e os 5 campos do pedido (teste) |
| A de mockup não incha | `SKILL.md` dela ≤ 320 linhas (teste que já existe) |
| Sem imagem e sem vazamento | nenhum arquivo de imagem; `make check` limpo |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O modelo do dono aciona a de mockup a partir da polish e leva o pedido inteiro (passos, CSS, doses) `[suposição]` | o pedido vira um arquivo que a de mockup lê, em vez de texto passado | spike: o dono roda `elevacao-por-tom.md` com o modelo dele numa tela cheia de borda, antes das outras 11 |
| O cliente de terminal do dono carrega as duas skills e tem menu clicável `[suposição]` | o menu vira só lista numerada | no mesmo spike, observar se o menu aparece |
| As 3 doses saem visivelmente diferentes e só a técnica muda na tela `[suposição]` | a linha `Doses` precisa de valores mais afastados, ou vira CSS por dose | no spike, o dono compara as 3 abas do preview com a tela real |

## Rollout

Publicação pelo fluxo do repositório (`make sync`, `make check`, push só com o sim do dono). Reverter é remover o plugin.

## Exploração & decisões

A ideia veio da sw-explore-ideas (documento pessoal do dono, fora do repositório). Caminho: primeiro "blocos prontos
com fiscal"; o dono esclareceu que queria os termos técnicos de design que não conhece, no molde das skills do
mercado; a análise de frontend-design, Impeccable, Taste Skill e UI UX Pro Max levou ao cardápio com receita exata.
O revisor do desenho apontou 7 ajustes (medição por comando, direção e meta por receita, menu de 3 áreas, "não sei"
com comandos, vidro e clay na fatia 3, regras de projeto real, fonte única de valores), todos aceitos pelo dono.
O revisor do spec apontou mais 7 (comando que conta ocorrências, meta absoluta, reserva nas variáveis, rótulos
nomeados, fluxo do "não sei", diff contra cópia, fontes dos valores e bump da de mockup), todos aplicados.

## Revisões do spec

- **2026-12-22** — o dono pediu que a skill seja um tradutor de design: explica o termo em 3 linhas e mostra uma simulação de antes e depois (moldura pronta em HTML) antes de aplicar; a medição por comando saiu. O plano é refeito: receitas ganham Nome e Por que melhora, perdem Confira; entra assets/antes-depois.html.
- **2026-12-22** — o dono decidiu que a polish é ajudante: só traduz e sempre aciona a sw-frontend-mockup-preview, que desenha 3 doses da técnica e aplica. A moldura de antes e depois saiu; as receitas ganham Doses; a de mockup ganha references/vindo-da-polish.md.
- **2026-12-23** — encerrado sem executar o plano: a skill sw-frontend-polish foi apagada; o cardápio passou a morar no editor da sw-frontend-mockup-preview (0.12.0).
