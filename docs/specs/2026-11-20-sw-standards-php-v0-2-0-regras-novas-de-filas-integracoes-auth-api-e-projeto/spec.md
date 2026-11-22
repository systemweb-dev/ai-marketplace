---
titulo: sw-standards-php v0.2.0 regras novas de filas integracoes auth api e projeto
slug: 2026-11-20-sw-standards-php-v0-2-0-regras-novas-de-filas-integracoes-auth-api-e-projeto
criado: 2026-11-20
estado: concluido
---

# sw-standards-php v0.2.0 — regras novas de filas, integrações, API e projeto

> As decisões, uma por candidato e com os exemplos discutidos, estão em
> [`referencias/decisoes.md`](referencias/decisoes.md). Os candidatos e a análise estão em
> [`referencias/candidatos.md`](referencias/candidatos.md). A v0.1.0 está no dossiê
> `2026-11-19-sw-standards-php-padroes-da-systemweb-para-php-do-framework`.

## Objetivo & outcome

A v0.1.0 cobre a arquitetura e o código das camadas. Uma análise de 5 APIs e 3 websites sobre o framework
achou 27 lugares em que os projetos ainda divergem: workers, webhooks, e-mail, IA, listagem, datas, enums,
pastas, DTO, config, website e documentação. [visto: referencias/candidatos.md]

**Outcome:** cada um desses pontos ganha uma regra escrita, com o errado e o certo em código. Os pontos que
dependem do projeto viram pergunta gravada no `docs/sw-standards/config.md`. A skill continua achando as
violações e não acusando as armadilhas. [usuário]

## Não-objetivos

Ficam de fora da v0.2.0, por decisão do dono [usuário]:
- idempotência de job (3) e auditoria/LGPD (14);
- cliente HTTP de fornecedor (7), que já está coberto na v0.1.0;
- duração do token, limite de tentativas e link de uso único (13, só a senha entra);
- `HEALTHCHECK` e `php.ini` de produção (27).

Esperam o core e foram anotados na lista interna de pedidos, fora do repositório [usuário]:
- scheduler sem cópia dupla (5) e locks (6);
- retentativa e consumo da `failed_message` (2);
- WebSocket (26);
- log técnico e alerta no Discord (27);
- fallback entre providers e teto de custo da IA (11);
- `count()` no builder (18) e CORS no `OPTIONS` (21).

Também fica de fora aplicar as regras nos projetos: cada projeto é uma rodada própria da skill.

## Design

### 1. O que muda na skill

Seis arquivos novos em `references/regras/`, e sete existentes que ganham itens. O número entre parênteses é o
item de `decisoes.md`.

| Arquivo | Novo? | Itens |
|---|---|---|
| `webhooks.md` | novo | recebido (8): middleware valida e faz `share`, evento cru com id do fornecedor em `UNIQUE`, fila, 200 na hora, `hash_equals` só quando há assinatura; enviado (9): pergunta ao projeto, SSRF e HMAC sugeridos |
| `email-ia-e-arquivos.md` | novo | e-mail sempre por job com o `TemplateLoad` do esqueleto do projeto (`jobs/TemplateEmail/TemplateLoad.php`, não é do core) (10); IA pelo `SysWeb\Ai\Agent` em `Ai/Agents/<Domínio>/`, sem banco no agente (11); arquivos privados por pergunta ao projeto (12) |
| `api-listagem-e-resposta.md` | novo | datas ISO 8601 com fuso por `IsoDate::from`, helper do projeto cujo código a regra traz (16); id público perguntado por recurso (17); listagem pelo core com `page`/`per_page`≤100/`order`/`search` e `Help::pagination` (18); CORS só a origem por ambiente, com `Vary: Origin` (21) |
| `dto.md` | novo | os cinco casos, pasta `Dto/` central com sufixo, `final readonly`, sem `toArray`/`fromArray`, métodos só sobre os próprios campos (22b) |
| `sse.md` | novo | `Channel::listen` com closure, canal do usuário pelo `EChannel`, enum do projeto que a regra traz pronto (`EChannel::USER->name($id)`), `publish` depois do commit, `max_seconds`/`heartbeat` no config (26b) |
| `projeto-e-config.md` | novo | `both` + diferença, `Env.php` sem sobras e com fuso, script com `sw_argv` pelo service em `bin/<verbo>-<coisa>.php` (23); molde do `AGENTS.md` (25) |
| `jobs-e-scheduler.md` | altera | worker por tópico só quando necessário, `all` no dev, tópico desconhecido falha (1); `reject` como hoje (2); heartbeat maior que o job mais longo, 120 padrão, `0` proibido (4) |
| `services-e-integracoes.md` | altera | o mapa de pastas: permitidas, proibidas (`Repository/`, `Rules/`, `Traits/`), domínio específico, sem papel duplicado (22); **revoga a proibição de DTO da v0.1.0** (a frase "sem DTO", o exemplo errado `InvoiceDTO`, a acusação de classe `*DTO` e o conserto "troque o DTO por array") e aponta para `dto.md` |
| `banco-no-model.md` | altera | soft delete só quando necessário, `deleted_at`, filtro em todo método (15); timestamps do banco (20) |
| `nomes-e-enums.md` | altera | `isValid()` com `tryFrom` e `values()`; `keys()` só quando valor ≠ nome; rótulo por aplicação (19) |
| `seguranca-e-config.md` | altera | senha só por `Help::passwordEncrypt`/`passwordVerify` (13) |
| `website-twig.md` | altera | assets, sitemap pelo core com `SitemapService`, `robots.txt`, Vue em `webpack/vuejs/` (24); formatação do `.twig` (24b) |
| `estilo.md` | altera | construtor com um parâmetro por linha e argumentos nomeados (da forma do Dto, 22b); o plano confere que o fixer próprio não desfaz esse formato |

Arquivos de apoio:
- `references/config-projeto.md` ganha três perguntas: envia webhook? (9), como entrega documento privado? (12)
  e qual o id público de cada recurso (17).
- `references/etapa-0.md` instala o `twig-cs-fixer` no website (24b) e reescreve o `AGENTS.md` no molde (25).
- `references/subagentes.md` põe as regras novas nas famílias.
- `SKILL.md` lista as 25 regras, ganha gatilhos de webhook, e-mail, agente de IA, listagem e SSE, e a tabela
  "O que a skill grava" troca "uma linha no `AGENTS.md`" pelo molde do item 25.

### 2. Como cada regra é escrita

O mesmo formato da v0.1.0: a regra em uma frase, o porquê, o errado e o certo em código no estilo da casa, as
exceções e como a auditoria acusa (arquivo, linha, conserto). Os exemplos saem dos que o dono aprovou em
`decisoes.md`, com nomes neutros (Acme, Billing, Company), nunca o nome de um projeto real.

### 3. Medição

A fixture de `tests/fixture/` ganha uma violação por regra nova e duas armadilhas, e o `GABARITO.md` é
atualizado.
- **Violações novas:**
  - webhook com assinatura comparada por `!==`;
  - e-mail enviado na requisição;
  - listagem com helper próprio de paginação;
  - Dto sem sufixo, ou com `toArray`;
  - canal de SSE vindo da request;
  - `Env.php` sem `date_default_timezone_set`.
- **Armadilhas:**
  - um `created_at` preenchido por importação, que é a exceção do item 20;
  - um array de `share` de uma rota só, onde Dto não é exigido.

Os sete arquivos alterados ficam sem violação plantada nesta rodada; a medição prova as regras novas, não
cada item acrescentado. A `sw-skill-test` roda de novo com e sem a skill.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| A skill acha ≥ 22 das 24 violações (18 antigas + 6 novas) e acusa ≤ 1 das 7 armadilhas | `sw-skill-test` com o `GABARITO.md` novo |
| O disparo continua certo e pega as frases novas (webhook, e-mail, listagem, SSE) | juiz de disparo da `sw-skill-test` |
| Nenhum nome real de projeto, caminho do home ou segredo no repositório | `make check` e o grep com a lista local de nomes |
| Toda regra nova tem errado e certo em código | leitura dos 6 arquivos novos no self-review do plano |
| O fixer PHP segue verde | `make fixer-test` |
| `marketplace.json`, `README.md` e versão 0.2.0 vêm do sync | `make sync SKILL=sw-standards-php BUMP=minor` |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| O `twig-cs-fixer` aplica 4 espaços, espaço nos delimitadores e linha em branco entre blocos | médio: se não aplica, a regra 24b fica só com a IA | spike na task 1: rodar numa cópia de um template real e comparar |
| O SSE do core (`Response::sse`, `Channel`) está no core v1.11.0 que os projetos usam | baixo | conferido: o commit que cria `system/Sse` está na tag v1.11.0 do core |
| `Help::pagination` devolve `has_next`/`next_page` | baixo | [visto na v0.1.0: assinatura do core] |
| Seis arquivos novos não deixam a skill pesada demais para a auditoria | médio | a medição com a `sw-skill-test` mostra se a taxa de acerto cai |

## Exploração & decisões

Os 27 candidatos foram discutidos um por um, com código. A regra de conduta foi mostrar cada opção como
exemplo, e o dono pediu exemplos em quase todos os pontos. [usuário]

As decisões que mudaram a direção:
- **DTO:** a v0.1.0 o proibia. Agora entra em cinco casos, com pasta `Dto/` central e sufixo `Dto`, por
  legibilidade e padronização.
- **SSE no lugar de WebSocket:** o core já tem SSE, e o WebSocket fica para o core.
- **Depende da aplicação:** webhook enviado, arquivos privados e id público viram pergunta gravada no projeto,
  não regra fixa.
- **Esperar o core:** quando a regra precisaria de SQL puro temporário (locks, scheduler), o dono preferiu
  esperar o core.
