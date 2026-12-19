---
titulo: sw-explore-ideas explorar ideias a fundo
slug: 2026-12-19-sw-explore-ideas-explorar-ideias-a-fundo
criado: 2026-12-19
estado: concluido
---

# sw-explore-ideas — explorar ideias a fundo

## Objetivo & outcome

Quando o dono explora uma ideia com o agente, a conversa fica **rasa** (o agente concorda rápido, não desafia) e
**sem pesquisa** (opina de memória) [usuário]. Outcome: uma skill nova, `sw-explore-ideas`, que conduz a exploração
em rodadas com pesquisa na web e uma pergunta por vez, guarda tudo num documento que dá para retomar e, quando uma
ideia vira algo para construir, oferece passar para a `sw-brainstorming`.

Vale para três casos [usuário]: ideia solta sem projeto, melhorar um projeto do dono e escolher entre várias ideias.

## Exploração & decisões

- **Problema enquadrado:** raso e sem pesquisa; perder a conversa e pular cedo para código não são a dor [usuário].
- **Como ir fundo** [usuário]: pergunta puxa pergunta (sem roteiro fixo), a pesquisa guia a conversa, cenários reais
  de uso e sugestões do agente que o dono aceita ou descarta.
- **Descartado** [usuário]: técnicas com nome de livro (SCAMPER, pré-mortem, nota desejável/viável/factível); a
  profundidade vem da conversa, não do método.
- **Fim:** a passagem para a `sw-brainstorming` só com o sim do dono; a exploração fica salva [usuário].
- **Sobreposição avaliada:** a `sw-brainstorming` já tem "Explorar a fundo" com lentes
  [visto: plugins/sw-brainstorming/skills/sw-brainstorming/SKILL.md:249], mas termina sempre em spec, não pesquisa e
  não compara várias ideias; por isso skill própria, com fronteira nas descrições.

## Arquitetura

```
~/.claude/skills/sw-explore-ideas/     (publicada com make sync SKILL=sw-explore-ideas CATEGORY=productivity)
  SKILL.md                 ← a conversa: começo, rodadas, documento, passagem
  references/rodadas.md    ← os 4 tipos de pergunta com exemplos e a regra de qualidade
  scripts/ideas.py         ← new · list · status · handoff (stdlib)
  tests/test_ideas.py, tests/test_skill_md.py
```

**Começo.** Roda `ideas.py list`; exploração parecida em andamento → oferece continuar e diz onde parou. Identifica o
caso; no caso de projeto, lê README, `docs/` e a estrutura antes da primeira pergunta, sem rodar nada.

**Rodada.** (1) 1 a 3 buscas na web com termos públicos (nunca nome de cliente, código ou caminho interno; busca
simples por padrão, a funda só para mercado, preço e coisa recente); (2) o achado com link no chat; (3) uma pergunta
via `AskUserQuestion`: aprofundar a última resposta, contrastar com o achado, cenário real ou sugestão do agente.
**Regra de qualidade (critério de sucesso)** [usuário]: toda rodada traz ao menos 1 fato pesquisado com link e 1
pergunta nova. Ao fim da rodada o documento é atualizado. A cada ~3 rodadas: continuar, outra ideia ou fechar. Sem
busca na sessão: avisa e marca o que diz como palpite.

**Documento** [usuário: pasta `ideas`]. Ideia de projeto em `docs/ideas/` do projeto; ideia solta em `~/ideas/`, fora
de repositório. Um arquivo por exploração (`AAAA-MM-DD-<slug>.md`), uma seção por ideia: por que pode dar certo, por
que pode não dar, o que a pesquisa achou (com link), em aberto e o estado (`explorando`, `pronta`, `guardada`,
`descartada`, `passou`). Com várias ideias, fecha com ranking e o motivo. Modelo fixo, que o script lê:

```markdown
## Ideia: Estudo em dupla
- **Estado:** explorando
- **Por que pode dar certo:** …
- **Por que pode não dar:** …
- **O que a pesquisa achou:** … ([fonte](https://…))
- **Em aberto:** …
```

A ideia é identificada pelo slug do título (`estudo-em-dupla`); o estado é a linha `- **Estado:**` da seção.

**`ideas.py`** (padrão do `dossie.py` [visto: plugins/sw-brainstorming/skills/sw-brainstorming/scripts/dossie.py:235]):
`new --title … --onde projeto|pessoal [--raiz]`, `list`, `status <slug> <ideia> <estado>`, `handoff <slug> <ideia>`
(imprime o resumo da ideia e marca `passou`). `list`, `status` e `handoff` procuram nos dois lugares: `docs/ideas`
do repositório atual (se houver `.git`) e `~/ideas`; `--raiz` força um só. Slug que existe nos dois: sai com
código 2 pedindo `--raiz`.

**Passagem.** Sinais de que virou projeto: o dono descreve funcionalidades, pergunta "como faço", ou marca a ideia
como `pronta`. A skill pergunta; com o sim, chama a `sw-brainstorming` com o caminho do documento e o nome da ideia.
**Mudança na `sw-brainstorming`:** ao receber um documento de ideia, usa o que já foi decidido como "Exploração &
decisões" e não repete as perguntas; a descrição perde "bora pensar nessa ideia"
[visto: plugins/sw-brainstorming/skills/sw-brainstorming/SKILL.md:10] e ganha a fronteira: "ainda não sabe o que
fazer → sw-explore-ideas; já sabe o que quer, falta desenhar → sw-brainstorming". O modo "Explorar a fundo"
continua igual, com uma linha a mais: sem algo definido para construir, ofereça a `sw-explore-ideas`.

## Erro

Código 2 é intencional (o `dossie.py` sai com 1), igual ao erro de uso do argparse. Documento ou ideia que não
existe: `ideas.py` sai com código 2 e diz o que existe. Estado inválido: lista os válidos.
`--onde projeto` fora de um diretório com `.git`: sai com código 2 sugerindo `--onde pessoal`.

## Testes

- `test_ideas.py`: `new` nos dois lugares (com `--raiz` em diretório temporário), nome do arquivo, documento com o
  modelo; `list` com estados; `status` válido e inválido; `handoff` imprime o resumo e marca `passou`; erros com código 2.
- `test_skill_md.py`: a regra de qualidade, os 4 tipos de pergunta, a regra de privacidade da busca e a passagem com
  o sim estão escritos; a fronteira aparece nas duas descrições.
- Na suíte da `sw-brainstorming`: a descrição tem a fronteira e não tem mais "bora pensar nessa ideia"; o SKILL.md
  explica como receber o documento de ideia.
- Depois de pronta: `sw-skill-test` (disparo) com frases das duas skills.

## Não-objetivos

Escrever spec, plano ou código; implementar; plano de negócio formal; técnicas nomeadas de ideação.

## Restrição de simplicidade

SKILL.md + 1 reference + 1 script stdlib. Nada de banco, índice ou cache; o documento em Markdown é a fonte.

## Appetite

Um dia; tamanho M (uma entrega: a skill, mais o ajuste na `sw-brainstorming`). Publicação: `sw-explore-ideas`
0.1.0 com `CATEGORY=productivity` e `sw-brainstorming` com `BUMP=minor`, cada uma com linha no CHANGELOG.

## Decisões

- **Skill própria com script** [usuário: abordagem A], e não modo dentro da `sw-brainstorming` (incharia uma skill
  que termina sempre em spec) nem só instruções (formato varia e retomar fica frágil).
- **Pasta `ideas`, dois lugares** [usuário]: projeto dentro dele; solta fora de repositório, para não vazar em
  repositório público.
- **Passagem pergunta antes** [usuário], nem automática nem ausente.
- **Nome `sw-explore-ideas`** [usuário].

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Ideia solta nunca é gravada dentro de um repositório | teste: `new --onde pessoal` com cwd num repo grava em `~/ideas` (ou `--raiz`), não no repo |
| As descrições das duas skills não disputam a mesma frase | `sw-skill-test`: frases de exploração não disparam a `sw-brainstorming` e vice-versa |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| A fronteira nas descrições basta para o roteador escolher certo | as duas disparam, ou nenhuma | `sw-skill-test` de disparo com ~14 frases, ao fim |
| O agente segue a regra "1 fato com link + 1 pergunta nova" sem virar lista de links | rodadas longas e chatas | rodada de teste real com o dono numa ideia dele |

## Decisões da execução

- A fronteira de disparo se confirmou: dois juízes acertaram 14/14 frases antes e depois de gravar as descrições.
- O `ideas.py` ficou mais tolerante do que o spec pedia: `<doc>` aceita o caminho que o `new` imprime, `<ideia>` aceita o
  título, a linha de estado pode ter anotação depois do estado, e a seção da ideia acaba no próximo `##` (achados do
  code review).
