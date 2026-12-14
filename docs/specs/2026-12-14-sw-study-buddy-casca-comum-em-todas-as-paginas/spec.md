---
titulo: sw-study-buddy: casca comum em todas as páginas
slug: 2026-12-14-sw-study-buddy-casca-comum-em-todas-as-paginas
criado: 2026-12-14
estado: concluido
---

# sw-study-buddy: casca comum em todas as páginas

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

Só o `estudo.html` tem o layout novo (painel Bento). O tópico e as 7 fichas montam outra casca
[visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:222] [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_ficha.py:114]: barra sem o menu do painel, outro
seletor de tema, e a ficha sai na cor padrão [usuário].

**Outcome:** toda página (painel, tópico, fichas) usa a mesma casca, a **variação 1 "Um menu só"** do
mockup [usuário], com a cor do tema, e as fichas do tema aparecem num item novo do menu, **Material** [usuário].

**Base de trabalho:** a cópia local da skill, que tem mudanças de 2026-12-13 ainda não publicadas: fonte Plus
Jakarta (`theme.py`, `blocos.md`), a ficha já com barra lateral `.side` só com marca, "← Painel do tema",
botão de tema e índice, e o `aside` do tópico como cartão [visto: referencias/base-local.txt:2]. Elas entram
neste trabalho; a casca nova substitui essas barras.

## Design

- **`scripts/casca.py` + `scripts/casca.css` (novos).** `casca.barra(tema, ativo, lado, raiz)` devolve o HTML
  da barra: marca, menu de 7 itens (Painel, Trilha, Revisões, Provas, Diário, Glossário, Material), a parte da
  página (`lado`), dias seguidos/XP e botão de tema. `raiz` é o prefixo do link (`""` no tópico, `"../"` na ficha).
- **Painel.** `painel.py` injeta a barra gerada por `casca.py`; o `painel.js` deixa de montar a barra
  (hoje monta, em `APP.innerHTML` [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/painel/painel.js:218]) e só liga eventos e atualiza
  `aria-current` e contadores. No painel os itens trocam a vista por dentro e gravam o `location.hash`; ao abrir,
  o painel lê o hash (`estudo.html#material`). Hoje `ir()` só troca por dentro [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/painel/painel.js:242].
- **Contadores fora do painel.** Tópico e ficha recebem no build um retrato do tema (`due` de cada revisão,
  `streak`, `xp`); um JS pequeno da casca conta as revisões vencidas pela data do navegador, como o painel.
  Revisão criada depois do build só aparece quando a página é regerada.
- **Vista Material.** `painel.py` lista os `.html` das pastas de fichas [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_ficha.py:122],
  **ignorando `*.src.html`**. Toda ficha nova grava `<meta name="sb-ficha">` com tipo, título e data de criação;
  para ficha antiga, sem a meta, o tipo vem da pasta (`SUBDIR` invertido), o título do `<h1>` (com
  `html.unescape`) e a data do arquivo. Busca e filtro por tipo. Com `meta.json` no `--dir`, o `build_ficha.py`
  regera o `estudo.html` no fim, para a ficha nova entrar no Material na hora.
- **Cor e nome do tema na ficha.** Com `meta.json` no `--dir`, valem o `accent` e o `title` dele (sobrepõem
  `--accent`/`--tema`). Sem `meta.json` é dúvida avulsa: **casca enxuta** (índice e botão de tema), com
  `--accent`/`--tema` como hoje [usuário].
- **Por página.** Tópico: Trilha ativo, trilha do módulo na lateral (do `meta.json`), Anterior/Próximo e botões
  de copiar. Fichas: Material ativo (prova: Provas), índice "Nesta página". O miolo por tipo é **só CSS e JS
  sobre o markup que o fragmento já tem** (`.flashcard` vira cartão que vira, `.exam-score` vira o círculo da
  nota, `.exam-list` ok/erro vira a lista de questões, glossário ganha busca); nenhum dado novo é lido.
- **Largura total.** O conteúdo ocupa toda a largura da tela [usuário].
- **`scripts/regerar.py --dir <tema>` (novo).** Tópicos: `build_study_page.build(d)` a partir de
  `topicos/NN.html`. Fichas: reescreve **o mesmo arquivo** e devolve a data original com `os.utime`. O conteúdo
  vem do `<mesmo-nome>.src.html` quando existe; senão, de `<div class="top">`
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_ficha.py:95], já com os `id="sec-N"` dos `<h3>` removidos, para o `_sections()` não
  duplicar o id. O glossário é refeito do `glossario.json`, como hoje.
- **Entregáveis.** `SKILL.md` (Material, cor do tema, `regerar.py`), `make sync BUMP=minor`, `CHANGELOG.md`.
- Mockup: `referencias/casca-topico.png`, `referencias/casca-trilha.png`, `referencias/casca-flashcards-escuro.png`.

## Erro

- Ficha antiga sem `.src.html` e sem `<div class="top">`: o `regerar.py` pula, lista no fim e não apaga nada.
- `meta.json` ausente ou inválido: casca enxuta com a cor padrão.

## Testes

Pytest em `tests/`. Casos:
- a barra vem de `casca.py` nos três geradores;
- o item ativo do menu bate com o tipo de página;
- a ficha com `meta.json` usa o accent dele, e sem ele sai a casca enxuta;
- o Material lista as fichas e ignora `.src.html`;
- o `regerar.py` preserva o texto do `.top`, o nome do arquivo e o mtime, sem id duplicado.

`test_painel.py` exige `.b-nav` e será atualizado para a casca nova. No fim, conferência no navegador de 320 a
1920 px, no claro e no escuro.

## Não-objetivos

- Mudar o conteúdo das páginas ou dos fragmentos, o `review.py` e o formato do `meta.json`.
- Agrupar os flashcards por vencimento (o mockup ilustrava; exigiria dados novos).
- Botões que gravam dados: continuam copiando pro chat.
- Painel geral de todos os temas e pasta própria para dúvidas avulsas.

## Restrição de simplicidade

Uma casca, um CSS. Sem framework, sem build, sem servidor; páginas continuam abrindo como arquivo.

## Appetite

Uma sessão de execução, em 3 batches.

## Decisões

- **Casca compartilhada (A).** Contexto: três geradores com cascas diferentes. Decisão: módulo comum.
  Descartadas: tudo dentro do `estudo.html` (arquivo cresce com o tema, ficha perde página própria);
  copiar o CSS (as cópias voltam a divergir). Consequência: `painel.css` e `painel.js` encolhem.
- **Variação 1 "Um menu só".** Descartadas: trilho e gaveta; menu no topo [usuário].
- **Contadores pelo retrato do build.** Descartada: ler `meta.json` em tempo real (página aberta como
  arquivo não lê outro arquivo). Consequência: revisão nova só aparece fora do painel depois de regerar.

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Uma casca | a marcação da barra (`class="casca"`) só aparece em `casca.py`; grep em `painel.py`, `painel.js`, `painel.css`, `build_study_page.py`, `build_ficha.py` = 0 |
| Nada estoura | em 320, 390, 768, 1280 e 1920 px, `scrollWidth <= innerWidth` em todas as páginas |
| Regerar não perde conteúdo | texto de `.top`, nome do arquivo e mtime iguais antes e depois, em todas as fichas do tema de teste |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| O conteúdo de toda ficha antiga sai inteiro de `<div class="top">…</div>`, mesmo com divs aninhadas | alto | spike: extrair de fichas reais e de fixture com divs aninhadas e comparar o texto |
| Hash na URL abre a vista certa do painel aberto como arquivo | médio | abrir `estudo.html#material` via `file://` no navegador |
| Toda ficha nova passa pelo `build_ficha.py` com `--dir` do tema | baixo | conferir os fluxos do `SKILL.md` que geram ficha |

## Decisões da execução

- **Nome e cor da avulsa lidos da própria página.** O `regerar.py` tira o nome (`.c-marca b`, ou `.marca b` na ficha
  antiga) e a cor (`--accent-base`) da página que vai reescrever. A meta `sb-ficha` continua só com título e data.
- **Painel só com `meta.json` válido.** O `build_ficha.py` e o `regerar.py` regeram o painel quando `casca.tema_de` lê
  o `meta.json`; arquivo quebrado dá a casca enxuta e o comando termina sem erro.
- **Glossário sem `glossario.json` é pulado** e entra na lista do fim, em vez de encerrar o `regerar.py` no meio.
- **Hash só com vista própria.** O painel usa `Object.hasOwn` para o endereço: `#constructor` abre o painel.
- **Limpeza fora do plano, aprovada:** `.topline`, `.logo`, `setTheme` e a leitura de `sb-nav` saíram do `theme.py`,
  e o `painel.css` perdeu os `@media` vazios e as regras repetidas.
