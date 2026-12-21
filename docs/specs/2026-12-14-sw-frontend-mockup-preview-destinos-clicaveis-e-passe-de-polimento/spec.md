---
titulo: "sw-frontend-mockup-preview: destinos clicáveis e passe de polimento"
data: 2026-12-14
estado: concluido
---

# sw-frontend-mockup-preview: destinos clicáveis e passe de polimento

## Objetivo & outcome

O mockup chega cru e com botões que não levam a nada, e o dono pede "mais bonito" e "tudo clicável" a cada
rodada [usuário]. Depois desta mudança, o primeiro render já vem com acabamento de produto, na tela inteira, e
toda ação leva ao seu destino; a skill prova isso antes de entregar a URL, sem abrir janela de browser.

## Exploração & decisões

- **Problema enquadrado:** a própria skill pede o mockup cru. Ela manda não caprichar ("Não gaste esforço
  'caprichando' no HTML do mockup") [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md:46], trata
  interatividade como opcional [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md:359] e o preview
  abre em 1280 px com moldura e painel aberto [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:369].
- **"Lindo" para o dono:** produto SaaS polido, vivo e clicável; pode ser ousado, sempre com acabamento [usuário].
- **Descartado:** kit de componentes pronto no harness e arquivo de gosto (o dono não escolheu); fixar como as 3
  variações se dividem ("o mockup pode ser qualquer coisa": o que vale para todas é o polimento) [usuário].
- **Os 151 testes atuais passam**; o que incomoda é comportamento, não código quebrado.

## Arquitetura

Três mudanças, cada uma testável sozinha:

1. **SKILL.md** (comportamento): sai o "não capriche" e entra "o mockup é a vitrine: acabamento de produto em
   qualquer variação". Antes de montar, a skill lista as ações de cada tela; cada uma ganha destino real (tela,
   gaveta, modal ou aba), 1 nível; o que iria além vira toast "próxima tela: …". O passo 5b (hoje opcional e
   perguntado) [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md:449] vira o **passe de polimento
   obrigatório**: `checar.py` + fotos headless, corrige e confere de novo uma vez, sem perguntar.
2. **Harness:**
   - roteador simples: `data-ir="x"` mostra `[data-tela="x"]` da mesma variação; `data-abre="y"` abre
     `[data-gaveta="y"]` ou `[data-modal="y"]`; o fundo fecha; **Esc** fecha a gaveta ou o modal aberto e, sem
     nenhum aberto, segue o comportamento de hoje (sair do Comentar) [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:1250];
   - `mkToast(texto)`: o toast do mockup (elemento `#mk-toast`), usado também para "próxima tela: …";
   - largura padrão "total": o `salvarEstado()` passa a tratar `full` como o padrão (hoje é `desktop`)
     [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:1229] e desligar o "Livre" volta para `full` (hoje `desktop`) [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:776];
   - painel lateral fechado na primeira visita; a escolha lembrada em `localStorage('hz-painel')` continua valendo
     [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html:1276];
   - barra: abas · 4 larguras · tema · menu **⋯** (Comparar, Largura livre, Comentar, Detector) · painel. O ponto
     no ⋯ repete o estado do detector; o `#hz-ponto-detector` do painel continua. Ids e atalhos (C, L, K, P, T,
     1-4) não mudam;
   - modo `?checar=1` (abaixo).
3. **`scripts/checar.py`** (novo): roda `google-chrome --headless=new --dump-dom` em 390, 1280 e 1920 px sobre
   `?checar=1` e lê o resultado gravado em `document.body.dataset.checagem`.

### Modo `?checar=1`

Esconde a casca e, para cada variação, clica **só dentro de `section.variation`** em tudo que é clicável e
ainda não foi testado (`a`, `button`, `[role=button]`, `[role=tab]`, `[data-ir]`, `[data-abre]`, `summary`,
`input[type=checkbox|radio]`). Repete em rodadas até não sobrar clicável novo visível. O estado **não** volta ao
inicial entre cliques: o menu que continua visível leva de volta às telas, e o que não foi alcançado vira aviso.

- **Vivo:** o clique mudou alguma destas coisas: registro do `MutationObserver` da variação (atributos, filhos,
  texto); `checked`, `value` ou `open` de qualquer controle da variação (checkbox e radio nativos contam); o hash;
  o contador do `mkToast`; ou disparou um dos eventos interceptados abaixo.
- **Já ativo, não testado:** item com `aria-selected="true"`, `aria-current`, `aria-pressed="true"` ou `checked`
  no momento do clique (clicar na aba já aberta não precisa mudar nada).
- **Morto:** nenhuma das mudanças acima. **Não alcançado:** nunca ficou visível. Pula `disabled` e
  `data-checar="ignorar"`.
- **Interceptado no modo de checagem** (conta como vivo e não derruba o laço): `submit` de formulário
  (`preventDefault`), `alert`/`confirm`/`prompt` e `window.open` substituídos por funções que só contam, e link com
  `href` real ou `target=_blank` (`preventDefault`).

**Largura**, medida em cada janela:
- **Estouro (falha):** algum elemento visível da variação termina além da largura da janela (`right > innerWidth + 1`),
  fora de um contêiner com rolagem própria (`overflow-x: auto|scroll`).
- **Estreito (aviso, não reprova):** em 1920 px, a faixa entre o ponto mais à esquerda e o mais à direita de
  texto, imagem, ícone e controle visíveis (fundos não contam) cobre menos de 80% da janela.

## Fluxo de dados

`checar.py index-url` → 3 chamadas ao Chrome → JSON por largura → saída:

```
v2 · Trilha: 2 cliques mortos — "Ver todos" (.card a), "Exportar" (#exportar)
v3 · 390px: passa da tela em .tabela (612px > 390px)
aviso · v1 · 1920px: conteúdo usa 61% da largura (mínimo 80%)
aviso · v2 · não alcançado: "Salvar rascunho" (#rascunho)
```

Saída **0** sem falha (avisos não reprovam) · **2** há clique morto ou estouro · **1** não conseguiu rodar (sem
Chrome, URL fora do ar), como o `detectar.py`. Na janela de 390 px, se o spike mostrar que o Chrome headless não
respeita `--window-size=390`, o `checar.py` usa o `?vw=mobile` do próprio harness.

## Erro

Sem Chrome: `checar.py` sai 1 e a skill avisa que o passe ficou sem prova automática, e não o pula em silêncio.
Clique que navegaria ou recarregaria a página é interceptado no modo de checagem (lista acima) e conta como vivo.

## Testes

- Página plantada com 1 botão morto, 1 vivo, 1 escondido numa gaveta (alcançado só depois de abrir), 1 tabela
  larga, 1 `data-checar="ignorar"`, 1 checkbox nativo sem JS, 1 aba já ativa e 1 botão de `submit` num formulário:
  o `checar.py` acusa como falha exatamente o morto e a tabela, e sai 2.
- Roteador: `data-ir` troca a tela; `data-abre` abre a gaveta; Esc fecha.
- Harness: abre em "total" com o painel fechado; o ⋯ contém os 4 controles e o ponto reflete o detector.
- Os 151 testes atuais seguem passando sem mudança (nenhum confere a posição dos botões; o de largura total já
  passa `?vw=desktop` explícito). Entram testes para `full` como padrão, o Livre voltando a `full` e o menu ⋯.
- Nenhum teste abre janela: todos usam Chrome headless, como hoje
  [visto: plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py:72].

## Não-objetivos

Kit de componentes pronto no harness; arquivo de gosto do dono; mudar as perguntas do início; mudar as regras do
detector; navegação com mais de 1 nível; usar o Playwright MCP (abre janela e atrapalha o dono) [usuário].

## Restrição de simplicidade

Sem dependência nova: só Python da biblioteca padrão e o Chrome já usado pelos testes. O roteador cabe em poucas
linhas de JS no harness. SKILL.md com cerca de 250 linhas; o detalhe vai para `references/` (knobs, detector,
painel de Direção e fontes, `DESIGN.md`, aplicar no código e fidelidade, vocabulário de refino). O dono pediu a
SKILL.md enxuta [usuário]; o conteúdo é **movido** para `references/`, não reescrito, e isso é um batch próprio.

## Appetite

Uma sessão de execução, em 4 batches: spike + `checar.py`; roteador e casca do harness; SKILL.md (comportamento);
SKILL.md enxuta (mover para `references/`).

## Decisões

| Contexto | Decisão | Alternativas descartadas | Consequências |
|---|---|---|---|
| Provar cliques sem janela | Modo `?checar=1` no harness + `--dump-dom` | Node + playwright-core (instala ~10 MB); Playwright MCP (abre janela) | Zero instalação; o teste roda dentro da página |
| Profundidade dos destinos | 1 nível + toast "próxima tela" | Fluxo inteiro; só o caminho principal | Mockup completo sem crescer sem fim |
| Barra pesada | Menu ⋯ com 4 controles | Remover funções | Nada se perde; ids e atalhos iguais |
| Primeiro render | Passe obrigatório e sem pergunta | Auto-conferência opcional (hoje) | Entrega demora alguns segundos a mais |

## Restrições verificáveis

- `checar.py` sobre a página plantada: exatamente 2 falhas (1 morto + 1 estouro), saída 2.
- Página do harness sem parâmetros abre com `data-vw="full"` e o painel fechado.
- `wc -l SKILL.md` ≤ 300.
- Suíte da skill inteira verde.

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| `--dump-dom` com `--virtual-time-budget` espera o loop assíncrono de cliques terminar | alto | Spike: página com 20 botões e `await` entre cliques; conferir o JSON completo no DOM |
| `MutationObserver` + `checked`/`value`/`open` + hash + toast pegam toda ação real | médio | Casos plantados no teste; clique que só muda `:focus` deve contar como morto |
| Clicar sem voltar ao estado inicial alcança quase tudo (menus seguem visíveis) | médio | Rodar nos mockups desta sessão e contar os "não alcançados" |
| 80% da largura em 1920 px é um bom limite para "não está estreito" | médio | Rodar nos mockups desta sessão (painel Bento e casca) e ver se passam |

## Decisões da execução

- **Suposições validadas.** O `--dump-dom` espera o laço de cliques com `--virtual-time-budget` alto (180000);
  em 390 px a janela mínima do headless é 500, então o `checar.py` mede com `&vw=mobile`. Nas rodadas reais,
  0 "não alcançados" e cobertura de 0,89 a 0,97 nas três larguras: o limite de 80% em 1920 px ficou.
- **Laço de cliques refeito na rodada real.** O que um clique revela (gaveta, modal, linhas filtradas) é testado
  antes de seguir; o botão já ativo não conta como testado; gaveta ou modal aberto vem antes da página embaixo;
  `data-ir` sem tela é botão comum. O `hidden` do roteador vence o `display` do mockup.
- **Largura total é de borda a borda** (padding 0 na moldura), achado nas fotos.
- **Code review:** link de enfeite (`javascript:`, `href` vazio) é clique morto; gaveta e modal abrem na faixa
  visível; a largura é medida de novo a cada clique que muda algo.
- **Fora do plano, com o sim do dono:** regra `moldura-de-enfeite` no detector (bordas de IA) e o README trocou o
  Playwright pelo Chrome headless no setup opcional.
- **Pendências, sem correção:** (1) `borda-lateral-colorida` acusa seta e divisor desenhados com borda;
  (2) o `checar.py` quebra em mockup que redesenha listas e diz "harness antigo" quando o tempo acaba.

## Revisões do spec

- **2026-12-21** — 0.9.1: limpeza de duplicação (11 repetições, ~67 linhas a menos) e 3 contradições corrigidas — o painel se chama Telas do fluxo (era Ir para a tela nos docs), sem tokens não manda usar os defaults do harness, e os 4 defaults de IA ficam só no SKILL.md. Teste tests/test_sem_duplicacao.py segura cada regra no lugar canônico. Ver a tela atual pelo browser foi descartado pelo dono: o contexto e o código bastam.
