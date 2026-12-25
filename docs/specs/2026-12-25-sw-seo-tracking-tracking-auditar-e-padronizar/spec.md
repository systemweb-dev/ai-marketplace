---
titulo: sw-seo-tracking: tracking, auditar e padronizar
slug: 2026-12-25-sw-seo-tracking-tracking-auditar-e-padronizar
criado: 2026-12-25
estado: concluido
mapa: 2026-12-25-sw-seo-tracking-seo-e-tracking-de-marketing-padronizado
fatia: 1
---

# sw-seo-tracking: tracking, auditar e padronizar

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

[Mapa](../2026-12-25-sw-seo-tracking-seo-e-tracking-de-marketing-padronizado/spec.md) · fatia 1 de 4. As "Decisões que valem para todas as fatias" do mapa estão fechadas e não se repetem aqui.

## Objetivo & outcome

Criar a skill `sw-seo-tracking` com a primeira parte: num projeto web qualquer, achar os eventos de marketing, mostrar o que está fora do padrão e corrigir com o sim do dono. Resultado esperado: todo evento passa por um ponto só, com um nome só no código, chega a cada destino com o nome oficial dele e não leva dado pessoal.

A dor é real: num projeto do dono, a mesma função de tracking recebe quatro estilos de nome (`Purchase`, `ReportModalOpen`, `help_search`, `button_click`), o GA4 recebe o nome da Meta e todo evento leva e-mail e nome do usuário `[usuário]`.

## Padrão de escrita (decidido pelo dono em 2026-12-25) `[usuário]`

1. **Formato:** minúsculas, palavras separadas por `_`, sem acento, começando por letra, em inglês, até 40 caracteres. É a regra mais rígida entre os destinos (GA4), então serve em todos `[doc: https://support.google.com/analytics/answer/13316687 · 2026-12-25]` `[doc: https://support.google.com/analytics/answer/9267744 · 2026-12-25]`; o Umami aceita até 50 `[doc: https://docs.umami.is/docs/track-events · 2026-12-25]`.
2. **Evento com nome oficial no Google** usa o nome do Google: `purchase`, `sign_up`, `generate_lead` `[doc: https://developers.google.com/analytics/devguides/collection/ga4/reference/recommended-events · 2026-12-25]`.
3. **Evento próprio:** objeto + ação no passado: `report_modal_opened`, `source_clicked`, `newsletter_subscribed`.
4. **Área do sistema é parâmetro,** não prefixo: `track('search', { area: 'help' })`.
5. **Genérico é proibido** (`click`, `button_click`, `event`): a skill pergunta o que a ação significa.
6. **Parâmetros** no mesmo formato (`plan_slug`, `order_id`); dinheiro em `value` + `currency`.
7. **Dado pessoal fora:** e-mail, nome, telefone, documento e texto digitado pelo usuário não vão em parâmetro `[doc: https://support.google.com/analytics/answer/6366371 · 2026-12-25]`. Ids internos (id, uuid, id de pedido) e dados do negócio vão.
8. **Idioma:** nomes de evento, de parâmetro e chaves do catálogo em inglês; a descrição de cada evento em português.

## Como a skill trabalha

1. **Inventário** — `scripts/inventario.py <raiz>` lista, em JSON e sem depender do modelo: destinos detectados (GA4, Meta, Umami) e onde são carregados, identificadores públicos, a fachada (função que repassa o evento a dois ou mais destinos), cada evento (nome, arquivo, linha, parâmetros literais, se passa pela fachada) e as chamadas de nome não literal. Ignora dependências de terceiros e arquivos gerados. O mesmo código devolve sempre a mesma lista.
2. **Julgamento** — a skill propõe o nome no padrão para cada evento e marca os problemas: fora do formato, nome de um destino indo para outro, genérico, área no nome, parâmetro com dado pessoal, chamada direta fora da fachada, evento duplicado com dois nomes.
3. **Decisão** — mostra a tabela "hoje → padrão → problema" e pergunta por menu: corrigir tudo, revisar item a item ou só o relatório.
4. **Catálogo** — grava `tracking/events.json` no projeto (a pasta é perguntada quando o projeto já tem lugar próprio para isso). Uma entrada por evento:

   ```json
   "purchase": {
     "description": "pagamento confirmado",
     "params": ["value", "currency", "plan_slug"],
     "destinations": { "ga4": "purchase", "meta": "Purchase", "umami": "purchase" },
     "previous_names": ["Purchase"]
   }
   ```
   `previous_names` guarda o nome antigo: é a matéria-prima da fatia 3.
5. **Fachada** — todo evento passa por ela, e ela traduz pelo catálogo. Havendo fachada, a skill ajusta a do projeto, no estilo dele; não havendo, cria uma a partir de `assets/fachada.js`. Na Meta, nome que está na lista padrão vai por `track` e o resto por `trackCustom` `[doc: https://developers.facebook.com/docs/meta-pixel/reference · 2026-12-25]`.
6. **Conferência** — `scripts/checar.py <raiz>` valida o catálogo contra o padrão e o código contra o catálogo. Depois a skill roda o build e os testes do projeto, se existirem; quebrou, desfaz o lote.
7. **Fecho** — resumo do que mudou e a lista do que o dono precisa refazer no painel. Exemplo: evento renomeado que era conversão no GA4 perde a marca e o histórico fica com o nome velho `[doc: https://support.google.com/analytics/answer/10085872 · 2026-12-25]`.

## Componentes (na pasta da skill)

| Arquivo | Papel |
|---|---|
| `SKILL.md` | fluxo acima, quando dispara e o que não faz |
| `references/padrao-de-nomes.md` | as 8 regras, com certo e errado |
| `references/dado-pessoal.md` | o que vai e o que não vai, com as chaves que denunciam |
| `references/destinos/ga4.md`, `meta.md`, `umami.md` | como reconhecer no código, lista oficial de nomes, limites, link e data da conferência |
| `scripts/inventario.py` | acha destinos, fachada e eventos |
| `scripts/checar.py` | valida catálogo e código; sai 0 sem problema, 2 com problema |
| `assets/fachada.js` | molde da fachada para projeto que não tem |
| `tests/` | projetos de mentira com gabarito |

Scripts em Python só com a biblioteca padrão, como as outras skills do marketplace: nada a instalar.

## Erros e casos de borda

- **Nome não literal** (`track('click_' + tipo)`): entra numa lista à parte e a skill pergunta; não deduz.
- **Destino detectado e não tratado** (TikTok, Google Tag Manager, outros): avisa que achou e não mexe.
- **Projeto sem tracking:** informa e para. Adicionar destino é a fatia 2.
- **Duas fachadas** (por exemplo, app e site no mesmo repositório): trata cada uma, com um catálogo só, e avisa da duplicação sem unificar por conta própria.
- **Identificador de destino no código:** não é segredo; a skill não mexe nele nesta fatia.

## Testes

Unidade, com `unittest`, sobre projetos de mentira em `tests/fixtures/`: chamadas diretas espalhadas; com fachada; nome não literal; dado pessoal nos parâmetros; pasta de terceiros que deve ser ignorada. Cada um tem a lista esperada de destinos, eventos e problemas. Depois de pronta, a skill passa pela `sw-skill-test` (comportamento e disparo).

## Não-objetivos

Adicionar destinos (fatia 2); migrar histórico (fatia 3); SEO e a pergunta "tracking, SEO ou ambos" (fatia 4); envio pelo servidor e tokens; consentimento de cookies; mexer no painel das plataformas; unificar fachadas duplicadas; trocar a tecnologia de tracking do projeto.

## Restrição de simplicidade

Três destinos e nada além deles. O inventário é busca por padrão de texto, sem analisar a árvore do código. O molde da fachada é um arquivo só, sem biblioteca nem empacotamento. O catálogo é JSON puro, sem esquema externo.

## Appetite

8 a 10 tasks. Primeiro corte, se estourar: o molde da fachada (a skill passa a exigir fachada existente e só orienta a criação).

## Decisões

- **Um nome no código, tradução por destino.** Contexto: Google e Meta têm nomes oficiais diferentes para o mesmo evento. Descartado: a mesma palavra em todos (na Meta vira evento personalizado) e cada destino chamado à parte (é o estado atual, misturado). Consequência: existe um catálogo para manter.
- **Script acha, catálogo decide.** Descartado: só instruções (cada rodada acharia uma lista diferente) e biblioteca pronta (apaga o jeito do projeto). Consequência: o script precisa de testes com gabarito.
- **Nome do Google para os oficiais.** Descartado: forma da casa em tudo (`order_completed`), que exigiria tradução também para o GA4.

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Inventário determinístico | duas execuções no mesmo fixture devolvem JSON idêntico |
| Padrão aplicado | no fixture corrigido, `checar.py` sai 0; no fixture original, sai 2 e lista cada problema do gabarito |
| Sem dado pessoal | `checar.py` acusa toda chave de parâmetro da lista de `references/dado-pessoal.md` presente no fixture |
| Nada de fora | o inventário não lista nenhum arquivo dentro de `node_modules`, `vendor` ou `dist` do fixture |
| Agnóstica | nenhum arquivo da skill cita framework ou nome de projeto da casa |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Busca por padrão de texto acha os eventos em projetos de formatos diferentes (JS puro, Vue, template de servidor) | o inventário perde eventos e a skill padroniza pela metade | spike: rodar um protótipo do inventário em três projetos reais, só leitura, e conferir à mão |
| A fachada do projeto pode ser ajustada para ler o catálogo sem reescrever | a correção vira reescrita e sai do appetite | no spike, tentar o ajuste na cópia de uma fachada real |
| A Meta não renomeia histórico de evento | muda o texto do aviso do fecho, não o desenho | conferir na ajuda oficial do Gerenciador de Eventos |

## Rollout

Skill nova, publicada como 0.1.0 pelo `make sync` `[visto: CLAUDE.md:39]`. Nos projetos, toda mudança passa pelo sim do dono e fica no git do projeto: desfazer é reverter o commit.
