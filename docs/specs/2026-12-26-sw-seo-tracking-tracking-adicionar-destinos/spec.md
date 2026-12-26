---
titulo: sw-seo-tracking: tracking, adicionar destinos
slug: 2026-12-26-sw-seo-tracking-tracking-adicionar-destinos
criado: 2026-12-26
estado: concluido
mapa: 2026-12-25-sw-seo-tracking-seo-e-tracking-de-marketing-padronizado
fatia: 2
---

# sw-seo-tracking: tracking, adicionar destinos

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

[Mapa](../2026-12-25-sw-seo-tracking-seo-e-tracking-de-marketing-padronizado/spec.md) · fatia 2. As "Decisões que valem para todas as fatias" do mapa estão fechadas e não se repetem aqui.

## Objetivo & outcome

Dar à `sw-seo-tracking` o passo **Ligar um destino**: num projeto que já tem catálogo e ponto único, ligar TikTok, Google Ads ou LinkedIn pedindo só identificador público, e terminar com a conferência em 0.

A dor: hoje a skill só arruma os destinos que o projeto já usa; ela declara que não adiciona destino `[visto: plugins/sw-seo-tracking/skills/sw-seo-tracking/SKILL.md:252]` e que não mexe no carregamento `[visto: plugins/sw-seo-tracking/skills/sw-seo-tracking/SKILL.md:133]`. Outcome: destino novo ligado sem nenhuma chamada fora do ponto único.

## Como o uso muda

A parte de tracking passa a abrir com **Padronizar** (passos 1 a 6 de hoje, sem mudança) ou **Ligar um destino** `[usuário]`:

1. **Inventário.** Mostra os destinos em uso e os três que a skill sabe ligar. Projeto sem catálogo ou sem ponto único: avisa que é preciso padronizar antes e oferece fazer.
2. **Carregamento.** Google Ads: pede o ID `AW-…` e escreve o molde oficial; site que já carrega `gtag.js` ganha só uma linha `gtag('config', 'AW-…')` `[doc: https://support.google.com/google-ads/answer/7548399 · sem versão · 2026-12-26]`. TikTok e LinkedIn: o dono cola o trecho gerado no painel `[usuário]`; a skill confere e coloca onde o projeto já carrega os outros destinos.
3. **Eventos.** Tabela evento por destino para aprovar: o que vai, com que nome, e o que não vai.
4. **Gravar** o catálogo e o ponto único; **conferir** com `checar.py` até sair 0.
5. **Fechar** dizendo o que só se vê no painel (eventos chegando) e o que o dono precisa criar lá.

## Regras por destino

| Destino | Valor em `destinations` | Regra |
|---|---|---|
| `tiktok` | nome do evento | nome oficial quando existe (18 eventos padrão); nome próprio só com o sim, padrão não enviar `[usuário]`, com o aviso de que não serve para otimizar campanha. Nome próprio: até 50 caracteres, letras, números, `_` e `-`, começa por letra, diferente de evento padrão e de nome reservado `[doc: https://ads.tiktok.com/help/article/custom-events · sem versão · 2026-12-26]` |
| `google_ads` | rótulo `AW-<id>/<rótulo>` | o rótulo vem do painel; a skill nunca inventa. Envio: `gtag('event', 'conversion', { send_to, value, currency })`, com `value` e `currency` só quando o evento os tem `[doc: https://support.google.com/google-ads/answer/7548399 · sem versão · 2026-12-26]` |
| `linkedin` | número da conversão | só o número vai; parâmetro do evento não é enviado. O número sai do código que o painel gera para cada conversão `[doc: https://www.linkedin.com/help/lms/answer/a425606 · sem versão · 2026-12-26]` |

Eventos padrão do TikTok `[doc: https://ads.tiktok.com/help/article/standard-events-parameters · atualizada em abril de 2026 · 2026-12-26]`: `AddPaymentInfo`, `AddToCart`, `AddToWishlist`, `ApplicationApproval`, `CompleteRegistration`, `Contact`, `CustomizeProduct`, `Download`, `FindLocation`, `InitiateCheckout`, `Purchase`, `Schedule`, `Search`, `StartTrial`, `SubmitApplication`, `SubmitForm`, `Subscribe`, `ViewContent`. Os nomes reservados (o TikTok converte sozinho, como `CompletePayment` em `Purchase`) estão em `https://ads.tiktok.com/help/article/reserved-events` e são relidos na primeira tarefa.

Dado pessoal: a regra do mapa vale para os três. A skill não liga o envio de e-mail do visitante (`lintrk("setUserData", …)` `[doc: https://www.linkedin.com/help/lms/answer/a6246095 · sem versão · 2026-12-26]` e o equivalente do TikTok) e acusa se achar no código.

## Componentes

| Parte | Mudança |
|---|---|
| `assets/fachada.js` | três envios novos em `senders` `[visto: plugins/sw-seo-tracking/skills/sw-seo-tracking/assets/fachada.js:10]`; o `SKILL.md` manda deixar no projeto só os destinos que ele usa |
| `scripts/inventario.py` | `tiktok`, `linkedin` e Google Ads (`AW-…`) passam de `NAO_TRATADOS` `[visto: plugins/sw-seo-tracking/skills/sw-seo-tracking/scripts/inventario.py:20]` para destino tratado: carregamento, identificador e chamada direta |
| `scripts/checar.py` | `DESTINOS` `[visto: plugins/sw-seo-tracking/skills/sw-seo-tracking/scripts/checar.py:18]` ganha os três; valida o formato do valor de cada um; acusa destino no catálogo sem carregamento no projeto e nome próprio do TikTok igual a padrão ou reservado |
| `references/destinos/` | `tiktok.md`, `google-ads.md`, `linkedin.md` com fonte e data; `oficiais.json` ganha a lista do TikTok, os reservados e a tabela nome da casa → TikTok |
| `SKILL.md` | a escolha Padronizar ou Ligar um destino; o passo novo; sai de "Não faz"; descrição com os gatilhos novos |

O trecho colado é recusado quando: traz palavra de segredo (`token`, `secret`, `access_token`, `api_key`); não é da plataforma pedida; ou não tem identificador reconhecível. A recusa diz o que era esperado.

## Erros

Destino bloqueado no navegador não derruba os outros (já é assim `[visto: plugins/sw-seo-tracking/skills/sw-seo-tracking/assets/fachada.js:10]`). Formato do código do LinkedIn diferente do que o ponto único envia: a skill para e mostra os dois lados, sem gravar. Evento escolhido para Google Ads ou LinkedIn sem rótulo ou número: não entra no catálogo.

## Testes

Unidade com `unittest`, teste antes, sobre fixtures novos (projeto com os três destinos ligados e projeto com defeitos); `node --test` para os envios novos do ponto único; os 174 testes Python e 6 JavaScript atuais continuam passando. Depois, `sw-skill-test` (comportamento com e sem a skill, e disparo).

## Não-objetivos

Plausible, PostHog e Matomo (fora do mapa por decisão do dono em 2026-12-26); Google Tag Manager, Pinterest, X e Clarity continuam só avisados; criar conversão no painel; envio pelo servidor; envio de e-mail do visitante; importar eventos do GA4 como conversão do Google Ads.

## Restrição de simplicidade

Mesmo formato dos destinos atuais: ficha, trecho no ponto único, entrada nos scripts. Sem arquivo central de destinos e sem um arquivo de envio por destino (abordagens B e C, descartadas).

## Appetite

Cerca de 10 tarefas; versão 0.3.0.

## Decisões

- **Carregamento misto.** Contexto: TikTok e LinkedIn não publicam o trecho de carregamento em página legível (nove páginas lidas em 2026-12-26). Decisão: molde só para o Google Ads; os outros dois colados do painel `[usuário]`. Descartado: molde de memória para os três (sem fonte, quebra em silêncio). Consequência: um passo manual, e o trecho é sempre o atual.
- **Eventos sem nome oficial no TikTok.** Decisão: propor só os oficiais; o resto por pergunta, padrão não enviar `[usuário]`. Descartado: enviar todos (dado a mais para a plataforma de anúncio sem uso).
- **Estender o que existe** `[usuário]`. Descartado: arquivo central de destinos (as chamadas diferem demais e obrigaria a reescrever o que está publicado) e um arquivo de envio por destino (acaba com o ponto único).
- **Só três destinos nesta fatia** `[usuário]`: as ferramentas de análise viram outra fatia.

## Restrições verificáveis

- `checar.py` sai 0 no fixture com os três destinos ligados e 2 em cada defeito plantado (rótulo fora do formato, número não inteiro, nome reservado, destino sem carregamento).
- Nenhum arquivo da skill contém identificador real; os fixtures usam `AW-123456789`, pixel e parceiro de exemplo.
- Os 174 testes Python e os 6 JavaScript de antes continuam passando sem alteração de expectativa nos de tracking.
- `inventario.py` e `checar.py` não escrevem no projeto (teste que compara os arquivos antes e depois).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O código que o painel do LinkedIn gera é `window.lintrk('track', { conversion_id: N })` | o envio do ponto único para o LinkedIn muda de forma | primeira tarefa: o dono cola um código real do painel (ou, sem conta, a tarefa lê a documentação do gerenciador de tags do LinkedIn); a skill compara o formato a cada uso |
| O trecho do TikTok colado do painel traz `ttq.load('<id>')` e o envio é `ttq.track(nome, params)` | o reconhecimento do ID e o envio mudam | primeira tarefa: ler a página de desenvolvedor num navegador sem janela, ou um trecho colado pelo dono |
| O projeto carrega os destinos num lugar só (layout ou componente de cabeçalho) | a skill não sabe onde colocar o trecho | pergunta ao dono quando achar mais de um lugar ou nenhum |

## Rollout

Publicação por `make sync SKILL=sw-seo-tracking BUMP=minor`, com o gate de segurança; commit e push só com o sim do dono. Volta: a versão anterior está no git.

## Decisões da execução

Publicada como 0.3.0 em 2026-12-26. O que saiu diferente do desenho, e por quê:

- **Formato do TikTok e do LinkedIn sem fonte oficial.** Nenhuma página pública legível mostra `ttq.load`, `ttq.track` nem `lintrk('track', { conversion_id })`, e o dono não tem conta nos dois painéis. As duas suposições continuam abertas e estão ditas nas fichas; a proteção é o `conferir_trecho.py`, que recusa trecho fora do formato esperado.
- **Regra do TikTok mais simples.** Nome próprio só precisa ser o nome da casa: o formato da casa já cabe no limite do TikTok. Nome reservado ganhou mensagem própria.
- **Duas conferências além das previstas.** `destino_sem_envio` (destino no catálogo que o ponto único não envia) e conta do Google Ads no catálogo diferente da que a página carrega. Vieram da revisão de código: nos dois casos a conferência saía 0 com o evento sem chegar.
- **Envio de dado do visitante é acusado.** `ttq.identify` e `lintrk('setUserData')` saem como `dado_pessoal`; o desenho só dizia que a skill não ligava esse envio.
- **Filtro de segredo mais largo que a lista do desenho** (`token`, `secret`, `senha`, `password`, `api_key`, `bearer`). Não foi provado contra um trecho real de painel; se recusar um legítimo, a skill pede outro trecho.
- **Google Ads em página sem a função `gtag`.** A linha `gtag('config', 'AW-…')` sozinha não basta; a skill manda usar o bloco inteiro. Achado no teste com e sem a skill.
- **Três expectativas antigas mudaram**, não duas: o molde agora repassa também ao TikTok, e o teste que lista os destinos do molde acompanhou.
- **Teste de comportamento não foi repetido depois das correções**; o que as cobre são os testes automáticos (212 Python, 8 JavaScript).
