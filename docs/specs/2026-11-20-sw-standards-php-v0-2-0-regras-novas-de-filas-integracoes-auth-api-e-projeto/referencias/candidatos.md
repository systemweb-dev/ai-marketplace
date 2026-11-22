# Candidatos a regra nova — sw-standards-php v0.2.0

Análise de 2026-11-20, só leitura, em 5 APIs e 3 websites sobre o framework. Os projetos aparecem por letra
(repositório público): **P1** a **P5** são as APIs, e o core é o pacote do framework. A v0.1.0 está no dossiê
`docs/specs/2026-11-19-sw-standards-php-padroes-da-systemweb-para-php-do-framework`.

Legenda: ⚖️ depende de decisão do dono. Cada item vira uma regra nova ou o ajuste de uma existente.

## A. Workers, filas e scheduler

1. **Worker por tópico.** P3 e P5 sobem um serviço `worker-<topic>` por grupo de filas (`topic=` em
   `jobs/job.php`), com réplicas e memória próprias. P1 e P2 têm um worker único. O core tem `onlyTopics()`, sem uso.
2. ⚖️ **Estado do trabalho no banco.** O core tem prefetch 1 global por canal, um DLX único (`failed_message`)
   que ninguém consome e nenhuma retentativa. P2 e P5 guardam `status`/`attempts`/`next_attempt_at`, dão `ack` e
   republicam pelo scheduler, com espera crescente (P2: 6 tentativas, de 1 min a 6 h).
3. **Job idempotente.** P3 usa `UPDATE` condicional com `ROW_COUNT()`, P2 usa `UNIQUE` com `INSERT IGNORE`, P5
   usa token com `FOR UPDATE`. P1 não tem nada, e o e-mail duplicado chega duas vezes.
4. ⚖️ **Heartbeat padrão.** Os valores hoje são 0, 60, 120 e 500.
5. **Scheduler sem cópia dupla.** O core roda o scheduler sem lock. P2 e P5 usam `replicas: 1`, `stop-first` e
   `init: true`; P1, P3 e P4 usam `start-first`, com dois schedulers no deploy. Tarefa longa usa
   `FOR UPDATE SKIP LOCKED` com lease (P2). Ruídos: laço `for` e tarefa comentada no `scheduler.php`.
6. **Locks.** `SELECT … FOR UPDATE` em SQL puro dentro da transação (P2, P5); no Redis, `SET NX EX`, porque o
   `exists` + `set` de P3 tem corrida; duplicidade por `UNIQUE`, não por `SELECT` antes do `INSERT`.

## B. Integrações

7. **Cliente HTTP de fornecedor.**
   - Timeout na classe (3 arquivos de P4 não têm) e URL em `sw_config` (P3 tem uma fixa).
   - As falhas viram as exceções `<F>Rejected` e `<F>Unavailable` (molde de P5, `classify()`).
   - A retentativa fica na fila.
   - A chave vai com `#[\SensitiveParameter]`, e o log não leva o corpo.
   - Nada de `curl_init` cru (P1 tem 5) nem Guzzle (P3 tem 1).
8. ⚖️ **Webhook recebido.** Middleware de assinatura com `hash_equals`; evento cru gravado com o id do
   fornecedor em `UNIQUE`; fila; resposta 200; job idempotente (molde de P2). Decisão: assinatura obrigatória
   ou o modelo "sinal + reconsulta" (P2, P5). P3 compara com `!==` e deixa passar com o segredo vazio.
9. ⚖️ **Webhook enviado.** Guard SSRF (https:443, IP público fixado no `CURLOPT_RESOLVE`, sem redirect) e
   retentativa persistida (P2). Decisão: HMAC do corpo com timestamp, porque hoje o segredo vai em claro no header.
10. **E-mail por job.** Template Twig em `jobs/TemplateEmail/template/`, job que estende `TemplateLoad` e
    `Mailer::make()`/`fake()` (P2). P3 envia na hora, e P1 mantém um PHPMailer em paralelo.
11. ⚖️ **IA.** `SysWeb\Ai\Agent` do core, uma classe por tarefa em `Ai/Agents`, prompt na classe, schema,
    timeout no config, `fake()` e uso registrado (P5). P3 tem uma stack própria com fallback entre providers.
    Decisão: o fallback e um teto de custo entram no core?
12. ⚖️ **Arquivos.** Documento privado nunca ganha URL pública (P1 e P4 devolvem `ObjectURL`); dompdf sem
    remoto e com chroot; limpeza de temporários. Decisão: stream pela API ou URL assinada.

## C. Auth e dados pessoais

13. ⚖️ **Auth.**
    - Access token de no máximo 60 min e refresh rotativo guardado como hash (só P2; P3 dá 30 dias).
    - `Help::passwordEncrypt` (P5 usa `password_hash`).
    - Limite de tentativas em login e reset (só P2, com `LoginThrottle`).
    - Token de uso único com hash, sem enumerar e-mail (o magic link de P3 revela o e-mail).

    Decisões: o TTL e o 2FA.
14. ⚖️ **Auditoria e LGPD.** `AuditLogService::record` em ação sensível (P2). Log e alerta sem e-mail, CPF ou
    telefone sem máscara (P1 e P3 mandam e-mail para o Discord). Remover pessoa anonimiza (P5). Decisão: o alcance.
15. ⚖️ **Soft delete.** Três jeitos diferentes. O dono vetou trait; a alternativa é o padrão `deleted_at` com o
    método em cada model.

## D. API

16. **Datas em ISO 8601 com fuso** na resposta (só P2, `IsoDate::from`).
17. ⚖️ **Id público.** P2 e P5 expõem só `uuid`, P1 e P4 expõem `id`, e P3 mistura os dois.
18. ⚖️ **Listagem.** `{itens, pagination: Help::pagination()}` (o core; 3 projetos copiam um helper com
    `current_page`). Decisão sobre os parâmetros: `page`/`per_page` (P2), `page`/`limit` (P1, P3) ou
    `limit`/`offset` (P4).
19. **Enums.** O rótulo em pt é sempre `label()`, e a validação é por `tryFrom`. P1 reimplementa o `tryFrom` como
    `isValid` em 27 enums, e o mesmo rótulo tem quatro nomes diferentes.
20. **Timestamps são do banco.** `created_at` tem `DEFAULT` e mesmo assim é preenchido à mão em 4 a 17 lugares.
21. ⚖️ **CORS e limite de tentativas.** CORS é `*` em todos, e restringir exige mudar o core (`System.php`
    responde o OPTIONS). O limite viraria um middleware `throttle` único.

## E. Projeto e infra

22. **Pastas.** `Interface/` só para gateway com fake; `Repository/`, `Dto/` e `Rules/` proibidos; PascalCase sem
    duplicata (P3 tem `AI/` e `Ai/`); Helpers sem regra nem banco (P3 tem 35 arquivos ali).
23. ⚖️ **Config, scripts e ambiente.** Bloco `both` com `sw_env`, e o bloco do ambiente só com a diferença.
    Trocar `application`, os hosts e o `theme_default` ao criar o projeto, que hoje têm sobras do esqueleto. Fuso
    no `Env.php`. Script com `sw_argv` e pelo service. Decisão: pasta `bin/` ou `scripts/`.
24. ⚖️ **Website.** `webpack/{js,css,vuejs}` → `www/assets/{js,css,img}`; `robots.txt` e `/sitemap.xml`.
    Decisão: onde fica o Vue.
25. **Documentação.** `AGENTS.md` no molde do esqueleto, com o título do projeto; `CLAUDE.md` só aponta; CHANGELOG
    quando a API é pública.
26. **WebSocket.** Cliente best-effort depois do commit; uma réplica, por causa do estado em memória;
    `hash_equals` na chave interna.
27. ⚖️ **Log e Docker.** Decisão: Discord com detalhe ou `error_log` enxuto (P2, P5). Dockerfile com
    `HEALTHCHECK` e `php.ini` de produção com `zend.exception_ignore_args`.

## Fora: contradiz decisões da v0.1.0

- `present()` no lugar de `Api::returnAttributes`.
- Trait de escopo por empresa ou de soft delete.

## Candidatos ao core (vão para a lista interna, fora do repo)

- `S3`, envio de e-mail e helper do Discord, duplicados em 3 ou 4 projetos.
- Retentativa com espera crescente.
- Lock no scheduler.
- CORS por config.
- Teto de custo e fallback de IA.
