---
titulo: "sw-codebase-guide: estrutura e conexões"
data: 2026-12-12
estado: concluido
---

# sw-codebase-guide: estrutura e conexões (v0.17.0)

Caminho da skill no repo: `plugins/sw-codebase-guide/skills/sw-codebase-guide/` (abaixo, `P/`).

## Objetivo & outcome

Quem recebe um projeto abre o `readme.html` e entende, em minutos e sem ler código: como as pastas se
organizam, qual o papel de cada uma, como elas se ligam, quais classes são centrais, que padrões o
código segue e o que cada arquivo faz. Clica em qualquer pasta, ligação ou arquivo e vê o detalhe e o
próprio código. [usuário]

**Outcome:** rodada num projeto PHP real de 277 arquivos (projeto A) com o `interpretation.toml`
vazio, o painel já mostra organização, conexões, fichas e padrões preenchidos pelos fatos. Hoje sai
vazio sem interpretação [usuário].

## O que muda

### 1. Cálculo: `P/scripts/lib/estrutura.py` (novo) grava a chave `estrutura` no inventário

- Função pura de `arvore`, `imports.arestas`, `stacks`, `superficie`, `julgamento.perigo` e da chave
  nova `arquivos` (abaixo). Roda depois do perigo, logo após o bloco do `julgamento` no `scan.py`. Sobe `VERSAO` [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/scan.py:23].
- **Aplicações:** cada pasta com manifesto. Manifesto aninhado fica na aplicação de cima. Arquivo
  fora de manifesto cai em "fora do grafo". Sem monorepo, uma aplicação só (a raiz).
- **Camadas:** começa nas pastas de 1º nível da aplicação. Uma pasta com mais de 30% dos arquivos
  da aplicação, mais de 12 arquivos e mais de 1 subpasta é aberta nas subpastas, até 3 níveis. Só
  conta código (`tree.eh_codigo`), sem teste (`judge.eh_teste`
  [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/judge.py:82]) e sem
  gerado [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/tree.py:92].
- **Ligações:** a soma das arestas por par de camadas, sem repetir o par (de, para) dentro de um
  arquivo. Hoje não há dedup [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/imports.py:273].
- **Papel**, decidido por aplicação e contado em arquivos de origem distintos:
  - **entrada:** usa e ninguém usa, ou é algo que a `superficie` reconhece;
  - **coração:** recebe 15% ou mais dos arquivos que importam algo na aplicação. Com 10%, o projeto A
    teve 6 pastas de coração;
  - **meio:** o resto;
  - **fora do grafo:** sem ligação nenhuma.
  "Reconhecida pela `superficie`" = algum arquivo da camada está na `superficie` com tipo `rota`,
  `job`, `comando` ou `agendado` (migration não conta).
- **Fichas:** as 10 classes mais importadas, mais as do mapa de perigo. Cada ficha tem camada,
  quem usa somado por camada, o que usa e o caminho.
- **Padrões:** detectados por herança (a classe base de 5 ou mais), sufixo de nome (`*Controller`,
  `*Middleware`, `*Service`, `*Repository`, `*Scheduler`), interfaces e traits (prefixo, pasta) e
  classes só com métodos estáticos. Cada padrão leva a evidência numérica e 2 arquivos de exemplo.
  Nome e texto são do agente (parte nova `padroes`, opcional). Sem texto, aparece só a evidência.
- **Por arquivo — quem lê o fonte é o `scan.py`**, que já abre cada arquivo para os imports. Ele
  grava a chave nova `arquivos`: `{caminho: {tipo, metodos: [[nome, linha]], doc, extends,
  implements, so_estaticos}}`. Os métodos saem por regex simples (PHP, Python, JS/TS). Linguagem sem
  leitor fica só com o tipo. `estrutura.py` e os padrões leem essa chave, sem disco.
- **Agendado:** `scheduler/`, `schedule/`, `cron/` e `crons/` entram em `CONVENCOES` como `agendado`.
  Hoje não entram [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/surface.py:14].
- Linguagem com menos de 70% de resolução: as ligações e as fichas dela viram lacuna, com o motivo.

### 2. PHP: referência do mesmo namespace sem `use`

`php.py` ganha `implicitos(texto)`: os nomes usados em `Nome::`, `new Nome`, `extends Nome` e
`implements A, B`, menos `self`, `static`, `parent` e o que já veio por `use`. Só vira aresta (origem
`mesmo_namespace`) se `dirname(origem)/Nome.php` existir no índice. O resto é descartado, fora da
taxa de resolução: o nome descartado não conta nem como resolvido nem como não resolvido. A aresta
`mesmo_namespace` conta como **resolvida**. A fórmula da taxa existe em 4 lugares e os 4 aprendem o
balde novo [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/judge.py:135] [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/build.py:493]
[visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/questions.py:185] [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/page.py:645]. Exemplo no
projeto A: `Empresa.php` usa `Cliente::` sem `use` e passa a ter essa aresta.

### 3. Documento humano: painel HTML (variação 1 do mockup, "Documento com sumário")

- **Ordem:**
  1. O que o produto faz.
  2. Como está organizado.
  3. Como as partes se conectam.
  4. Padrões do projeto.
  5. As classes centrais.
  6. Um percurso.
  7. Para mexer.
  8. Como rodar.
  9. Perguntas em aberto.
  10. Anexo "Detalhe técnico", fechado, com os blocos de hoje
      [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/render.py:192].
- **Organização:** um cartão por pasta, agrupado por papel. Cada cartão tem a explicação, uma barra
  de "usada por" (que não aparece nas entradas), as 3 pastas que ela mais usa e os 3 arquivos mais
  usados dela. A parte `mapa` do agente vira uma nota opcional de 1 ou 2 frases, e
  `review.py` deixa de exigi-la [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/review.py:58].
- **Conexões:**
  - setas com as 8 ligações mais fortes por aplicação, em 3 colunas (entrada → meio → coração), só
    para frente e com o número na saída;
  - matriz "quem usa quem" até 12 camadas, com os ciclos destacados.
- **Tudo clicável** (pasta, número da seta ou da matriz, ficha, caminho no texto) abre um painel
  lateral de até 52rem, com "Voltar" e Esc para fechar:
  - **Pasta:** papel, tipos de arquivo, o que é e como entra no sistema, números, e duas abas:
    Ligações (usa / quem usa) e Arquivos (um cartão por arquivo, com filtro).
  - **Ligação:** os números, o que é usado e quem usa.
  - **Arquivo:** tipo, "O que faz", "Quando entra em ação", "Cuidado ao mexer", números, um mini-mapa
    (quem usa → arquivo → o que usa) e os métodos.
- **Explicação de cada arquivo:** o agente escreve as 3 frases de todos os arquivos, pasta por pasta,
  a partir da ficha que o scan gera. Sai numa tabela nova `[[arquivo]]` no `interpretation.toml`
  (depois das `[[narrativa]]`), com `caminho`, `faz`, `quando` e `cuidado`, sem `evidencia`: o
  próprio arquivo é a evidência.
  - `caminho` fora da árvore: **recusa dura** no build (mesma camada que valida as partes hoje
    [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/build.py:92]).
  - Arquivo sem explicação: **só aviso** no `check.py`, com a lista do que falta.
  - Sem texto, o painel usa o comentário da classe ou uma frase estrutural, marcada como
    "calculado".
- **Partes do agente** (validadas em `PARTES`, `OBRIGATORIOS`, `ORDEM_DAS_PARTES` e `ANCORA`):
  - `padroes` vira uma parte nova de `[[narrativa]]`, opcional, com `texto`, `evidencia` e
    `padrao` (o id do padrão detectado, ex.: `heranca:Controller`). O build recusa `padrao` que não
    exista em `estrutura.padroes`.
  - `mapa` deixa de ser obrigatória no build, no `review.py` e no `page.py`. A ordem e a âncora
    continuam valendo quando ela vem.
  - Parte vazia some do documento humano e entra numa lista "Falta escrever" no fim. O texto "não
    escreveu esta parte" deixa de aparecer.
- **Modal de código:** "Ver código" abre o arquivo com números de linha, realce genérico (sem
  biblioteca), lista de métodos que pula para a linha, "Copiar" e "Abrir no editor" (`vscode://file/`).
  - O código vai embutido no HTML num `<script type="application/json">` e só é lido no primeiro
    clique [usuário: "Embutir tudo, sempre"]. Quem lê o fonte é o `render.py`, com o novo
    `--raiz` (padrão: o diretório atual). O inventário só guarda o nome do projeto, nunca a raiz.
  - "Abrir no editor" monta o `vscode://file/` no navegador, a partir do endereço do próprio HTML
    (`docs/project/` → raiz). Nenhum caminho absoluto é gravado no arquivo.
  - **Segredo:** mascara só o valor literal entre aspas ligado a um nome de segredo e os valores com
    forma de chave (`redact.FORMAS`). Não usar `redact.redigir` no código, porque ele quebra
    expressões: `$password = $this->request->post(...)` vira `***>request...`
    [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/lib/redact.py:114].
  - O modal avisa quantos valores escondeu.
- **Tema:** `--estilo` continua, com os valores `claro` (padrão) e `escuro`, que só escolhem o
  tema inicial. O botão troca em tempo de execução, na página e no painel. O PDF sai sempre claro.
  `brutalista` sai [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/scripts/render.py:35], e o bloco `.brutalista` do `style.css` é
  apagado [visto: plugins/sw-codebase-guide/skills/sw-codebase-guide/assets/style.css:182]. O SKILL.md é atualizado nas menções aos estilos.
- **Exportar:** PDF do documento (impressão do navegador, A4, sem painel nem modal), e PNG e SVG das
  setas.
- **Largura:** o conteúdo vai até 1680px e o sumário fixo fica à esquerda.
- **`readme.md`:** a mesma ordem; a matriz vira tabela, as setas viram lista, os padrões viram
  lista e as explicações dos arquivos entram num anexo "Arquivos", agrupadas por pasta. O
  `guide.md` ganha a tabela completa das camadas e das ligações.

### 4. SKILL.md enxuto

De 583 para cerca de 250 linhas. O detalhe por chave do inventário vai para
`P/references/inventario.md`, e as medições e o histórico vão para `P/references/por-que-assim.md`.

## Testes

- **`test_estrutura.py`:**
  - abertura adaptativa;
  - papel por aplicação (monorepo PHP + Vue);
  - fora do grafo;
  - lacuna abaixo de 70%;
  - fichas;
  - padrões;
  - dedup.
- **`test_php`:** os implícitos, `self`/`static` ignorados, descarte do que não resolve.
- **`test_surface`:** `scheduler/` vira `agendado`.
- **Redação do código:** os 3 casos (literal mascarado, expressão intacta, chave por forma).
- **Painel:** build e render com `interpretation.toml` vazio ainda preenchem organização, conexões,
  fichas e padrões. O modal não aparece no PDF.
- **Ajustes nos testes que vão quebrar:**
  - `test_skill_md` passa a olhar `references/inventario.md`;
  - `test_parity` passa a esperar 0 "não escreveu esta parte" e a lista "Falta escrever" com as
    partes vazias;
  - `test_review` deixa de exigir `mapa`;
  - `test_render` troca `brutalista` por `claro`/`escuro`.
- **`[[arquivo]]`:** caminho fora da árvore recusa; arquivo sem explicação só avisa.
- **Editor:** nenhum caminho absoluto no HTML gerado.
- A suíte atual (527 testes) continua verde.

## Restrições verificáveis

| Restrição | Como medir |
|---|---|
| Com a interpretação vazia, o painel do projeto A tem 4 seções de fatos preenchidas | teste de render, contando as seções |
| Nenhum segredo literal da fixture aparece no HTML; nenhuma linha de expressão muda | teste com fixture de segredos |
| `lib/estrutura.py` não lê arquivo do disco | teste: roda com um inventário em memória |
| O HTML não tem caminho absoluto da máquina | teste: grep por `/home/`, `/Users/` e pela raiz no HTML gerado |
| As setas não cruzam caixa nem têm número sobreposto | screenshot do projeto A e do B, conferido |

## Decisões

- **Painel = variação 1.** Contexto: mockup com 3 variações e dados reais. Decisão: documento com
  sumário e painel lateral largo. Descartadas: mapa no comando (imprime pior) e uma pergunta por vez
  (esconde o todo). Consequência: o PDF sai do mesmo HTML.
- **Código embutido.** Descartado: ler do disco no clique, que só funciona com o painel aberto dentro
  da pasta do projeto. Consequência: o HTML cresce com o projeto (cerca de 1 MB no projeto A).
- **Explicação de todo arquivo pelo agente.** Descartado: só os centrais. Consequência: a rodada
  fica mais longa em projeto grande, e o `check.py` acusa o que faltar.
- **Papel por aplicação.** No monorepo do projeto B, com papel global o frontend ficou sem coração.

## Não-objetivos

- Leitor PHP completo: chamada por string, DI e rota como string.
- Java, Go e C#.
- Regra de negócio.
- Servidor no painel.
- Destaque de sintaxe por linguagem.
- Teto de tamanho do HTML.

## Restrição de simplicidade

- Sem biblioteca JS: SVG e JS escritos à mão, como o `render.py` já faz.
- Os métodos saem por regex, sem parser.
- O mockup é referência visual. O código final segue `page.py` e `style.css`.

## Appetite

Uma rodada grande (8 a 12 tasks). Se apertar, o modal de código e a exportação PNG/SVG podem ficar
para a v0.18, e o resto não.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| A regra de 30%/12/3 níveis dá camadas legíveis em projetos de outra forma | organização ilegível (1 pasta gigante) | rodar em 3 projetos reais de stacks diferentes e contar camadas (alvo: 5 a 20) |
| O agente consegue escrever 3 frases para 300 arquivos numa rodada | rodada lenta ou cara demais | medir tempo e tokens no projeto A; se passar de 15 min, cair para "centrais pelo agente" |
| A máscara de literal não deixa passar segredo real | segredo publicado no HTML | rodar contra a fixture de segredos do `redact` e um `.env` de exemplo copiado para código |

## Rollout

Skill local, publicada com `make sync SKILL=sw-codebase-guide BUMP=minor`. O HTML gerado nunca entra
em repositório [usuário]. Para voltar atrás, reinstale a v0.16.0.

## Decisões da execução

- **O agente explica os arquivos centrais, não todos.** Medido: ~3 s por arquivo, 18 min num projeto de 353 arquivos e 31 min num de 621. O dono escolheu a lista `estrutura.explicar` (classes centrais, mapa de perigo, exemplos de padrão e até 3 portas de entrada por pasta): cerca de 50 arquivos, ~2,5 min. O resto mostra a frase calculada, rotulada como tal; o `check.py` só cobra os centrais.
- **A máscara do código tem duas formas explícitas:** nome de segredo + atribuição + literal, e constante MAIÚSCULA de segredo + vírgula + literal (`define`, `env`, `getenv`). Esconder todo literal depois do nome apagava mensagens de erro e argumentos de chamada.
- **O PDF tem versão própria:** clara, com o detalhe técnico aberto e sem o código embutido, montada só para a impressão. A impressão pelo navegador faz o mesmo com `beforeprint`.
- **A matriz fica com as 12 pastas mais ligadas** e diz quais ficaram de fora; o `readme.md` leva a tabela inteira.
- **Arquivo fora de qualquer aplicação** (monorepo, sem manifesto) aparece em "Como está organizado".
- **Regras do spike:** a corrente de pasta única desce sem gastar nível, e subpasta aberta com menos de 3 arquivos junta em `<pasta>/(outros)`.
