# Decisões — sw-standards-php v0.2.0

Discussão ponto a ponto dos candidatos de `candidatos.md`.

## A. Workers, filas e scheduler

1. **Worker por tópico, só quando necessário.** O `jobs/job.php` declara os grupos uma vez num array, e o `all`
   junta todos sem repetir a lista. O `all` existe sempre e é o do desenvolvimento. Tópico desconhecido falha
   (`exit(1)`), em vez de rodar tudo. Cada grupo é um serviço `worker-<topic>` no stack, com réplicas e memória
   próprias. Cria-se grupo só quando necessário: job lento (IA, scraping), de volume alto ou que não pode esperar
   atrás dos outros (e-mail, pagamento). [usuário]
2. **Job que falha faz `reject` para a fila de falhas, como hoje.** A retentativa e a leitura da
   `failed_message` são pedido ao core. [usuário]
3. **Idempotência de job: não entra.** [usuário]
4. **Heartbeat maior que o job mais longo.** O `queue.heartbeat` do `config/Config.php` leva um comentário com o
   job mais longo e quanto ele leva. É 120 quando não há job longo, e o `0` (desligado) é proibido. [usuário]
5. **Scheduler sem cópia dupla: não entra, espera o core.** Foram mostrados: stack com 1 réplica, `stop-first` e
   `init`; claim com `FOR UPDATE SKIP LOCKED` e lease; `scheduler.php` limpo. O lock no scheduler está pedido ao core.
   [usuário]
6. **Locks e concorrência: esperar o core.** A regra entra quando o core tiver `Model::lockForUpdate()`,
   `Model::insertIgnore()` e `Cache::lock()`, que foram anotados na lista interna. Sem SQL puro temporário
   espalhado pelos projetos. [usuário]

## B. Integrações

7. **Cliente HTTP de fornecedor: não entra como regra nova.** O fornecedor segue o que já está na v0.1.0
   (`Integrations/<Fornecedor>/` com interface, `instance()`, `fake()`, `php-curl-class` e chave pelo
   `sw_config`). [usuário]
8. **Webhook recebido: opção A, com a autenticação só quando necessária.**
   - Um middleware `Validate<Fornecedor>WebhookMiddleware` valida e repassa o evento com `Request::share`.
   - O service grava o evento cru uma vez só (id do fornecedor em coluna `UNIQUE`), publica na fila e responde 200
     na hora; evento repetido também responde 200. O processamento fica no job.
   - A assinatura não é obrigatória: entra quando o fornecedor oferece ou o caso pede. Quando entra, é comparada
     com `hash_equals` e o middleware recusa se o segredo estiver vazio. [usuário]
9. **Webhook enviado: depende da aplicação.** A skill pergunta se o projeto envia webhook e grava a resposta no
   `docs/sw-standards/config.md`. Quando envia, sugere, sem tornar obrigatório, o guard SSRF (https, IP público
   fixado no `CURLOPT_RESOLVE`, sem redirect, timeout) no cadastro e no envio, e a assinatura HMAC + timestamp no
   lugar do segredo em claro. [usuário]
10. **E-mail sempre por job.** E-mail nunca sai dentro da requisição. O service publica depois do commit, com
    payload só de ids. O job estende o `TemplateLoad`, o template Twig fica em `jobs/TemplateEmail/template/` e o
    teste usa o envio falso. [usuário]
11. **IA pelo `Agent` do core, sempre.** Uma classe por tarefa em `app/LogicApp/Ai/Agents/`, que estende
    `SysWeb\Ai\Agent`, com o prompt em `instructions()` e o formato em `schema()` quando a saída é estruturada. O
    timeout fica no config (`ai.timeout`). O service que chama tem `fake()` para o teste. O agente nunca lê nem
    grava no banco. Nada de stack de IA própria no projeto. O fallback entre providers e o teto de custo são pedido
    ao core. [usuário]
12. **Arquivos: depende da aplicação.** A skill pergunta como o projeto entrega documento privado e grava a
    resposta no `docs/sw-standards/config.md`. Ela sugere, sem tornar obrigatório:
    - bucket privado com criptografia, e o documento sai pela API depois do escopo, ou por URL assinada curta;
    - URL pública (`ObjectURL` com `public-read`) é apontada como risco no relatório;
    - dompdf sem recurso remoto e com chroot;
    - limpeza dos temporários. [usuário]

## C. Auth e dados pessoais

13. **Auth: só a senha pelo core entra.** A senha é sempre `Help::passwordEncrypt` / `Help::passwordVerify`,
    nunca `password_hash` ou `password_verify` direto. Não entram: a duração do token com refresh, o limite de
    tentativas e o link de uso único. [usuário]
14. **Auditoria e dados pessoais: não entra.** Ficam de fora o log sem dado pessoal, a auditoria de ação
    sensível e a anonimização ao remover pessoa. [usuário]
15. **Soft delete só quando necessário.** Quando a tabela precisa:
    - a coluna se chama sempre `deleted_at`;
    - todo método de busca do model filtra `deleted_at IS null`;
    - apagar é marcar a data pelo ORM no service, nunca `remove()`;
    - sem trait.

    Tabela que não precisa usa exclusão normal. [usuário]

## D. API

16. **Datas na resposta em ISO 8601 com fuso.** Data com hora sai como `2026-11-20T14:30:00-03:00`, convertida
    por um helper puro (`IsoDate::from`, com `CarbonImmutable::parse()->toIso8601String()`) antes do
    `returnAttributes`. Data sem hora sai como `2026-12-01`. O banco continua como está. [usuário]
17. **Id público: depende do projeto, e a skill pergunta sempre.** Ao criar ou expor um recurso na API, a skill
    pergunta se o identificador público é o `id` sequencial ou o `uuid`, porque há casos em que a sequência é o
    certo (a fatura, por exemplo). Ela grava a escolha por recurso no `docs/sw-standards/config.md` e não força
    migração do que já existe. [usuário]
18. **Listagem paginada pelo core, num endpoint que serve navegação e scroll infinito.**
    - O middleware valida e entrega tipado: `page` (≥ 1), `per_page` (padrão 20, máximo 100), `order` (lista
      permitida, `-campo` = decrescente) e `search`.
    - O model usa só o builder do core (`where`, `orderBy`, `limit`, `offset`, `get` e `rows` para contar).
    - O service devolve `{<recurso>: Api::returnAttributes(...), pagination: Help::pagination($total, $page,
      $perPage)}`, com a chave da lista nomeada pelo recurso.
    - O mesmo `pagination` serve a navegação (`page`, `total_pages`) e o scroll infinito (`has_next`,
      `next_page`).
    - Helper próprio de paginação fica proibido.
    - O `count()` com `COUNT(*)` no builder é pedido ao core, porque o `rows()` executa a consulta inteira.
      [usuário]
19. **Enums de coluna com `isValid()` e `values()` explícitos.**
    - `isValid(string $value): bool` usa o `tryFrom` por dentro (`return self::tryFrom($value) !== null;`), e
      não o `in_array`.
    - `values()` é `array_column(self::cases(), 'value')`.
    - `keys()` (`array_column(self::cases(), 'name')`) só existe quando o valor do banco difere do nome do case.
    - Os métodos ficam escritos em cada enum, sem trait.
    - O rótulo em português (`label()` ou outro nome) fica por aplicação. [usuário]
20. **Timestamps são do banco.** A migration define `created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP` e
    `updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`, e o código não preenche
    essas colunas. A exceção é a data com significado de negócio ou importada de outro sistema (ex.: a data
    original numa sincronização). [usuário]
21. **CORS: só a origem por ambiente.** O `config/Config.php` tem `cors.origins`, com `'*'` em dev e local e a
    lista de domínios em test e prod. O `CorsMiddleware` do projeto devolve só a origem permitida, com
    `Vary: Origin`. Methods e headers continuam como cada projeto já tem (a base é `POST, GET, PUT, DELETE` e
    `Content-Type, Authorization, X-Requested-With`). O throttle não entra. O `OPTIONS` respondido pelo core com
    `*` é pedido ao core. [usuário]

## E. Projeto e infra

22. **Pastas, cada uma com um papel:**
    - `Services/<Domínio>/`;
    - `Integrations/<Fornecedor>/`;
    - `Interface/<Capacidade>/I<Nome>.php`, com o contrato da capacidade (pagar, guardar arquivo), para dois
      fornecedores implementarem o mesmo;
    - `Helpers/<Tema>/`, com função pura;
    - `Ai/Agents/<Domínio>/`;
    - `Models/` e `Enums/` planos, porque espelham tabela e coluna.

    Ficam proibidas `Repository/` (o banco é do model), `Rules/` (a regra é do
    service) e `Traits/` (vetadas). Pasta de domínio específico, uma biblioteca que não é regra nem integração
    (ex.: `Esocial/`), é permitida em PascalCase. Não pode haver duas pastas com o mesmo papel (`AI/` e `Ai/`).
    [usuário]

    A pasta `Dto/` é permitida, nas condições do item 22b.
22b. **DTO em cinco casos, com pasta `Dto/` central.**
    - **Onde:** `app/LogicApp/Dto/<mesmo nome da pasta de quem cria>/<Nome>Dto.php` (`Dto/Acme/` como
      `Integrations/Acme/`, `Dto/Billing/` como `Services/Billing/`). O sufixo `Dto` é obrigatório.
    - **Os cinco casos:**
      1. resposta de fornecedor, que o client devolve;
      2. resultado de regra lido em 2 ou mais lugares, com 4 ou mais campos, que o service devolve;
      3. resposta da IA, convertida no service que chama o agente;
      4. webhook recebido, que o middleware traduz;
      5. entrada que chega por várias portas (API, script, importação).
    - **No resto, array:** a entrada de uma rota só (`share`), o erro do service e a saída da API.
    - **Forma:**
      - `final readonly class` com construtor promovido, um parâmetro por linha, vírgula final, opcional por
        último com `= null` e `{}` na linha do `)`;
      - quem cria usa `new` com argumentos nomeados, um por linha.
    - **Métodos:** só os que respondem sobre os próprios campos (`hasDiscount()`, `isPaid()`), sem banco,
      service, chamada externa nem formatação de tela. Quem recebe o Dto lê as propriedades e chama esses
      métodos.
    - **Fila e cache:** sem `toArray()`/`fromArray()` por padrão. A fila e o cache montam o próprio payload, só
      com o necessário (na fila, só ids).
    - O dono confirmou que isso ajuda a padronizar e a ler. [usuário]
23. **Config, ambiente e scripts.**
    1. No `config/Config.php`, o que não muda fica em `both`, e o que só muda de valor vem do `.env` por `sw_env`.
       A diferença por ambiente é por chave de topo: um bloco que muda vai inteiro no ambiente, nunca parcial,
       porque o `sw_config` junta com `array_merge` não recursivo [visto: core system/Funcoes/SwConfig.php:15].
       (Corrigido na revisão final: a primeira versão, com o bloco parcial, apagava host e usuário da fila em
       prod.) O tema padrão é conferido no `config/Themes.php`, onde o core o lê.
    2. O `config/Env.php` fica sem sobras do esqueleto (`application` certo, hosts reais, `theme_default` de um
       tema que existe) e com `date_default_timezone_set('America/Sao_Paulo')`.
    3. Script de terminal lê argumento por `sw_argv`, chama a regra pelo service (como a rota e o job) e imprime
       o uso quando falta argumento, com `exit(1)`.
    4. Os scripts ficam em `bin/<verbo>-<coisa>.php`, e a pasta só existe quando há script. [usuário]
24. **Website.**
    1. O fonte fica em `webpack/{js,css,vuejs}` e compila para `www/assets/{js,css}`. A imagem fixa fica em
       `www/assets/img`, e o template usa sempre `asset()`.
    2. O `sitemap.xml` sai pelo `SysWeb\SEO\Sitemap` do core, com a lista de páginas num `SitemapService` e o
       controller fino. O `www/robots.txt` é fixo e aponta o sitemap.
    3. O Vue do website fica em `webpack/vuejs/`, como mais uma entrada do mesmo webpack; a página Twig só
       reserva o lugar. [usuário]
24b. **Formatação do `.twig`.**
    - 4 espaços: cada `{% block %}`, `{% for %}`, `{% if %}` e cada elemento HTML filho entra um nível.
    - Espaço dentro dos delimitadores (`{{ x }}`, `{% if x %}`).
    - Linha em branco entre os `{% block %}` e entre as partes grandes da página.
    - Tag que passaria de ~120 caracteres leva um atributo por linha, com o `>` na linha do conteúdo.
    - `{# #}` só para o porquê.
    - Uma macro por definição, com linha em branco entre elas, e sem HTML gigante numa linha.

    É aplicada pelo `twig-cs-fixer` (`vincentlanglet/twig-cs-fixer`), que a etapa 0 instala no website.
    **Suposição a validar:** que o `twig-cs-fixer` faz essas regras; o que ele não fizer, a IA confere.
    [usuário]
25. **`AGENTS.md` no molde do projeto, sem as regras gerais.** As seções são:
    - o título com o nome do projeto;
    - a linha da sw-standards-php;
    - O que é;
    - Leia nesta ordem (com o `docs/sw-standards/config.md`);
    - Comandos;
    - Armadilhas deste projeto;
    - Dívida aberta (com o `andamento.md`);
    - O que NÃO fazer sem pedir.

    As regras gerais de código saem do `AGENTS.md`, porque vivem na skill. O `CLAUDE.md` só aponta para o
    `AGENTS.md`, e só se já existir. O `CHANGELOG.md` existe quando a API é consumida por terceiros. [usuário]
26. **WebSocket: fica para o core.** Não entra regra; o pedido foi anotado (item 28 da lista interna). [usuário]
26b. **SSE do core (`SysWeb\Sse`) para o servidor avisar o navegador.**
    1. Use quando o servidor avisa que algo terminou ou mudou.
    2. `Channel::listen` recebe o closure `fn() => $this->response->sse()`, nunca o stream já aberto. Com o Redis
       fora, a resposta sai 500 e não 200.
    3. O canal sai do usuário autenticado, pelo `EChannel` (`EChannel::USER->name($idUser)`), nunca da request.
    4. `publish` depois do commit, com frase genérica, sem `getMessage()`.
    5. `max_seconds` e `heartbeat` ficam no bloco `sse` do config.

    A autenticação do stream é pelo core: numa rota `authJwt`, use `->tokenFromQuery()` e mande o token na query
    do `EventSource`; numa rota `authSession`, o cookie basta [visto: core system/Rota/Rota.php:39,
    DOCUMENTATION.md:747]. (Corrigido na revisão final: a primeira versão dizia que isso faltava no core.) [usuário] [visto: core system/Sse/Channel.php:60-66, Response.php:44-56]
27. **Log, Docker e php.ini: não entram.** O log (erro técnico no `error_log` e alerta acionável no Discord, sem
    dado pessoal) foi pedido ao core. `HEALTHCHECK` e `php.ini` de produção não entram. [usuário]
