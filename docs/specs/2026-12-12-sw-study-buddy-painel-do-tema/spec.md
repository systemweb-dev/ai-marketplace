---
titulo: sw-study-buddy: painel do tema
slug: 2026-12-12-sw-study-buddy-painel-do-tema
criado: 2026-12-12
estado: concluido
---

# sw-study-buddy: painel do tema

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

Hoje o `estudo.html` de um tema só redireciona para o tópico atual
[visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:226] e
[visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:375]. Quem volta a um tema
parado não vê onde parou, o que venceu de revisão nem quanto falta.

**Outcome:** o `estudo.html` vira o **painel do tema**, no desenho "Bento" aprovado no mockup
[usuário]: abrir o tema mostra, num relance, o tópico para continuar, o progresso da trilha e as
revisões vencidas, e cada página do painel funciona por clique, sem servidor.

## Exploração & decisões

- **Problema enquadrado:** o tema não tem porta de entrada; o estado (revisões, fracos, streak)
  só aparece como chips na barra lateral da apostila [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:242].
- **Ângulos levantados:** painel por tema, painel geral de todos os temas, os dois. Escolhido:
  **um painel por tema** [usuário].
- **Essencial na primeira tela** [usuário]: continuar de onde parei, progresso da trilha,
  revisões e pontos fracos. Provas, streak e XP são secundários.
- **Escopo:** só o painel; abertura mais curta, trilha sem conteúdo adiantado e testes de todos
  os scripts ficaram de fora [usuário].
- **Direção visual:** seis variações em três rodadas; venceu a **Bento** (mosaico com menu
  lateral, fonte Plus Jakarta Sans, abre no claro com botão de tema) [usuário]. O mockup ficou só
  no scratchpad da sessão: ele usa o conteúdo real de um tema de estudo e não entra no git.

## Design

### Layout (o desenho aprovado, para reproduzir sem o mockup)

- **Casca:** menu lateral de 250 px (cartão branco flutuante, `position: sticky`, marca do tema no
  topo, 6 itens com ícone SVG de traço, contador em pílula na Trilha `1/37` e em Revisões, streak no
  rodapé); conteúdo à direita. Abaixo de 860 px o menu vira barra no topo com rolagem horizontal.
- **Página Painel:** grade de 12 colunas, espaço de 14 px. Linha 1-2: tópico atual `span 8` (cartão
  cheio na cor de destaque, número do tópico grande e translúcido ao fundo, botão "Abrir o tópico")
  e anel de progresso + barras por módulo `span 4`. Linha 3: revisões vencidas `span 5`, pontos
  fracos `span 3`, streak/XP/provas `span 4`. Linha 4: grade de dias `span 12`. Abaixo de 980 px
  tudo vira `span 12`.
- **Demais páginas:** cabeçalho (rótulo, título grande em 800, uma frase) e cartões de canto 20 px
  sobre o mesmo fundo. Fonte única Plus Jakarta Sans (400 a 800); cores de `theme.TOKENS`, claro e
  escuro; abre no claro, com botão de tema no menu.

### Páginas (menu lateral, uma visível por vez)

| Página | O que mostra | Ações |
|---|---|---|
| Painel | as células do layout acima | cada célula leva à página dela; dia da grade mostra o que houve |
| Trilha | 4 números (feitos, agora, faltam, revisões na fila), filtros Todos/Feitos/Agora/Faltam, busca, um cartão por módulo | tópico abre a página Tópico do painel |
| Revisões | um cartão por vez (pergunta → vira → resposta), agenda com `reviews[].due`, "como funciona" 1/2/4/8 | Acertei / Errei / Revisar com o tutor |
| Provas | um cartão por módulo, bloqueado até o módulo fechar; feito mostra `score/total` e os conceitos de `missed` | liberada sem nota → Fazer a prova |
| Diário | streak, melhor, XP, dias; grade de 26 semanas; uma linha por dia de `log`, com o que houve | nenhuma |
| Glossário | termos de `glossario.json` com definição e tópico de origem, com busca | termo abre a página Tópico do painel |
| Tópico | trilha de navegação, estado, tempo de leitura e os subtítulos (`<h3>`) do tópico, anterior/próximo dentro do painel | Marcar como concluído, Pedir explicação; "Abrir a apostila" só quando `topico-N.html` existe |

- **Tópico ainda não escrito** (sem `topicos/NN.html`, que é o caso normal dos pendentes
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:305]): a página Tópico mostra título, módulo e "ainda
  não escrito", sem tempo nem subtítulos, e a ação vira "Começar por este tópico" (copia pro chat).
- **Só o resumo entra no painel:** do fragmento do tópico vão o tempo de leitura
  (`_reading_time`, [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:238]) e os `<h3>`; o texto inteiro fica
  na apostila. É o que segura o limite de tamanho.
- Tema vazio (nenhum tópico feito, nada no histórico) tem estado próprio em cada página, com o
  primeiro passo em destaque.

### Ações que mudam dados: copiam pro chat

O painel é HTML estático e não grava no `meta.json` [usuário]. As ações de dado copiam um pedido
pronto, no mesmo padrão `copiar pro chat` das fichas
[visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_ficha.py:147]. Navegação, filtros, busca, cartão que vira e tema
claro/escuro funcionam na página. Os pedidos e o que o tutor faz com cada um viram uma seção nova
do `SKILL.md`, **"Pedidos vindos do painel"**, porque hoje o `SKILL.md` não trata nenhum deles:

| Botão | Texto copiado | O tutor faz |
|---|---|---|
| Marcar como concluído | `Painel: concluí o tópico 02 de <tema>` | `status` do tópico vira `done` e o próximo vira `current` no `meta.json`; `review.py add` + `activity --xp 10`; build ([visto: plugins/sw-study-buddy/skills/sw-study-buddy/SKILL.md:142]) |
| Começar por este tópico | `Painel: quero começar o tópico 07 de <tema>` | o tópico vira `current`; escreve o conteúdo; build |
| Acertei / Errei | `Painel: revisei "<conceito>" e acertei` (ou `errei`) | `review.py ok` / `fail`; build |
| Revisar com o tutor | `Painel: me revisa "<conceito>"` | faz a pergunta no chat, depois `ok`/`fail` |
| Fazer a prova | `Painel: quero a prova do módulo 1` | aplica a prova, `review.py exam`; build |
| Pedir explicação | `Painel: me explica o tópico 02 de <tema>` | modo Explicar |

**Atualização:** servido pelo servidor da sessão, o painel recarrega sozinho no build, como a
apostila ([visto: plugins/sw-study-buddy/skills/sw-study-buddy/SKILL.md:195]); aberto como arquivo, recarrega com F5. O painel usa só
`theme.TOKENS` e o próprio CSS/JS: não usa `theme.head()` nem `theme.JS`, que puxam highlight.js
de CDN. O botão de copiar tenta `navigator.clipboard` e, se falhar, `document.execCommand('copy')`.

### Dados novos no `meta.json` (só o `review.py` escreve)

- **Histórico:** `meta["log"] = [{"dia": "2026-10-01", "xp": 10, "eventos": ["tópico 02 concluído", "revisou acoplamento: acertou"], "nota": "..."}]`,
  uma entrada por dia [usuário]. Quem grava é o `streak_bump`, que toda ação que conta como dia de
  estudo já chama ([visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/review.py:41]): `add`, `ok`, `fail`, `done`, `exam` e
  `activity` acrescentam um evento curto e somam o XP do dia, então a grade bate com o streak.
  `--nota` é opcional em qualquer ação e substitui a nota do dia. Tema antigo sem `log` mostra só
  o dia de `streak.last` na grade.
- **Cartões:** `add` e `fail` aceitam `--pergunta` e `--resposta` [usuário]; num conceito que já
  existe, texto novo substitui, ausente preserva. Revisão sem texto mostra o conceito e "Revisar
  com o tutor". Os argumentos novos são opcionais: quem já chama o script continua funcionando.

### Onde mexe

- `scripts/build_study_page.py`: troca o `REDIRECT` pelo painel, chamando `painel.py`; a apostila
  (`topico-N.html`) não muda, e o link `estudo.html` que ela já tem passa a levar ao painel
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:155].
- `scripts/painel.py` (novo): monta o HTML do painel a partir do `meta.json`, do `glossario.json`
  e dos fragmentos dos tópicos (só tempo e `<h3>`), com os dados como JSON embutido.
- `scripts/review.py`: `log` no `streak_bump`, `--nota` em todas as ações, `--pergunta`/`--resposta`
  no `add` e no `fail` [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/review.py:114].
- `SKILL.md`: o painel como porta de entrada e a seção "Pedidos vindos do painel";
  `references/retention.md`: os argumentos novos e o `log`.
- `tests/test_painel.py` e `tests/test_review.py` (novos).

## Testes (pytest)

A skill não tem testes hoje. Entram `tests/test_painel.py` e `tests/test_review.py`:
- painel com tema parado: tópico atual, contagem de revisões vencidas e de feitos corretos no JSON embutido;
- painel com tema vazio: sem erro, estado vazio presente;
- cada ação do `review.py` grava um evento no `log` do dia, e duas ações no mesmo dia somam numa entrada só;
- `--pergunta`/`--resposta` gravadas, substituídas e preservadas como descrito, e lidas pelo painel;
- tópico sem conteúdo aparece como "ainda não escrito", sem link para a apostila;
- tema antigo, sem `log` nem textos de revisão, gera o painel sem erro;
- texto do tema com `<script>` sai escapado no HTML.
Conferência visual no navegador, claro e escuro, desktop e celular, antes de fechar.

## Não-objetivos

- Painel geral de todos os temas.
- Gravar no `meta.json` pelo navegador ou servidor local.
- Mudar a abertura da sessão, a geração da trilha ou o visual da apostila (`topico-N.html`).
- Gerar conteúdo de tópico, prova ou glossário: o painel só mostra o que já existe.

## Restrição de simplicidade e appetite

Um script novo (`painel.py`), mudanças pequenas em `build_study_page.py` e `review.py`, a seção
nova do `SKILL.md`, o `retention.md` e dois arquivos de teste. Sem dependência nova, sem
framework de front, sem servidor. Appetite: uma sessão de execução.

## Decisões

| Contexto | Decisão | Alternativas descartadas | Consequência |
|---|---|---|---|
| Painel estático não grava | ações de dado copiam pro chat [usuário] | servidor local que grava via `review.py` | painel funciona aberto como arquivo; o dado só muda pelo tutor |
| Diário precisa de histórico | `meta["log"]` gravado no `streak_bump` do `review.py` [usuário] | tirar o Diário; gravar só no `activity` | toda ação de estudo aparece na grade; temas antigos mostram histórico parcial |
| Cartão precisa de texto | `--pergunta`/`--resposta` no `add` [usuário] | só o nome do conceito | revisões antigas ficam sem verso |
| Onde mora o painel | `estudo.html` vira o painel [usuário] | `painel.html` separado | quem abre o tema sempre vê o painel |

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Sem rede para funcionar | o HTML só pede a fonte ao Google Fonts (nenhum outro `src`/`href` externo); sem ela, cai na fonte do sistema |
| Página leve | `estudo.html` de um tema de 50 tópicos abaixo de 150 KB |
| Sem regressão da apostila | `topico-N.html` gerado byte a byte igual antes e depois, com o mesmo `meta.json` |
| Seguro | todo texto vindo do `meta.json` sai escapado (teste com `<script>`) |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| `navigator.clipboard` funciona em página aberta como `file://` | médio | abrir o painel gerado no Chrome e no Firefox e copiar; se falhar, cair em `document.execCommand('copy')` |
| O tutor reconhece o pedido copiado e roda os comandos certos | médio | os pedidos começam com `Painel:` e a seção nova do `SKILL.md` lista cada um; conferir colando cada pedido numa sessão |
| JSON embutido de um tema grande cabe no limite de 150 KB | baixo | gerar com um `meta.json` de 50 tópicos e medir |

## Decisões da execução

- **Copiar pro chat tem três camadas.** O spike da Task 1 não decidiu: o Chrome automatizado não simula clique de verdade, então `navigator.clipboard` e `execCommand` falham lá. O painel tenta os dois e, se nenhum der, abre uma caixa com o texto já selecionado para copiar com Ctrl+C.
- **"Hoje" é o dia em que a página abre, não o do build.** O `dados()` ainda calcula `vencida` com a data do build, mas o JS recalcula ao abrir. Aberto dias depois de gerado, o painel mostra o que venceu nesse intervalo, que é o caso para o qual ele existe.
- **O painel se recarrega sozinho no build.** Como ele não usa `theme.JS` (que traz o highlight.js da CDN), ganhou o mesmo `HEAD` + `Last-Modified` da apostila no próprio `painel.js`. Só roda servido por http; aberto como arquivo, fica parado.
- **Números do `meta.json` e do `glossario.json` viram número no `dados()`.** Tópico, módulo, nota, total, falhas, XP e streak que vierem como texto viram 0 (ou o padrão do campo); datas fora do formato `AAAA-MM-DD` viram vazio; estado fora de `done/current/pending` vira `pending`. O JS monta HTML com esses valores, e o spec pedia texto escapado em tudo; o `pad()` do JS também escapa, como segunda proteção.
- **A troca dos marcadores do modelo é uma passada só.** Um título com `%%JS%%` injetava o JS dentro dos dados e deixava o painel em branco.
- **`activity` grava evento vazio** e só soma XP e a nota do dia; quem grava o `log` é `registrar()`, chamado ao lado do `streak_bump` em toda ação.
- **"Como funciona" fica sempre na página Revisões**; os pontos fracos entram num cartão próprio abaixo dele.
- **Larguras:** as regras do Bento contam o menu lateral (corte em 1200 px), e no celular o menu vira grade de 3 colunas. Conferido nas 7 páginas, de 320 a 1920 px, sem transbordar nem cortar botão.
