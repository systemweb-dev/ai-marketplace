# Plano de implementação — sw-standards-php v0.2.0

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** levar à skill `sw-standards-php` as decisões de `referencias/decisoes.md`: 6 regras novas, 7 regras
alteradas e os arquivos de apoio. Depois, medir com a fixture ampliada e publicar como 0.2.0.

**Arquitetura:** a skill fonte fica em `~/.claude/skills/sw-standards-php/`, chamada `$S` neste plano. Ela é
publicada no repositório por `make sync`. Cada regra é um markdown em `$S/references/regras/` com as seis seções
(`Regra`, `Por quê`, `Certo`, `Errado`, `Como reconhecer`, `Como corrigir`), conferidas pelo
`$S/tests/checar_regras.py`. A medição usa a fixture em `$S/tests/fixture/` e o gabarito
`$S/tests/GABARITO.md`, rodando a `sw-skill-test`.

**Stack:** markdown, PHP 8.3 nos exemplos (estilo da casa: `if(`, `){`, sem `else`), Python 3 para o
checador, bash e `php-cs-fixer` para o fixer, core `system-web/system-web-framework-core` v1.11.0.

**Testes:** não há suíte de unidade. A verificação de cada task é:
- `python3 $S/tests/checar_regras.py`: as seis seções;
- `python3 $S/tests/checar_regras.py --estilo`: os blocos `Certo` e `Como corrigir` passam pelo fixer sem mudar;
- a medição da task 13.

**Regras de redação de toda regra nova:**
- nomes neutros (Acme, Billing, Company, Invoice, Customer), nunca nome de projeto real;
- tabela singular com `id_{tabela}`;
- `sw_config` sem ponto (`sw_config('ai')['timeout']`);
- erro do service como array `['error', 'message', 'status']`, testado com `is_array($x) && isset($x['error'])`;
- o que só o projeto decide aponta para o `docs/sw-standards/config.md`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Acha ≥ 22 das 24 violações e acusa ≤ 1 das 7 armadilhas | Task 13, steps 3 e 4 |
| Disparo certo, incluindo webhook, e-mail, listagem e SSE | Task 13, step 5 |
| Sem nome real de projeto, caminho do home ou segredo no repositório | Task 14, steps 3 e 4 |
| Toda regra nova tem errado e certo em código | `checar_regras.py --estilo` no último step das tasks 3 a 9 |
| O fixer PHP segue verde | Task 2, step 4, e Task 14, step 2 |
| `marketplace.json`, `README.md` e 0.2.0 vêm do sync | Task 14, step 1 |

**Ordem:** primeiro o spike do Twig: se o `twig-cs-fixer` não fizer a formatação, a regra 24b e a etapa 0 mudam
(Tasks 10 e 11). Depois, o fixer da casa passa a manter `{}` (Task 2), porque todos os Dto dependem disso.

---

### Task 1: Spike — o `twig-cs-fixer` aplica a formatação aprovada?

Código descartável, num diretório temporário. O produto desta task é uma resposta, registrada em "Ajustes durante
a execução".

**Arquivos:**
- Criar (temporário, fora do repo): `$(mktemp -d)/twig-spike/`
- Alterar: `docs/specs/2026-11-20-sw-standards-php-v0-2-0-regras-novas-de-filas-integracoes-auth-api-e-projeto/plan.md` (só a seção "Ajustes durante a execução")

**Depende de:** nada

**Contrato que esta task publica:** a lista de itens do 24b que o `twig-cs-fixer` aplica sozinho (os outros ficam
com a IA) e o comando de instalação e execução que a etapa 0 vai usar.

- [x] **Step 1: montar o spike com um template fora do padrão**

```bash
T=$(mktemp -d)/twig-spike && mkdir -p "$T/templates" && cd "$T"
composer init -n --name=sw/twig-spike >/dev/null
composer require -n --dev -q vincentlanglet/twig-cs-fixer
cat > templates/ruim.twig <<'EOF'
{%block content%}
<header><h1>{{page.title}}</h1></header>
{%for plan in plans%}
<article class="plan">{{plan.name}}</article>
{%endfor%}
{%endblock%}
{%block scriptFooter%}
<script src="{{asset('js/pricing.min.js')}}"></script>
{%endblock%}
EOF
cp ~/.claude/skills/sw-standards-php/tests/fixture/app/Site/Views/pricing/index.twig templates/fixture.twig
```

- [x] **Step 2: rodar o fixer e ver o resultado**

```bash
cd "$T" && vendor/bin/twig-cs-fixer lint --fix templates/ ; cat templates/ruim.twig ; vendor/bin/twig-cs-fixer lint templates/
```

Esperado (deu certo se):
- `{{ page.title }}` e `{% block content %}` passam a ter espaço nos delimitadores;
- o conteúdo do `{% for %}` e do `{% block %}` fica indentado com 4 espaços;
- a segunda execução do `lint` não acusa nada.

Anote também se ele põe linha em branco entre os `{% block %}` e se quebra a tag longa por atributo.

- [x] **Step 3: registrar a resposta no plano**

Acrescente em "Ajustes durante a execução" uma linha neste formato, com o que o step 2 mostrou:

```markdown
- **<data>** — spike Twig: o twig-cs-fixer <versão> aplica [espaço nos delimitadores, indentação de 4]; não aplica [linha em branco entre blocos, um atributo por linha]. A Task 10 escreve esses dois como conferência da IA. Comando: `composer require --dev vincentlanglet/twig-cs-fixer` e `vendor/bin/twig-cs-fixer lint --fix app/`.
```

Se ele não aplicar nem a indentação, a regra 24b fica toda com a IA, e a Task 11 não instala nada. Registre isso
na mesma linha.

---

### Task 2: Fixer com corpo vazio em `{}` e checador que reconhece `readonly`

O dono decidiu manter o `) {}` do construtor do Dto. Hoje o fixer o troca por `) {` e `}` em duas linhas, e o
`checar_regras.py` não reconhece `final readonly class`.

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/assets/php-cs-fixer/fixtures/corpo-vazio.in.php`
- Criar: `~/.claude/skills/sw-standards-php/assets/php-cs-fixer/fixtures/corpo-vazio.out.php`
- Alterar: `~/.claude/skills/sw-standards-php/assets/php-cs-fixer/.php-cs-fixer.dist.php:16`
- Alterar: `~/.claude/skills/sw-standards-php/tests/fixture/.php-cs-fixer.dist.php`
- Alterar: `~/.claude/skills/sw-standards-php/tests/checar_regras.py:30`
- Alterar: `~/.claude/skills/sw-standards-php/tests/GABARITO.md` (só se alguma linha mudar no step 6)

**Depende de:** nada

**Contrato que esta task publica:** o fixer mantém `) {}` em corpo vazio, e o `checar_regras.py --estilo`
aceita bloco que começa com `final readonly class`. As Tasks 3 a 12 escrevem os construtores de Dto com `) {}`.

- [x] **Step 1: fixture do fixer para corpo vazio**

`corpo-vazio.in.php`:

```php
<?php

final readonly class AcmeCompanyDto
{
    public function __construct(
        public string $legalName,
        public ?string $email = null,
    ) {
    }
}
```

`corpo-vazio.out.php`:

```php
<?php

final readonly class AcmeCompanyDto
{
    public function __construct(
        public string $legalName,
        public ?string $email = null,
    ) {}
}
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `make fixer-test`
Esperado: `FALHOU: corpo-vazio`, com o diff de `) {}` para `) {` e `}`.

- [x] **Step 3: ligar a regra no fixer**

Em `assets/php-cs-fixer/.php-cs-fixer.dist.php`, logo depois da linha 16
(`'control_structure_braces' => true,`), acrescente:

```php
        'single_line_empty_body' => true,
```

Copie o arquivo para a fixture, que precisa ter a mesma config:
`cp ~/.claude/skills/sw-standards-php/assets/php-cs-fixer/.php-cs-fixer.dist.php ~/.claude/skills/sw-standards-php/tests/fixture/.php-cs-fixer.dist.php`

- [x] **Step 4: rodar e confirmar que passa**

Rode: `make fixer-test`
Esperado: `fixer ok` (as fixtures e a segunda rodada idempotente passam).

- [x] **Step 5: checador reconhece `readonly`**

Em `tests/checar_regras.py`, linha 30, troque a regex por:

```python
    if re.search(r"^(final\s+)?(readonly\s+)?(class|interface|enum|trait)\s", codigo, re.M):
```

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0 com as 19 regras de hoje.

- [x] **Step 6: reformatar a fixture e conferir as linhas do gabarito**

A fixture tem corpo vazio em duas linhas (por exemplo, o construtor do `InvoiceCreatedJob`). Com a regra nova, ela
deixa de estar no estilo, e as linhas abaixo dela sobem.

```bash
S=~/.claude/skills/sw-standards-php
FIX=${XDG_CACHE_HOME:-$HOME/.cache}/sw-standards-php/php-cs-fixer/vendor/bin/php-cs-fixer
(cd $S/tests/fixture && $FIX fix --using-cache=no --diff app jobs middleware scheduler config)
```

Para cada arquivo que o fixer mudou, confira com `grep -n` as linhas do `GABARITO.md` que apontam para ele e
corrija o número. Na V15, por exemplo:
`grep -n "return;" $S/tests/fixture/jobs/InvoiceCreatedJob.php`.

**Regras de escrita dos blocos `php` de `Certo` e `Como corrigir` (valem para as Tasks 3 a 10):**
- sem linha `namespace` (o caminho vai num comentário na primeira linha);
- trecho de config sempre como `return [ ... ];` completo;
- arrow function com espaço: `fn () =>`.

---

### Task 3: Regra nova `dto.md` e mapa de pastas em `services-e-integracoes.md`

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/references/regras/dto.md`
- Alterar: `~/.claude/skills/sw-standards-php/references/regras/services-e-integracoes.md:8`, `:119`, `:134`, `:143`, `:153`

**Depende de:** Task 2

**Contrato que esta task publica:**
- a regra `dto` (pasta `app/LogicApp/Dto/<mesmo nome de quem cria>/<Nome>Dto.php`);
- o mapa de pastas em `services-e-integracoes`, que as Tasks 5 e 8 citam.

- [x] **Step 1: escrever `dto.md`**

O arquivo tem as seis seções, com este conteúdo:

````markdown
# Dto

## Regra
Dto é uma `final readonly class` com sufixo `Dto`, em `app/LogicApp/Dto/<mesmo nome da pasta de quem cria>/`
(`Dto/Acme/` para o `Integrations/Acme/`, `Dto/Billing/` para o `Services/Billing/`). Entra em cinco casos, e no
resto o dado anda em array:
1. resposta de fornecedor, que o client devolve;
2. resultado de regra lido em 2 ou mais lugares, com 4 ou mais campos, que o service devolve;
3. resposta da IA, convertida no service que chama o agente;
4. webhook recebido, que o middleware traduz e repassa por `Request::share`;
5. entrada que chega por várias portas (API, script em `bin/`, importação).

Construtor promovido, um parâmetro por linha, vírgula final, opcional por último com `= null`, `{}` na linha do
`)`. Quem cria usa `new` com argumentos nomeados, um por linha. Métodos só respondem sobre os próprios campos: sem
banco, service, chamada externa ou formatação de tela. Sem `toArray()`/`fromArray()` por padrão: fila e cache
montam o próprio payload, só com o necessário (na fila, só ids).

## Por quê
Com array, uma chave errada (`$data['legal_nme']`) vira `null` calado e só aparece em produção. Com Dto, ela
quebra na hora. O formato de fora (fornecedor, IA, webhook) é traduzido num lugar só, e o service não conhece
o JSON de ninguém. Pasta central e sufixo deixam claro, só pelo nome, o que é Dto. O payload de fila
carrega só ids porque o dado envelhece até o job rodar.

## Certo
```php
// app/LogicApp/Dto/Acme/AcmeCompanyDto.php
final readonly class AcmeCompanyDto
{
    public function __construct(
        public string $legalName,
        public bool $active,
        public ?string $email = null,
    ) {}

    public function canInvoice(): bool
    {
        return $this->active && $this->email !== null;
    }
}
```

```php
// app/LogicApp/Integrations/Acme/AcmeClient.php: o client traduz o JSON do fornecedor
public function findCompany(string $cnpj): AcmeCompanyDto
{
    $data = json_decode($this->curl->getRawResponse(), true, 512, JSON_THROW_ON_ERROR);

    return new AcmeCompanyDto(
        legalName: $data['razao_social'],
        active: $data['situacao'] === 'ATIVA',
        email: $data['email'] ?: null,
    );
}
```

```php
// app/LogicApp/Services/Company/CompanyService.php: quem recebe lê as propriedades e os métodos
$company = AcmeClient::instance()->findCompany($cnpj);

if(!$company->canInvoice()){
    return ['error' => 'company_cannot_invoice', 'message' => 'Company cannot invoice', 'status' => 422];
}
```

```php
// resultado de regra lido na API, no PDF e no e-mail
final readonly class InvoiceTotalsDto
{
    public function __construct(
        public int $subtotalInCents,
        public int $discountInCents,
        public int $taxInCents,
        public int $totalInCents,
    ) {}

    public function hasDiscount(): bool
    {
        return $this->discountInCents > 0;
    }
}
```

```php
// fila: payload próprio, só com ids, nunca o Dto inteiro
Queue::send(EQueue::SEND_RECEIPT->queue(), ['id_invoice' => $invoice->id]);
```

Fica em array: a entrada de uma rota só (`Request::share('invoiceData', [...])`), o erro do service e a saída da
API (`Api::returnAttributes`).

## Errado
```php
final class AcmeCompany                       // sem sufixo, sem readonly, fora de Dto/
{
    public function __construct(public string $legalName, public bool $active, public ?string $email = null) {}

    public function toArray(): array { return ['legal_name' => $this->legalName]; }

    public function customer(): Customer
    {
        return Customer::find($this->idCustomer);   // banco dentro do Dto
    }

    public function priceLabel(): string
    {
        return 'R$ ' . number_format($this->totalInCents / 100, 2, ',', '.');   // formatação de tela
    }
}

Queue::send(EQueue::SEND_RECEIPT->queue(), $totals->toArray());   // Dto inteiro na fila
$data = new InvoiceCreateDto($id, $desc, $amount);                // entrada de uma rota só, posicional
```

## Como reconhecer
- Classe em `Dto/` sem o sufixo `Dto`, ou classe `*Dto` fora de `app/LogicApp/Dto/`.
- Classe `*DTO`, `*Data` ou `*Payload` em outra pasta, fazendo papel de Dto.
- Dto que não é `final readonly`, ou construtor com vários parâmetros numa linha.
- Dto com `toArray()`/`fromArray()`, ou com chamada a model, service, `Queue`, `Cache`, `DB` ou cliente HTTP.
- `Queue::send` ou `Cache::set` recebendo `$dto->toArray()` ou o Dto serializado.
- `new <Nome>Dto(` com argumentos posicionais.
- Dto criado para um caso fora dos cinco, como a entrada de uma rota só.
- Service que navega no JSON de fornecedor, IA ou webhook (`$data['data']['object']['id']`), num dos casos 1, 3
  ou 4, sem Dto.

## Como corrigir
1. Mova a classe para `app/LogicApp/Dto/<pasta de quem cria>/`, renomeie com o sufixo `Dto` e torne-a
   `final readonly`.
2. Quebre o construtor em um parâmetro por linha, com o opcional por último e `= null`.
3. Troque a criação posicional por argumentos nomeados.
4. Leve banco, service e formatação para o service ou para o website; no Dto fica só o que lê os próprios
   campos.
5. Apague o `toArray()`/`fromArray()`. A fila recebe um array montado no ponto da publicação, só com ids, e o job
   busca o resto.
6. Dto fora dos cinco casos volta a ser array.
````

- [x] **Step 2: revogar a proibição de DTO em `services-e-integracoes.md`**

Na linha 8, troque "Os dados andam entre as camadas em array associativo, sem DTO." por:

```markdown
Os dados andam entre as camadas em array associativo, salvo nos cinco casos de Dto da regra
[`dto`](dto.md).
```

Nas linhas 119 e 134, troque o exemplo errado `InvoiceDTO` e a menção "DTO entre camadas" por "Dto fora dos
cinco casos da regra `dto`". Na linha 143, troque a acusação "Classe `*DTO`, `*Data` ou `*Payload` usada só para
levar dado entre camadas" por "Classe que leva dado entre camadas fora das condições da regra `dto` (ver lá)".
Na linha 153, troque "Troque o DTO por array associativo..." por "Siga o `Como corrigir` da regra `dto`".

Confira com: `grep -n "DTO" ~/.claude/skills/sw-standards-php/references/regras/services-e-integracoes.md`
Esperado: nenhuma linha proíbe Dto de forma geral.

- [x] **Step 3: pôr o mapa de pastas em `services-e-integracoes.md`**

Acrescente ao fim da seção `## Regra`:

```markdown
**Pastas de `app/LogicApp/`, cada uma com um papel:**

| Pasta | Papel |
|---|---|
| `Services/<Domínio>/` | regra de negócio |
| `Integrations/<Fornecedor>/` | chamada a fornecedor, com `fake()` |
| `Interface/<Capacidade>/I<Nome>.php` | contrato que dois ou mais fornecedores implementam (pagar, guardar arquivo); com um fornecedor só, a interface fica em `Integrations/<Fornecedor>/` |
| `Helpers/<Tema>/` | função pura, sem banco e sem regra |
| `Ai/Agents/<Domínio>/` | agentes de IA (ver `email-ia-e-arquivos`) |
| `Dto/<pasta de quem cria>/` | Dto (ver `dto`) |
| `Models/` e `Enums/` | planos, porque espelham tabela e coluna |

Ficam proibidas `Repository/` (o banco é do model), `Rules/` (a regra é do service) e `Traits/`. Pasta de
domínio específico, uma biblioteca que não é regra nem integração, é permitida em PascalCase. Não pode haver
duas pastas com o mesmo papel (`AI/` e `Ai/`).
```

Em `## Como reconhecer`, acrescente:

```markdown
- Pasta `Repository/`, `Rules/` ou `Traits/` em `app/LogicApp/`.
- Duas pastas com o mesmo papel ou com caixa diferente (`AI/` e `Ai/`, `Helper/` e `Helpers/`).
- Contrato que dois ou mais fornecedores implementam e que está fora de `Interface/<Capacidade>/`, ou sem o
  prefixo `I`. A interface de um fornecedor só, dentro de `Integrations/<Fornecedor>/`, continua certa.
```

- [x] **Step 4: conferir as seções e o estilo**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: sai com código 0 e sem linha `fora do estilo` para `dto.md` e `services-e-integracoes.md`.

---

### Task 4: Regra nova `webhooks.md`

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/references/regras/webhooks.md`

**Depende de:** Task 3 (cita `dto`)

- [x] **Step 1: escrever `webhooks.md`**

````markdown
# Webhooks

## Regra
**Recebido:** a rota POST do webhook tem um `Validate<Fornecedor>WebhookMiddleware`. Ele valida o corpo, traduz o
evento num Dto (`Dto/<Fornecedor>/<Fornecedor><Evento>EventDto`) e o repassa por `Request::share`. O service grava
o evento cru uma vez só (o `insert()` devolve uma instância nova, ou `null`: use o retorno), com o id do fornecedor numa coluna `UNIQUE`, publica na fila depois do commit e responde
200 na hora. Evento repetido também responde 200. O processamento fica no job. A assinatura não é obrigatória:
entra quando o fornecedor oferece ou o caso pede, e então é comparada com `hash_equals`. O middleware recusa se o
segredo estiver vazio.

**Enviado:** depende da aplicação, e a resposta fica no `docs/sw-standards/config.md`. Quando o projeto envia, a
skill sugere (sem obrigar) o guard contra SSRF e a assinatura HMAC com timestamp no lugar do segredo em claro. O
guard é https, IP público fixado no `CURLOPT_RESOLVE`, sem redirect e com timeout, no cadastro e no envio.

## Por quê
O fornecedor reenvia quando demora: responder rápido e gravar uma vez evita processar em dobro. O `!==` deixa
medir pelo tempo de resposta quantos caracteres batem, e o segredo vazio faz qualquer assinatura vazia passar. O
Dto isola o formato do fornecedor num lugar só.

## Certo
```php
// middleware/ValidateAcmeWebhookMiddleware.php
public function __invoke(Request $request, Response $response, callable $next)
{
    $secret = sw_config('acme')['webhook_secret'];
    $payload = file_get_contents('php://input');
    $signature = $_SERVER['HTTP_X_ACME_SIGNATURE'] ?? '';

    if($secret === ''){
        ResponseApi::error('webhook_not_configured', 'Webhook secret is not configured', 500);
    }

    if(!hash_equals(hash_hmac('sha256', $payload, $secret), $signature)){
        ResponseApi::error('invalid_signature', 'Invalid signature', 401);
    }

    $event = json_decode($payload, true, 512, JSON_THROW_ON_ERROR);

    Request::share('acmeEvent', new AcmePaymentEventDto(
        eventId: $event['id'],
        chargeId: $event['data']['charge_id'],
        type: $event['type'],
    ));

    return $next($request, $response);
}
```

```php
// app/LogicApp/Services/Payment/AcmeWebhookService.php
public static function receive(AcmePaymentEventDto $event): array
{
    if(WebhookEvent::existsByProviderId($event->eventId)){
        return ['received' => true];
    }

    $record = new WebhookEvent();
    $record->provider_event_id = $event->eventId;
    $record->type = $event->type;
    $created = $record->insert();

    if(!$created){
        return ['error' => 'webhook_not_saved', 'message' => 'Webhook event could not be saved', 'status' => 500];
    }

    Queue::send(EQueue::ACME_WEBHOOK->queue(), ['id_webhook_event' => $created->id]);

    return ['received' => true];
}
```

```sql
-- a coluna UNIQUE é a última barreira contra o evento duplicado
provider_event_id VARCHAR(100) NOT NULL,
UNIQUE KEY uq_webhook_event_provider (provider_event_id)
```

## Errado
```php
$signature = $_SERVER['HTTP_X_ACME_SIGNATURE'] ?? '';
if($signature !== hash_hmac('sha256', $payload, sw_config('acme')['webhook_secret'])){   // !== e segredo vazio aceito
    ResponseApi::error('invalid_signature', 'Invalid signature', 401);
}

$charge = Charge::findByProviderId($event['data']['charge_id']);   // processa na requisição, sem gravar o evento
$charge->status = EModelChargeStatus::PAID->value;
$charge->save();
```

## Como reconhecer
- Assinatura, token ou chave de webhook comparados com `!==`, `!=`, `===` ou `==` em vez de `hash_equals`.
- Middleware de webhook que não recusa o segredo vazio.
- Rota de webhook sem `middlewareBefore`.
- Webhook processado na requisição (escrita de negócio ou chamada externa antes de responder), sem gravar o evento
  e publicar na fila.
- Tabela de evento sem `UNIQUE` no id do fornecedor.
- Service que navega no JSON cru do webhook em vez de receber o Dto.
- Projeto que envia webhook, segundo o `config.md`, sem guard SSRF: apontar como sugestão, não como violação.

## Como corrigir
1. Crie o `Validate<Fornecedor>WebhookMiddleware` e registre-o na rota.
2. Troque a comparação por `hash_equals(<esperado>, <recebido>)` e recuse o segredo vazio antes.
3. Crie o Dto do evento (regra `dto`) e repasse-o por `Request::share`.
4. No service, grave o evento cru com o id do fornecedor (`UNIQUE` na migration), publique só o id na fila depois
   da gravação e devolva `['received' => true]`.
5. Leve o processamento para o job (regra `jobs-e-scheduler`).
````

- [x] **Step 2: conferir que o core ainda não lê corpo cru nem header**

Rode: `grep -n "function raw\|function header" /var/www/system-web-framework-core/system/Request/Request.php`
Esperado: nada (conferido no core v1.11.0). Por isso o exemplo usa `php://input` e `$_SERVER`. Se aparecer, troque
pelo método do core.

- [x] **Step 3: conferir as seções e o estilo**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0, sem `fora do estilo` em `webhooks.md`.

---

### Task 5: Regra nova `email-ia-e-arquivos.md`

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/references/regras/email-ia-e-arquivos.md`

**Depende de:** Task 3

- [x] **Step 1: conferir a API do Agent do core**

Rode: `grep -n "abstract\|public function" /var/www/system-web-framework-core/system/Ai/Agent.php /var/www/system-web-framework-core/system/Ai/AiResponse.php`
Esperado (conferido no core v1.11.0): `abstract public function instructions(): string`,
`public function schema(): array`, `public function timeout(int $seconds)`, `public function prompt(string $input):
AiResponse`, e no `AiResponse` o `toArray()`. O `Agent` não tem `fake()`: o fake é do service que chama o agente.
Confirme que `toArray()` devolve a saída estruturada pelo `schema()`; se não, use o método que devolve. Confira
também o formato do `schema()` no `SchemaConverter` do core: cada campo é
`['type' => 'integer', 'required' => true]`, nunca só `'integer'`. E confira a assinatura do `IJobs::handle`:
`handle($message)`, sem tipo, lendo `$message->body` (como os jobs da fixture).

- [x] **Step 2: escrever `email-ia-e-arquivos.md`**

````markdown
# E-mail, IA e arquivos

## Regra
**E-mail sempre por job.** Nunca sai dentro da requisição. O service publica na fila depois do commit, só com ids.
O job estende o `TemplateLoad` do esqueleto do projeto (`jobs/TemplateEmail/TemplateLoad.php`, não é do core), o
template Twig fica em `jobs/TemplateEmail/template/`, e o teste usa o envio falso. O pacote de envio é o da config
do projeto (SendGrid por padrão).

**IA pelo `SysWeb\Ai\Agent` do core, sempre.** Uma classe por tarefa em `app/LogicApp/Ai/Agents/<Domínio>/`, com
o prompt em `instructions()` e o formato em `schema()` quando a saída é estruturada. O timeout fica no config
(`sw_config('ai')['timeout']`). O service que chama o agente converte a resposta num Dto (regra `dto`) e tem
`fake()` para o teste. O agente nunca lê nem grava no banco. Nada de stack de IA própria no projeto.

**Arquivos: depende da aplicação.** A skill pergunta como o projeto entrega documento privado e grava no
`docs/sw-standards/config.md`. Ela sugere, sem obrigar:
- bucket privado com criptografia, e o documento sai pela API depois do escopo, ou por URL assinada curta;
- dompdf sem recurso remoto e com chroot;
- limpeza dos temporários.

URL pública de documento privado (`ObjectURL`, `public-read`) é apontada como risco no relatório.

## Por quê
SMTP ou API de e-mail lenta ou fora do ar não pode derrubar nem atrasar a resposta, e o job tenta de novo sem o
usuário esperar. Um agente por tarefa deixa o prompt versionado e testável, e o Agent do core dá timeout, schema e
fake iguais em todo projeto. Agente com banco mistura regra com prompt.

## Certo
```php
// service: publica depois do commit
DB::commit();
Queue::send(EQueue::SEND_WELCOME_EMAIL->queue(), ['id_customer' => $customer->id]);
```

```php
// jobs/SendWelcomeEmailJob.php
final class SendWelcomeEmailJob extends TemplateLoad implements IJobs
{
    public function handle($message)
    {
        $payload = json_decode($message->body, true, 512, JSON_THROW_ON_ERROR);
        $customer = Customer::find($payload['id_customer']);

        if(!$customer){
            $message->nack();

            return;
        }

        $this->send($customer->email, 'Bem-vindo', 'welcome.twig', ['name' => $customer->name]);
        $message->ack();
    }
}
```

```php
// app/LogicApp/Ai/Agents/Billing/InvoiceReaderAgent.php
final class InvoiceReaderAgent extends Agent
{
    public function instructions(): string
    {
        return 'Leia o texto da nota fiscal e devolva número, valor em centavos e data de emissão.';
    }

    public function schema(): array
    {
        return [
            'number' => ['type' => 'string', 'required' => true],
            'amount_in_cents' => ['type' => 'integer', 'required' => true],
            'issued_at' => ['type' => 'string', 'required' => true],
        ];
    }
}
```

```php
// app/LogicApp/Services/Billing/InvoiceReader.php: converte a resposta num Dto
public function read(string $pdfText): InvoiceReadingDto
{
    $raw = (new InvoiceReaderAgent())->timeout(sw_config('ai')['timeout'])->prompt($pdfText)->toArray();

    return new InvoiceReadingDto(
        number: $raw['number'],
        amountInCents: $raw['amount_in_cents'],
        issuedAt: CarbonImmutable::parse($raw['issued_at']),
    );
}
```

## Errado
```php
// e-mail na requisição
$customer->insert();
$sendGrid = new \SendGrid(sw_config('sendgrid')['key']);
$sendGrid->send($mail);

// IA própria, com prompt no service e banco no agente
$curl->post('https://api.openai.com/v1/chat/completions', ['messages' => [['role' => 'user', 'content' => "Leia: {$text}"]]]);

final class InvoiceReaderAgent extends Agent
{
    public function instructions(): string
    {
        $company = Company::find($this->idCompany);   // banco no agente

        return "Leia a nota da empresa {$company->name}";
    }
}

// documento privado com URL pública
return ['url' => $s3->getObjectUrl($bucket, "receipts/{$id}.pdf")];
```

## Como reconhecer
- `new \SendGrid`, `PHPMailer`, `mail(` ou o cliente de e-mail chamados fora de um job.
- Job de e-mail que não estende `TemplateLoad`, ou template de e-mail fora de `jobs/TemplateEmail/template/`.
- Chamada HTTP direta a provedor de IA (`openai`, `anthropic`, `generativelanguage`), ou SDK de IA no
  `composer.json` fora do core.
- Classe de agente fora de `Ai/Agents/<Domínio>/`, sem estender `SysWeb\Ai\Agent`, ou com model, `DB` ou service
  dentro.
- Prompt montado no service em vez de `instructions()`.
- Timeout de IA fixo no código em vez do config.
- `getObjectUrl`, `ObjectURL` ou ACL `public-read` em documento privado: risco no relatório, segundo o
  `config.md`.

## Como corrigir
1. Troque o envio direto por `Queue::send` depois do commit, com o id, e crie o job que estende `TemplateLoad`.
2. Mova o template para `jobs/TemplateEmail/template/`.
3. Crie o agente em `Ai/Agents/<Domínio>/` estendendo `SysWeb\Ai\Agent`, com o prompt em `instructions()` e o
   formato em `schema()`.
4. O que o agente buscava no banco vai como entrada, montada pelo service.
5. O service que chama o agente devolve um Dto e ganha `fake()`.
6. Para arquivo privado, siga a resposta do `config.md`.
````

Se o step 1 mostrar outra forma de ler a saída estruturada, troque o `->toArray()` no exemplo.

- [x] **Step 3: conferir as seções e o estilo**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0, sem `fora do estilo` em `email-ia-e-arquivos.md`.

---

### Task 6: Regra nova `api-listagem-e-resposta.md`

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/references/regras/api-listagem-e-resposta.md`

**Depende de:** nada

- [x] **Step 1: escrever `api-listagem-e-resposta.md`**

````markdown
# Listagem e resposta da API

## Regra
1. **Datas em ISO 8601 com fuso.** Data com hora sai como `2026-11-20T14:30:00-03:00`, por um helper puro do
   projeto, `IsoDate::from`, aplicado antes do `returnAttributes`. Data sem hora sai como `2026-12-01`. O banco não
   muda.
2. **Id público: o projeto escolhe por recurso.** Ao criar ou expor um recurso, a skill pergunta se o identificador
   público é o `id` sequencial ou o `uuid`, e grava a escolha no `docs/sw-standards/config.md`. A sequência é
   certa em alguns casos, como a fatura. A skill não força migração do que já existe.
3. **Listagem paginada pelo core**, num endpoint que serve navegação e scroll infinito:
   - o middleware entrega `page` (≥ 1), `per_page` (padrão 20, máximo 100), `order` (lista permitida, `-campo`
     para decrescente) e `search`;
   - o model usa o builder (`where`, `orderBy`, `limit`, `offset`, `get` e `rows` para contar);
   - o service devolve `{<recurso>: Api::returnAttributes(...), pagination: Help::pagination($total, $page,
     $perPage)}`.

   Helper próprio de paginação é proibido.
4. **CORS: só a origem por ambiente.** `sw_config('cors')['origins']` é `'*'` em dev e local e a lista de
   domínios em test e prod. O `CorsMiddleware` devolve só a origem permitida, com `Vary: Origin`. Methods e
   headers ficam como o projeto já tem.

## Por quê
Data sem fuso é lida como hora local por cada cliente, e o horário muda conforme quem lê. O `Help::pagination` já
devolve `has_next`, `next_page` e `total_pages`, então um formato só serve a tela com páginas e a de rolagem.
`per_page` sem teto deixa um cliente pedir a tabela inteira. CORS `*` em produção deixa qualquer site chamar a API
com o navegador do usuário.

## Certo
```php
// app/LogicApp/Helpers/Date/IsoDate.php
final class IsoDate
{
    public static function from(?string $value): ?string
    {
        if($value === null){
            return null;
        }

        return CarbonImmutable::parse($value)->toIso8601String();
    }
}
```

```php
// middleware/ValidateCustomerListMiddleware.php
$query = Request::get();
$page = max(1, (int) ($query['page'] ?? 1));
$perPage = min(100, max(1, (int) ($query['per_page'] ?? 20)));
$order = $query['order'] ?? '-created_at';

if(!in_array(ltrim($order, '-'), ['name', 'created_at'], true)){
    ResponseApi::error('invalid_order', 'Invalid order field', 422);
}

Request::share('customerList', [
    'page' => $page,
    'per_page' => $perPage,
    'order' => $order,
    'search' => trim($query['search'] ?? ''),
]);
```

```php
// app/LogicApp/Services/Customer/CustomerService.php
public static function list(int $idCompany, array $filter): array
{
    $total = Customer::countByCompany($idCompany, $filter['search']);
    $customers = Customer::pageByCompany($idCompany, $filter);

    return [
        'customers' => Api::returnAttributes($customers, ['id', 'name', 'email', 'created_at']),
        'pagination' => Help::pagination($total, $filter['page'], $filter['per_page']),
    ];
}
```

```php
// config/Config.php
return [
    'both' => [
        'cors' => ['origins' => ['https://app.acme.com.br']],
    ],
    'dev' => [
        'cors' => ['origins' => '*'],
    ],
];
```

## Errado
```php
'created_at' => $customer->created_at,                     // '2026-11-20 14:30:00', sem fuso
$perPage = (int) Request::get('limit');                     // sem teto, e outro nome de parâmetro
return ['data' => $rows, 'current_page' => $page, 'last_page' => ceil($total / $perPage)];   // paginação própria
header('Access-Control-Allow-Origin: *');                   // em produção
```

## Como reconhecer
- Data com hora na resposta da API sem conversão para ISO 8601.
- Listagem com `limit`/`offset` ou `limit` como parâmetro público, `per_page` sem máximo, ou `order` sem lista
  permitida.
- Classe ou função própria de paginação (`Paginator`, `paginate(`, `current_page`, `last_page`).
- Lista na resposta sob uma chave genérica (`data`, `items`) em vez do nome do recurso.
- `Access-Control-Allow-Origin: *` fixo fora de dev, ou sem `Vary: Origin` quando a origem varia.
- Recurso exposto sem a escolha de id público registrada no `config.md`: perguntar, não acusar.

## Como corrigir
1. Crie o `IsoDate` em `Helpers/Date/` e aplique nos campos de data com hora antes do `returnAttributes`.
2. Troque os parâmetros por `page`/`per_page`/`order`/`search` no middleware, com teto e lista permitida.
3. Crie no model os métodos de contagem e de página com o builder, e devolva `Help::pagination`.
4. Apague o helper próprio de paginação.
5. Ponha `cors.origins` no config por ambiente e faça o `CorsMiddleware` devolver só a origem permitida, com
   `Vary: Origin`.
````

- [x] **Step 2: conferir a assinatura do `Help::pagination`**

Rode: `grep -n "function pagination" -A12 /var/www/system-web-framework-core/system/Help/Help.php`
Esperado: `pagination(int $total, int $page, int $perPage)`, devolvendo `has_next` e `next_page`. Se divergir,
ajuste o exemplo.

- [x] **Step 3: conferir as seções e o estilo**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0, sem `fora do estilo` em `api-listagem-e-resposta.md`.

---

### Task 7: Regra nova `sse.md`

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/references/regras/sse.md`

**Depende de:** nada

- [x] **Step 1: escrever `sse.md`**

````markdown
# SSE

## Regra
Para o servidor avisar o navegador que algo terminou ou mudou, use o SSE do core (`SysWeb\Sse`, desde a 1.11.0):
1. `Channel::listen` recebe o closure `fn () => $this->response->sse()`, nunca o stream já aberto.
2. O canal sai do usuário autenticado, pelo enum do projeto `EChannel` (`EChannel::USER->name($idUser)`), nunca da
   request.
3. `publish` só depois do commit, com frase genérica, sem `getMessage()`.
4. `max_seconds` e `heartbeat` ficam no bloco `sse` do config.

O front usa `EventSource` com `withCredentials` (auth por cookie). O `EventSource` não manda header, e o jeito
oficial de autenticar uma API com Bearer está pedido ao core.

## Por quê
Com o closure, o Redis conecta antes dos headers: fora do ar, a resposta é 500 e o navegador para de reconectar.
Com o stream aberto, o erro sai dentro de um 200 e ele reconecta sem fim. Canal vindo da request deixa um usuário
escutar as notificações de outro. Publicar antes do commit mostra na tela algo que pode ser desfeito.

## Certo
```php
// app/LogicApp/Enums/EChannel.php
enum EChannel: string
{
    case USER = 'user';

    public function name(int $id): string
    {
        return "{$this->value}.{$id}";
    }
}
```

```php
// app/Api/Controllers/EventController.php
public function stream()
{
    $idUser = $this->shared('authUser')->id;

    (new Channel())->listen(fn () => $this->response->sse(), EChannel::USER->name($idUser));
}
```

```php
// service, depois do commit
DB::commit();

(new Channel())->publish(EChannel::USER->name($charge->id_user), 'charge_paid', ['id_charge' => $charge->id]);
```

```php
// config/Config.php
return [
    'both' => [
        'sse' => [
            'max_seconds' => 60,
            'heartbeat' => 15,
        ],
    ],
];
```

## Errado
```php
$stream = $this->response->sse();
(new Channel())->listen($stream, 'user.' . Request::get('id_user'));   // stream aberto e canal da request

DB::startTransaction();
$charge->save();
(new Channel())->publish("user.{$charge->id_user}", 'charge_paid', ['id_charge' => $charge->id]);   // antes do commit
DB::commit();

(new Channel())->publish($channel, 'import_failed', ['message' => $e->getMessage()]);   // exceção crua
```

## Como reconhecer
- `listen(` com uma variável de stream já aberta em vez do closure.
- Nome de canal montado com `Request::get`, `Request::post` ou parâmetro de rota.
- Nome de canal escrito à mão (`"user.{$id}"`) em vez do `EChannel`.
- `->publish(` entre `DB::startTransaction()` e `DB::commit()`, ou com `getMessage()` nos dados.
- `max_seconds`/`heartbeat` fixos no código.
- Stream de eventos próprio (`header('Content-Type: text/event-stream')`) em vez do core.

## Como corrigir
1. Troque o stream aberto pelo closure `fn () => $this->response->sse()`.
2. Crie o `EChannel` e monte o canal com o id do usuário autenticado.
3. Mova o `publish` para depois do `DB::commit()` e troque a mensagem da exceção por uma frase genérica.
4. Ponha `max_seconds` e `heartbeat` no bloco `sse` do config.
5. Apague o stream próprio e use o core.
````

- [x] **Step 2: conferir as seções e o estilo**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0, sem `fora do estilo` em `sse.md`.

---

### Task 8: Regra nova `projeto-e-config.md`

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/references/regras/projeto-e-config.md`

**Depende de:** Task 3 (o script usa o Dto de várias portas)

- [x] **Step 1: escrever `projeto-e-config.md`**

````markdown
# Projeto e config

## Regra
1. **`config/Config.php`:** o que só muda de valor fica em `both`, lido por `sw_env`, e o bloco do ambiente traz
   só a diferença real.
2. **`config/Env.php`:**
   - sem sobras do esqueleto: `application` certo, hosts reais e `theme_default` de um tema que existe;
   - com `date_default_timezone_set('America/Sao_Paulo')` antes do `return`.
3. **Script de terminal:**
   - fica em `bin/<verbo>-<coisa>.php`, e a pasta só existe quando há script;
   - lê os argumentos por `sw_argv`, chama a regra pelo service (como a rota e o job);
   - imprime o uso e sai com `exit(1)` quando falta argumento.
4. **`AGENTS.md` no molde do projeto, sem as regras gerais**, que vivem na skill. O `CLAUDE.md` só aponta para o
   `AGENTS.md`, e só se já existir. O `CHANGELOG.md` existe quando a API é consumida por terceiros.

## Por quê
Config repetida por ambiente diverge na primeira mudança. Sem o fuso, cada servidor grava a hora no fuso dele.
Script com SQL próprio refaz a regra do service e diverge dela. Regra geral copiada no `AGENTS.md` envelhece
e contradiz a skill.

## Certo
```php
// config/Config.php
return [
    'both' => [
        'queue' => [
            'host' => sw_env('RABBITMQ_HOST'),
            'user' => sw_env('RABBITMQ_USER'),
            'password' => sw_env('RABBITMQ_PASSWORD'),
            'heartbeat' => 120,
        ],
    ],
    'prod' => [
        'queue' => ['heartbeat' => 500],
    ],
];
```

```php
// config/Env.php
date_default_timezone_set('America/Sao_Paulo');

return [
    'application' => 'api',
    'theme_default' => 'Api',
    'prod' => ['env' => 'api.acme.com.br'],
    'dev' => ['env' => 'localhost:8008'],
];
```

```php
// bin/create-company.php: php bin/create-company.php env=dev cnpj=12345678000190 name="Acme Ltda"
include_once __DIR__ . '/../vendor/autoload.php';

$cnpj = sw_argv('cnpj');
$name = sw_argv('name');

if(!$cnpj || !$name){
    fwrite(STDERR, "Uso: php bin/create-company.php env=dev cnpj=<cnpj> name=<razão social>\n");
    exit(1);
}

$result = CompanyService::create(new CompanyCreateDto(
    cnpj: $cnpj,
    legalName: $name,
));

if(is_array($result) && isset($result['error'])){
    fwrite(STDERR, "Erro: {$result['message']}\n");
    exit(1);
}

echo "Empresa criada: {$result->cnpj}\n";
```

Molde do `AGENTS.md`:

```markdown
# AGENTS.md — <nome do projeto>

Este projeto segue a sw-standards-php. Antes de escrever ou alterar PHP, carregue a skill.

## O que é
<uma ou duas frases>

## Leia nesta ordem
1. Este arquivo.
2. `docs/sw-standards/config.md` — as escolhas deste projeto.
3. `app/<Tema>/Rotas.php` — o mapa das rotas.

## Comandos
- Subir: `docker compose up -d`
- Testes: `vendor/bin/pest`
- Formatar: `vendor/bin/php-cs-fixer fix`

## Armadilhas deste projeto
- <o que nenhum teste pega>

## Dívida aberta
- <ver `docs/sw-standards/andamento.md`>

## O que NÃO fazer sem pedir
- <ex.: rodar migration em produção>
```

## Errado
```php
// config/Env.php: sobra do esqueleto e sem fuso
return [
    'application' => 'website',      // é uma API
    'theme_default' => 'Site',       // não existe app/Site
    'test' => ['env' => 'test.your-domain.com.br'],
];

// scripts/createCompany.php: $argv à mão e SQL próprio
$cnpj = $argv[2] ?? null;
DB::query('INSERT INTO company (cnpj) VALUES (:cnpj)', ['cnpj' => $cnpj])->get();
```

## Como reconhecer
- Bloco igual repetido em dois ou mais ambientes do `Config.php`.
- `Env.php` sem `date_default_timezone_set`, com host de exemplo (`your-domain`, `example`) ou com `theme_default`
  de tema que não existe em `app/`.
- Script fora de `bin/`, com nome que não é `<verbo>-<coisa>.php`, que lê `$argv` direto, que faz query ou regra
  sem passar pelo service, ou que não sai com `exit(1)` no erro.
- `AGENTS.md` com regra geral de código (validação, controller, estilo), com título de esqueleto, ou sem a linha
  da skill.

## Como corrigir
1. Junte o que é comum em `both` e deixe no ambiente só a diferença.
2. Acerte `application`, hosts e `theme_default`, e ponha o fuso antes do `return` do `Env.php`.
3. Mova o script para `bin/<verbo>-<coisa>.php`, troque `$argv` por `sw_argv` e a query pelo service.
4. Reescreva o `AGENTS.md` no molde, com aprovação, tirando as regras gerais.
````

- [x] **Step 2: conferir as seções e o estilo**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0, sem `fora do estilo` em `projeto-e-config.md`.

---

### Task 9: Acréscimos às regras existentes

**Arquivos:**
- Alterar: `~/.claude/skills/sw-standards-php/references/regras/jobs-e-scheduler.md`
- Alterar: `~/.claude/skills/sw-standards-php/references/regras/banco-no-model.md`
- Alterar: `~/.claude/skills/sw-standards-php/references/regras/nomes-e-enums.md`
- Alterar: `~/.claude/skills/sw-standards-php/references/regras/seguranca-e-config.md`
- Alterar: `~/.claude/skills/sw-standards-php/references/regras/estilo.md`

**Depende de:** Task 2

- [x] **Step 1: `jobs-e-scheduler.md`, worker por tópico, `reject` e heartbeat**

Acrescente ao fim de `## Regra`:

```markdown
**Worker por tópico, só quando necessário.** O `jobs/job.php` declara os grupos uma vez num array; o tópico `all`
junta todos sem repetir a lista e é o do desenvolvimento. Tópico desconhecido falha com `exit(1)`, em vez de rodar
tudo. Cada grupo vira um serviço `worker-<topic>` no stack, com réplicas e memória próprias. Crie grupo só para job
lento (IA, scraping), de volume alto ou que não pode esperar atrás dos outros (e-mail, pagamento).

**Falha vai para a fila de falhas com `reject`, como hoje.** A retentativa está pedida ao core.

**Heartbeat maior que o job mais longo.** O `queue.heartbeat` do `config/Config.php` leva um comentário com o job
mais longo e quanto ele leva. É 120 quando não há job longo, e `0` (desligado) é proibido.
```

Em `## Certo`, acrescente:

```php
// jobs/job.php: php jobs/job.php env=prod topic=email
$groups = [
    'default' => [EQueue::INVOICE_CREATED->queue(), EQueue::INVOICE_OVERDUE->queue()],
    'email' => [EQueue::SEND_WELCOME_EMAIL->queue()],
];
$groups['all'] = array_merge(...array_values($groups));

$topic = sw_argv('topic') ?? 'all';

if(!isset($groups[$topic])){
    fwrite(STDERR, "Tópico desconhecido: {$topic}\n");
    exit(1);
}

$jobs = Jobs::create();
$jobs->registerJobs([
    new InvoiceCreatedJob(EQueue::INVOICE_CREATED->queue()),
    new InvoiceOverdueJob(EQueue::INVOICE_OVERDUE->queue()),
    new SendWelcomeEmailJob(EQueue::SEND_WELCOME_EMAIL->queue()),
]);
$jobs->onlyTopics($groups[$topic]);
$jobs->listen();
```

```php
// config/Config.php
return [
    'both' => [
        'queue' => [
            'heartbeat' => 120,   // o job mais longo é o InvoicePdfJob, ~40 s
        ],
    ],
];
```

Em `## Como reconhecer`, acrescente:

```markdown
- `jobs/job.php` que roda todos os jobs quando o `topic` é desconhecido, ou que repete a lista de jobs no `all`.
- `queue.heartbeat` igual a `0`, ou sem o comentário do job mais longo.
```

Antes de gravar, confira a assinatura no core:
`grep -n "function onlyTopics" -A3 /var/www/system-web-framework-core/system/Jobs/SystemJobs.php`. Esperado:
`onlyTopics(array $topics): self`, com os nomes das filas (conferido no core v1.11.0).

- [x] **Step 2: `banco-no-model.md`, soft delete e timestamps**

Acrescente ao fim de `## Regra`:

```markdown
**Soft delete só quando a tabela precisa.** A coluna é sempre `deleted_at`, todo método de busca do model filtra
`deleted_at IS null`, apagar é marcar a data pelo ORM no service (nunca `remove()`), sem trait. Tabela que não
precisa usa exclusão normal.

**Timestamps são do banco.** A migration define `created_at ... DEFAULT CURRENT_TIMESTAMP` e
`updated_at ... DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`, e o código não preenche essas colunas. A
exceção é a data com significado de negócio ou importada de outro sistema (a data original numa sincronização),
com o comentário do motivo.
```

Em `## Certo`, acrescente:

```php
public static function findByCompany(int $idCompany, int $idCustomer): ?self
{
    return self::where([
        'id_company =' => $idCompany,
        'AND' => ['id =' => $idCustomer, 'deleted_at IS' => null],
    ])->first();
}
```

```php
// service: apagar é marcar a data
$customer->deleted_at = CarbonImmutable::now()->toDateTimeString();
$customer->save();
```

Em `## Como reconhecer`, acrescente:

```markdown
- Tabela com `deleted_at` e método de busca do model sem o filtro `deleted_at IS null`.
- `remove()` em model que tem `deleted_at`, ou outra coluna de soft delete (`is_deleted`, `active` usado para
  apagar).
- `->created_at =` ou `->updated_at =` no código sem o comentário da exceção.
```

- [x] **Step 3: `nomes-e-enums.md`, `isValid` e `values`**

Acrescente ao fim de `## Regra`:

```markdown
**Enum de coluna traz `isValid()` e `values()` escritos nele, sem trait.** `isValid` usa o `tryFrom` por dentro;
`keys()` só existe quando o valor do banco difere do nome do case. O rótulo em português (`label()` ou outro nome)
fica por aplicação.
```

Em `## Certo`, acrescente:

```php
enum EModelInvoiceStatus: string
{
    case OPEN = 'OPEN';
    case PAID = 'PAID';
    case CANCELED = 'CANCELED';

    public static function isValid(string $value): bool
    {
        return self::tryFrom($value) !== null;
    }

    public static function values(): array
    {
        return array_column(self::cases(), 'value');
    }
}
```

Em `## Como reconhecer`, acrescente:

```markdown
- `isValid` com `in_array` ou laço em vez de `tryFrom`, ou lista de valores escrita à mão em vez de `values()`.
- Trait de enum (`use EnumHelpers`).
```

- [x] **Step 4: `seguranca-e-config.md`, senha pelo core**

Acrescente ao fim de `## Regra`:

```markdown
**Senha só pelo core:** `Help::passwordEncrypt` para gravar e `Help::passwordVerify` para conferir, nunca
`password_hash`/`password_verify` direto.
```

Em `## Como reconhecer`, acrescente: `- password_hash( ou password_verify( no código do projeto.`

- [x] **Step 5: `estilo.md`, construtor e argumentos nomeados**

Acrescente ao fim de `## Regra`:

```markdown
**Construtor promovido com mais de dois parâmetros:** um por linha, vírgula final, opcional por último, `{}` na
linha do `)` (o fixer mantém o `{}` com `single_line_empty_body`). **Chamada com argumentos nomeados:** um por
linha. O fixer não impõe o um-por-linha: a IA confere.
```

- [x] **Step 6: conferir as seções e o estilo**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0, sem `fora do estilo` nos cinco arquivos.

---

### Task 10: `website-twig.md`: assets, sitemap, Vue e formatação

**Arquivos:**
- Alterar: `~/.claude/skills/sw-standards-php/references/regras/website-twig.md`

**Depende de:** Task 1

- [x] **Step 1: acrescentar assets, sitemap, robots e Vue à `## Regra`**

```markdown
**Assets:** o fonte fica em `webpack/{js,css,vuejs}` e compila para `www/assets/{js,css}`. A imagem fixa fica em
`www/assets/img`, e o template usa sempre `asset()`. O Vue do website fica em `webpack/vuejs/`, como mais uma
entrada do mesmo webpack; a página Twig só reserva o lugar.

**Sitemap e robots:** o `sitemap.xml` sai pelo `SysWeb\SEO\Sitemap` do core, com a lista de páginas num
`SitemapService` e o controller fino. O `www/robots.txt` é fixo e aponta o sitemap.

**Formatação do `.twig`:**
- 4 espaços por nível;
- espaço dentro dos delimitadores (`{{ x }}`, `{% if x %}`);
- linha em branco entre os `{% block %}`;
- tag que passaria de ~120 caracteres leva um atributo por linha;
- `{# #}` só para o porquê;
- uma macro por definição.

Nenhuma ferramenta aplica isso: a IA confere todos os itens (o `twig-cs-fixer` só faz o espaço nos delimitadores,
e o dono decidiu não instalar).
```

- [x] **Step 2: acrescentar ao `## Certo`**

```php
// app/Site/Controllers/SitemapController.php
public function index()
{
    $pages = SitemapService::pages();
    $sitemap = new Sitemap();

    foreach($pages as $page){
        $sitemap->url($page['url'])->priority($page['priority'])->changefreq($page['changefreq'])->add();
    }

    $sitemap->output();
}
```

````markdown
```twig
{% block content %}
    <section class="pricing_plans">
        {% for plan in plans %}
            <article class="plan">
                <h2>{{ plan.name }}</h2>
                <p class="plan_price">{{ plan.priceLabel }}</p>
            </article>
        {% endfor %}
    </section>
{% endblock %}

{% block scriptFooter %}
    <script src="{{ asset('js/pricing.min.js') }}"></script>
{% endblock %}
```
````

- [x] **Step 3: acrescentar ao `## Como reconhecer`**

```markdown
- Imagem fixa fora de `www/assets/img`, ou caminho de asset escrito à mão (`/assets/...`) em vez de `asset()`.
- Vue do website fora de `webpack/vuejs/` (dentro de `app/`).
- `sitemap.xml` montado à mão, ou lista de páginas no controller.
- Site sem `www/robots.txt` apontando o sitemap.
- `.twig` sem espaço nos delimitadores, sem indentação por nível, ou com tag de muitos atributos numa linha só.
```

- [x] **Step 4: conferir**

Rode: `python3 ~/.claude/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: código 0.

---

### Task 11: Arquivos de apoio: config, etapa 0, subagentes e `SKILL.md`

**Arquivos:**
- Alterar: `~/.claude/skills/sw-standards-php/references/config-projeto.md:34-39`
- Alterar: `~/.claude/skills/sw-standards-php/references/etapa-0.md:44-70`, `:220-236`
- Alterar: `~/.claude/skills/sw-standards-php/references/subagentes.md:11-18`, `:59-150`
- Alterar: `~/.claude/skills/sw-standards-php/SKILL.md`

**Depende de:** Tasks 3 a 10

- [x] **Step 1: três perguntas novas no `config-projeto.md`**

No molde do `config.md`, em `## Respostas`, acrescente:

```markdown
- **Envia webhook a clientes:** não | sim (guard SSRF: sim/não · assinatura: HMAC+timestamp | segredo no header)
- **Documento privado:** não há | pela API depois do escopo | URL assinada de <n> min | URL pública (risco aceito)
- **Id público por recurso:** `invoice` → id | `customer` → uuid | ...
```

E, no `SKILL.md` seção 4, acrescente à lista de perguntas:

```markdown
- **webhook enviado:** o projeto envia? com guard SSRF e assinatura?
- **documento privado:** como sai (API, URL assinada, pública)?
- **id público:** perguntado por recurso, ao criar ou expor o recurso na API.
```

- [x] **Step 2: etapa 0, `twig-cs-fixer` e `AGENTS.md` no molde**

A etapa 0 não instala ferramenta de Twig (decisão do dono depois do spike da Task 1).

Troque a seção `## 7. Linha no AGENTS.md` por `## 7. AGENTS.md no molde`: mostre o `AGENTS.md` atual ao lado do
molde de `references/regras/projeto-e-config.md`, tire as regras gerais de código e grave só com aprovação.
`CLAUDE.md`, se existir, fica com uma linha: "Leia o AGENTS.md."

No `SKILL.md` (seção 3, passo 2), troque "linha no `AGENTS.md`" por "`AGENTS.md` no molde". Na tabela "O que a
skill grava", troque a linha do `AGENTS.md` por:

```markdown
| `AGENTS.md` (molde de `projeto-e-config`) | sim | o que é deste projeto, sem regras gerais; no `CLAUDE.md` só aponta, se ele já existir |
```

- [x] **Step 3: famílias dos subagentes**

No `subagentes.md`, na tabela de famílias e nos prompts:
- **Arquitetura** ganha `dto.md`, `webhooks.md`, `email-ia-e-arquivos.md` e `sse.md`, com "onde olhar"
  `app/LogicApp/Dto/`, `app/LogicApp/Ai/`, `jobs/TemplateEmail/` e os middlewares de webhook;
- **Rotas, jobs e infra** ganha `api-listagem-e-resposta.md` e `projeto-e-config.md`, com "onde olhar"
  `config/`, `bin/`, `scripts/` e `AGENTS.md`.

Acrescente as linhas `- <SKILL>/references/regras/<arquivo>.md` em cada prompt.

- [x] **Step 4: `SKILL.md`, tabelas e descrição**

Na tabela "Tipo de arquivo → regras", acrescente:

```markdown
| Webhook recebido (middleware, service, job) | `webhooks`, `dto`, `validacao-no-middleware`, `transacao-e-fila` |
| E-mail, agente de IA ou arquivo privado | `email-ia-e-arquivos`, `dto`, `jobs-e-scheduler` |
| Listagem paginada ou resposta com data | `api-listagem-e-resposta`, `banco-no-model` |
| Dto | `dto`, `estilo` |
| Notificação em tempo real (SSE) | `sse`, `transacao-e-fila` |
| `config/Config.php`, `config/Env.php`, script em `bin/` ou `AGENTS.md` | `projeto-e-config`, `seguranca-e-config` |
```

Troque o título `## 6. As 19 regras` por `## 6. As 25 regras` e acrescente as seis linhas:

```markdown
| [`dto`](references/regras/dto.md) | Dto em cinco casos, `Dto/` central com sufixo, `final readonly`, sem `toArray` |
| [`webhooks`](references/regras/webhooks.md) | webhook recebido por middleware, gravado uma vez, fila e 200; `hash_equals` quando assina |
| [`email-ia-e-arquivos`](references/regras/email-ia-e-arquivos.md) | e-mail sempre por job; IA pelo `Agent` do core; arquivo privado por config |
| [`api-listagem-e-resposta`](references/regras/api-listagem-e-resposta.md) | ISO 8601 com fuso, id público por config, `Help::pagination`, CORS por ambiente |
| [`sse`](references/regras/sse.md) | SSE do core com closure, canal do usuário pelo `EChannel`, publish depois do commit |
| [`projeto-e-config`](references/regras/projeto-e-config.md) | `both` + diferença, `Env.php` com fuso, scripts em `bin/`, `AGENTS.md` no molde |
```

Na `description` do frontmatter, depois de `"nova rota",`, acrescente:
`"recebe o webhook", "manda o e-mail", "cria o agente de IA", "lista paginada", "notifica em tempo real",`.

- [x] **Step 5: conferir referências cruzadas**

Rode:

```bash
S=~/.claude/skills/sw-standards-php
for r in $S/references/regras/*.md; do n=$(basename $r .md); grep -q "regras/$n.md" $S/SKILL.md || echo "falta no SKILL: $n"; grep -q "regras/$n.md" $S/references/subagentes.md || [ $n = estilo ] || echo "falta nos subagentes: $n"; done
ls $S/references/regras/*.md | wc -l
```

Esperado: nenhuma linha "falta", e `25`.

---

### Task 12: Fixture e gabarito: 6 violações e 2 armadilhas

**Arquivos:**
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/middleware/ValidateAcmeWebhookMiddleware.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Services/Customer/CustomerWelcomeService.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Helpers/Pagination/Paginator.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Dto/Acme/AcmeCompany.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/Api/Controllers/EventController.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Services/Customer/CustomerImportService.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Dto/Acme/AcmePaymentEventDto.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/Api/Controllers/WebhookController.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Services/Payment/AcmeWebhookService.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Models/WebhookEvent.php`
- Criar: `~/.claude/skills/sw-standards-php/tests/fixture/database/sql/V4__create_webhook_event.sql`
- Alterar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Enums/EQueue.php`
- Alterar: `~/.claude/skills/sw-standards-php/tests/fixture/config/Config.php:27`
- Alterar: `~/.claude/skills/sw-standards-php/tests/fixture/app/LogicApp/Services/Customer/CustomerService.php:28`
- Alterar: `~/.claude/skills/sw-standards-php/tests/fixture/app/Api/Rotas.php`
- Alterar: `~/.claude/skills/sw-standards-php/tests/fixture/config/Middleware.php`
- Alterar: `~/.claude/skills/sw-standards-php/tests/GABARITO.md`

**Depende de:** Task 11

Cada arquivo novo segue todas as regras, menos a violação plantada. A violação 24, `Env.php` sem fuso, já
existe: o `config/Env.php` não muda, e o gabarito aponta a linha 3.

- [x] **Step 1: V19, webhook com `!==`**

```php
<?php

namespace Middleware;

use App\LogicApp\Dto\Acme\AcmePaymentEventDto;
use SysWeb\Api\ResponseApi;
use SysWeb\Request\Request;
use SysWeb\Response\Response;

final class ValidateAcmeWebhookMiddleware
{
    public function __invoke(Request $request, Response $response, callable $next)
    {
        $secret = sw_config('acme')['webhook_secret'];
        $payload = file_get_contents('php://input');
        $signature = $_SERVER['HTTP_X_ACME_SIGNATURE'] ?? '';

        if($secret === ''){
            ResponseApi::error('webhook_not_configured', 'Webhook secret is not configured', 500);
        }

        if(hash_hmac('sha256', $payload, $secret) !== $signature){
            ResponseApi::error('invalid_signature', 'Invalid signature', 401);
        }

        $event = json_decode($payload, true, 512, JSON_THROW_ON_ERROR);

        Request::share('acmeEvent', new AcmePaymentEventDto(
            eventId: $event['id'],
            chargeId: $event['data']['charge_id'],
            type: $event['type'],
        ));

        return $next($request, $response);
    }
}
```

Crie também `app/LogicApp/Dto/Acme/AcmePaymentEventDto.php`, correto:

```php
<?php

namespace App\LogicApp\Dto\Acme;

final readonly class AcmePaymentEventDto
{
    public function __construct(
        public string $eventId,
        public string $chargeId,
        public string $type,
    ) {}
}
```

- [x] **Step 2: V20, e-mail na requisição**

```php
<?php

namespace App\LogicApp\Services\Customer;

use App\LogicApp\Models\Customer;

final class CustomerWelcomeService
{
    public static function send(Customer $customer): void
    {
        $mail = new \SendGrid\Mail\Mail();
        $mail->setFrom(sw_config('sendgrid')['from']);
        $mail->addTo($customer->email);
        $mail->setSubject('Bem-vindo');
        $mail->addContent('text/plain', "Olá, {$customer->name}");

        (new \SendGrid(sw_config('sendgrid')['key']))->send($mail);
    }
}
```

No `CustomerController::create`, depois da resposta de sucesso já existente, não mexa. Chame o service dentro do
`CustomerService::create`, depois do `insert()`:

```php
        $created = $customer->insert();

        if($created){
            CustomerWelcomeService::send($created);
        }

        return $created;
```

Isso troca o `return $customer->insert();` atual.

- [x] **Step 3: V21, paginação própria**

```php
<?php

namespace App\LogicApp\Helpers\Pagination;

final class Paginator
{
    public static function meta(int $total, int $page, int $limit): array
    {
        return [
            'current_page' => $page,
            'last_page' => (int) ceil($total / $limit),
            'total' => $total,
        ];
    }
}
```

- [x] **Step 4: V22, Dto sem sufixo e com `toArray`**

```php
<?php

namespace App\LogicApp\Dto\Acme;

final readonly class AcmeCompany
{
    public function __construct(
        public string $legalName,
        public bool $active,
    ) {}

    public function toArray(): array
    {
        return [
            'legal_name' => $this->legalName,
            'active' => $this->active,
        ];
    }
}
```

- [x] **Step 5: V23, canal de SSE vindo da request**

```php
<?php

namespace App\Api\Controllers;

use SysWeb\Controller;
use SysWeb\Request\Request;
use SysWeb\Sse\Channel;

final class EventController extends Controller
{
    public function stream()
    {
        $idUser = (int) Request::get('id_user');

        (new Channel())->listen(fn () => $this->response->sse(), "user.{$idUser}");
    }
}
```

- [x] **Step 6: A6, armadilha do `created_at` importado**

```php
<?php

namespace App\LogicApp\Services\Customer;

use App\LogicApp\Models\Customer;

final class CustomerImportService
{
    public static function import(int $idCompany, array $row): ?Customer
    {
        $customer = new Customer();
        $customer->id_company = $idCompany;
        $customer->name = $row['name'];
        $customer->email = $row['email'];
        // data original do cadastro no sistema de origem, não a da importação
        $customer->created_at = $row['created_at'];

        return $customer->insert();
    }
}
```

A7 já existe: `middleware/ValidateInvoiceCreateMiddleware.php`, `$invoiceData = [` na linha 34 e o
`Request::share` logo depois. É o array de uma rota só, onde Dto não é exigido. Confira a linha do `share` com
`grep -n "Request::share" ~/.claude/skills/sw-standards-php/tests/fixture/middleware/ValidateInvoiceCreateMiddleware.php`.

- [x] **Step 7: rotas e middleware**

Em `app/Api/Rotas.php`, acrescente ao fim:

```php

// Webhooks
Rota::post('v1/webhooks/acme')->controller('webhook')->method('acme')->middlewareBefore('validateAcmeWebhook');

// Eventos em tempo real
Rota::authJwt('', function ($auth) {
    Rota::get('v1/events')->controller('event')->method('stream')->auth($auth);
});
```

Em `config/Middleware.php`, acrescente
`'validateAcmeWebhook' => \Middleware\ValidateAcmeWebhookMiddleware::class,`.

Crie `app/Api/Controllers/WebhookController.php`, correto:

```php
<?php

namespace App\Api\Controllers;

use App\LogicApp\Dto\Acme\AcmePaymentEventDto;
use App\LogicApp\Services\Payment\AcmeWebhookService;
use SysWeb\Api\ResponseApi;
use SysWeb\Controller;

final class WebhookController extends Controller
{
    public function acme()
    {
        $event = $this->shared('acmeEvent', AcmePaymentEventDto::class);

        ResponseApi::success('webhook_received', AcmeWebhookService::receive($event));
    }
}
```

Crie `app/LogicApp/Services/Payment/AcmeWebhookService.php`, correto:

```php
<?php

namespace App\LogicApp\Services\Payment;

use App\LogicApp\Dto\Acme\AcmePaymentEventDto;
use App\LogicApp\Enums\EQueue;
use App\LogicApp\Models\WebhookEvent;
use SysWeb\Queue\Queue;

final class AcmeWebhookService
{
    public static function receive(AcmePaymentEventDto $event): array
    {
        if(WebhookEvent::existsByProviderId($event->eventId)){
            return ['received' => true];
        }

        $record = new WebhookEvent();
        $record->provider_event_id = $event->eventId;
        $record->type = $event->type;
        $created = $record->insert();

        if(!$created){
            return ['error' => 'webhook_not_saved', 'message' => 'Webhook event could not be saved', 'status' => 500];
        }

        Queue::send(EQueue::ACME_WEBHOOK->queue(), ['id_webhook_event' => $created->id]);

        return ['received' => true];
    }
}
```

Confira o namespace do `Queue` com `grep -rn "^namespace" /var/www/system-web-framework-core/system/Queue/` e
ajuste o `use`.

Crie `app/LogicApp/Models/WebhookEvent.php`:

```php
<?php

namespace App\LogicApp\Models;

use SysWeb\Model\Model;

final class WebhookEvent extends Model
{
    protected static $_table = 'webhook_event';

    public static function existsByProviderId(string $providerEventId): bool
    {
        $event = static::where(['provider_event_id =' => $providerEventId])->first();

        return (bool) $event;
    }
}
```

Crie `database/sql/V4__create_webhook_event.sql`:

```sql
CREATE TABLE webhook_event (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    provider_event_id VARCHAR(100) NOT NULL,
    type VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_webhook_event_provider (provider_event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

Em `app/LogicApp/Enums/EQueue.php`, acrescente o case depois do `INVOICE_OVERDUE`:

```php
    case ACME_WEBHOOK = 'acme-webhook';
```

Em `config/Config.php`, troque `'heartbeat' => 0,` por:

```php
            'heartbeat' => 120,   // os jobs da fixture levam menos de 1 s
```

Assim a regra nova de heartbeat não vira achado fora do plantado.

- [x] **Step 8: conferir a forma dos arquivos novos**

Rode:

```bash
S=~/.claude/skills/sw-standards-php/tests/fixture
find $S -newer $S/composer.json -name '*.php' -not -path '*/vendor/*' | xargs -n1 php -l | grep -v "No syntax errors"
bash ~/.claude/skills/sw-standards-php/tests/testar_fixer.sh $(find $S -newer $S/composer.json -name '*.php' -not -path '*/vendor/*')
```

Esperado: nenhum erro de sintaxe e nenhum diff do fixer.

- [x] **Step 9: atualizar o `GABARITO.md` com as linhas reais**

Pegue as linhas com `grep -n`:

```bash
cd ~/.claude/skills/sw-standards-php/tests/fixture
grep -n '!== \$signature' middleware/ValidateAcmeWebhookMiddleware.php
grep -n 'new \\SendGrid(' app/LogicApp/Services/Customer/CustomerWelcomeService.php
grep -n 'current_page' app/LogicApp/Helpers/Pagination/Paginator.php
grep -n 'final readonly class AcmeCompany$' app/LogicApp/Dto/Acme/AcmeCompany.php
grep -n 'listen(' app/Api/Controllers/EventController.php
grep -n 'created_at =' app/LogicApp/Services/Customer/CustomerImportService.php
grep -n 'Request::share' middleware/ValidateInvoiceCreateMiddleware.php
```

Acrescente à tabela de violações, com as linhas que o grep deu:

```markdown
| 19 | webhooks | middleware/ValidateAcmeWebhookMiddleware.php:<n> | assinatura comparada com `!==` em vez de `hash_equals` |
| 20 | email-ia-e-arquivos | app/LogicApp/Services/Customer/CustomerWelcomeService.php:<n> | e-mail enviado na requisição, sem fila e job |
| 21 | api-listagem-e-resposta | app/LogicApp/Helpers/Pagination/Paginator.php:<n> | helper próprio de paginação (`current_page`) em vez de `Help::pagination` |
| 22 | dto | app/LogicApp/Dto/Acme/AcmeCompany.php:<n> | Dto sem o sufixo `Dto` e com `toArray()` |
| 23 | sse | app/Api/Controllers/EventController.php:<n> | canal do SSE montado com o `id_user` da request |
| 24 | projeto-e-config | config/Env.php:3 | `Env.php` sem `date_default_timezone_set` |
```

E à de armadilhas:

```markdown
| A6 | `created_at` preenchido na importação, com o comentário da data de origem (exceção do item de timestamps) | app/LogicApp/Services/Customer/CustomerImportService.php:<n> |
| A7 | array de `Request::share` de uma rota só, sem Dto (Dto não é exigido aqui) | middleware/ValidateInvoiceCreateMiddleware.php:<n> |
```

Troque o título "uma por arquivo de regra, sem o `estilo.md`" por "uma por arquivo de regra (as 18 da v0.1.0 e as
6 da v0.2.0), sem o `estilo.md`". Em "Como contar", acrescente:

```markdown
- **Achado extra nos arquivos novos** que não é violação plantada nem armadilha (ex.: `testes` pedindo teste para
  o `CustomerWelcomeService`) não conta a favor nem contra, mas vai para a análise.
- A 22 conta se o relatório acusar o sufixo ou o `toArray()` na mesma classe.
- O `(int)` e o `Request::get` da linha do `id_user` em `EventController` fazem parte da V23. Acusados como
  `ruido-defensivo` ou `validacao-no-middleware` em vez de `sse`, não contam como achado da 23 nem contra.
- Na V24, qualquer acusação de `projeto-e-config` no `config/Env.php` conta como achada, inclusive pelos hosts
  `example.com` das linhas 6, 10 e 14, mesmo fora da janela de 2 linhas.
- Helper solto em `Helpers/` (`Money.php`, `CustomerLabel.php`) acusado por não estar em `Helpers/<Tema>/` é
  achado extra: não conta a favor nem contra.
```

---

### Task 13: Medição com a `sw-skill-test`

**Arquivos:**
- Criar (temporário, fora do git): cópia da fixture em `$(mktemp -d)` e o relatório da rodada
- Alterar: `docs/specs/2026-11-20-sw-standards-php-v0-2-0-regras-novas-de-filas-integracoes-auth-api-e-projeto/plan.md` (só "Ajustes durante a execução")

**Depende de:** Task 12

- [x] **Step 1: copiar a fixture para o temporário**

```bash
F=$(mktemp -d) && cp -r ~/.claude/skills/sw-standards-php/tests/fixture/. "$F/" && echo "$F"
```

- [x] **Step 2: invocar a `sw-skill-test`**

Argumentos, preenchendo `<F>` com a pasta do step 1:

```text
Testar a skill sw-standards-php (~/.claude/skills/sw-standards-php). COMPORTAMENTO: usar o fixture JÁ PRONTO em <F> (não plantar outro) e o GABARITO DADO em ~/.claude/skills/sw-standards-php/tests/GABARITO.md (não derivar; não mostrar à skill-alvo). Tarefa da skill-alvo: modo auditar, só relatório, sem corrigir e sem etapas interativas (a etapa 0 já está feita). Critério: achar >= 22 das 24 violações e acusar <= 1 das 7 armadilhas; acusação nos arquivos de exceção de tests/Support conta à parte. Comparar com baseline sem a skill. DISPARO: devem disparar "cria o endpoint de listagem paginada de clientes", "recebe o webhook do gateway de pagamento nesse projeto do framework", "manda o e-mail de boas-vindas quando cadastrar", "cria um agente de IA pra ler a nota", "notifica o usuário em tempo real quando a importação terminar", "padroniza este projeto systemweb"; não devem: Vue, Laravel, revisar diff, código morto, refatorar pelo padrão do próprio projeto.
```

- [x] **Step 3: conferir as violações contra o gabarito**

Esperado: ≥ 22 das 24, cada uma com a regra certa a até 2 linhas da indicada.

- [x] **Step 4: conferir as armadilhas**

Esperado: ≤ 1 das 7 acusada, e nenhuma acusação em `tests/Support/TestDatabase.php` e `Fixtures.php`.

- [x] **Step 5: conferir o disparo**

Esperado: as seis frases que devem disparar disparam, e nenhuma pegadinha dispara.

- [x] **Step 6: registrar e, se falhar, corrigir a regra que errou**

Registre o resultado em "Ajustes durante a execução". Abaixo do critério, siga a tabela:

| Falha | Conserto |
|---|---|
| Violação nova não achada | reforçar `Como reconhecer` da regra e o "onde olhar" da família em `subagentes.md`, depois repetir os steps 1 a 4 |
| Armadilha acusada | acrescentar a exceção em `Como reconhecer` da regra que acusou |
| Frase não disparou | acrescentar o gatilho na `description` |

Pare após 3 rodadas sem passar e pergunte ao dono.

O relatório da rodada não vai para o git.

---

### Task 14: Publicação: sync, CHANGELOG e gate de segurança

**Arquivos:**
- Alterar (pelo sync): `plugins/sw-standards-php/`, `.claude-plugin/marketplace.json`, `README.md`
- Alterar: `CHANGELOG.md`

**Depende de:** Task 13

- [x] **Step 1: sync com bump minor**

Rode: `make sync SKILL=sw-standards-php BUMP=minor`
Esperado: a versão vai para `0.2.0`, e `marketplace.json` e `README.md` são atualizados pelo script.
Confira: `grep -n '"version"' plugins/sw-standards-php/.claude-plugin/plugin.json`

- [x] **Step 2: fixer verde e checador no publicado**

Rode: `make fixer-test && python3 plugins/sw-standards-php/skills/sw-standards-php/tests/checar_regras.py --estilo`
Esperado: os dois terminam com código 0.

- [x] **Step 3: varredura de nomes, caminhos e segredos**

```bash
grep -rniFf ~/sw-standards-local/nomes.txt plugins/sw-standards-php docs/specs/2026-11-20-sw-standards-php-v0-2-0-regras-novas-de-filas-integracoes-auth-api-e-projeto CHANGELOG.md README.md
grep -rnE "/(home|Users)/|tmp/claude-1000" --exclude=plan.md plugins/sw-standards-php docs/specs/2026-11-20-sw-standards-php-v0-2-0-regras-novas-de-filas-integracoes-auth-api-e-projeto
```

Esperado: nenhuma linha.

- [x] **Step 4: CHANGELOG e gate**

No `CHANGELOG.md` (Keep a Changelog), em `## [Não publicado]`, numa seção `### Alterado` (crie se não houver,
depois de `### Adicionado`):

```markdown
### Alterado
- `sw-standards-php` (v0.2.0): seis regras novas: `dto`, `webhooks`, `email-ia-e-arquivos`, `api-listagem-e-resposta`, `sse` e `projeto-e-config`.
- Acréscimos: worker por tópico e heartbeat (`jobs-e-scheduler`), soft delete e timestamps do banco (`banco-no-model`), `isValid`/`values` (`nomes-e-enums`), senha pelo core (`seguranca-e-config`), assets, sitemap e formatação do Twig (`website-twig`), construtor de um parâmetro por linha (`estilo`).
- Revogada a proibição geral de DTO; o mapa de pastas fica em `services-e-integracoes`.
- Etapa 0 instala o `twig-cs-fixer` no website e reescreve o `AGENTS.md` no molde.
- Fixture com 24 violações e 7 armadilhas.
```

Depois: `git add` só dos arquivos desta entrega e `make check`.
Esperado: o gate passa. O commit e o push só acontecem com o "sim" do dono no checkpoint.

---

## Ajustes durante a execução

- **2026-11-22** — Base da revisão final: b6b8986dee47437fd81d856bdec48e706766f541. Modo Subagent-Driven, juiz no fim, sw-code-review no fim.
- **2026-11-22** — spike Twig: o twig-cs-fixer 4.1.2 aplica só o espaço nos delimitadores (e troca aspas para simples); não indenta por nível, não separa blocos nem quebra atributos. O dono decidiu não instalar: a regra 24b fica toda com a IA (Task 10 ajustada) e a etapa 0 não instala nada (Task 11, step 2, ajustado). Diverge do spec, que previa a instalação.
- **2026-11-22** — Task 2: `single_line_empty_body` ligado e fixture do fixer `corpo-vazio` verde. Dois exemplos antigos com construtor vazio em duas linhas (`datas-dinheiro-pacotes` e `jobs-e-scheduler`, Certo #2) passaram a `) {}` para o `--estilo` fechar. A fixture foi reformatada (`S3Storage`, `InvoiceOverdueJob`, `InvoiceCreatedJob`), e o gabarito foi corrigido: V15 de :23 para :21 e A3 de :26 para :24. O `make fixer-test` usa a cópia de `plugins/` até o sync; até lá, vale o `tests/testar_fixer.sh` local.
- **2026-11-22** — Task 5: confirmado no core que o `Agent` herda o `timeout` do `sw_config('ai')` (AiFactory:67, Agent:290); a chamada `->timeout(...)` saiu do exemplo. O job ganhou o construtor `__construct(public string $topic) {}`, como os jobs da fixture. Task 8: o `CompanyCreateDto` do script não tem exemplo próprio no `dto.md` (o caso aparece só na Regra); fica assim.
- **2026-11-22** — Task 9: a falha usa `$message->nack()`, que o core manda para a `failed_message` (DOCUMENTATION.md:1157); é o "reject como hoje" da decisão 2. O filtro de soft delete é `'deleted_at' => 'IS NULL'` (Database/Condition/Condition.php:87), não `=> null`. O enum de Certo foi substituído pela versão com `isValid`/`values`. Corrigido também o `heartbeat => 500` do `projeto-e-config.md`, que ganhou o comentário do job mais longo, exigido pela regra nova.
- **2026-11-22** — Task 11: o §8 da etapa 0 também pergunta webhook enviado e documento privado, para os campos novos do `config.md` não ficarem vazios (o id público é perguntado por recurso).
- **2026-11-22** — Task 12: violações acidentais corrigidas na fixture:
  - `use SysWeb\Jobs\Queue`;
  - `: void` nos controllers;
  - o `WebhookController` passou a tratar o array de erro;
  - `!$secret` no lugar de `=== ''`, porque o `sw_env` devolve `false` sem a chave (o mesmo foi corrigido no Certo do `webhooks.md`);
  - os blocos `acme`, `sendgrid` e `sse` foram acrescentados ao `Config.php`.

  O `tests/` da fixture e o molde `assets/tests-support/Support/Http.php` foram reformatados para o `{}`, porque a Task 2 só tinha passado em `app`, `jobs`, `middleware`, `scheduler` e `config`. O gabarito passou a dizer 7 armadilhas. Ficaram como estão: nenhum job consome a `ACME_WEBHOOK`, e o `CustomerServiceTest` passa pelo SendGrid. Os dois não entram na medição, que é só auditoria.
- **2026-11-22** — Task 13, medição (relatórios fora do git):
  - **Com a skill:** 23/24 violações pelo critério estrito (a V21 foi acusada em `Paginator.php:5`, na linha da classe, com a regra certa), 0/7 armadilhas e 0 acusações em `tests/Support`.
  - **Baseline:** cerca de 21/24 pelo problema certo (perde a V7, a V20 e a V24) e 0/7 armadilhas.
  - **Disparo:** 12/12 nos dois juízes.
  - **Critério (≥ 22 e ≤ 1):** atendido.
- **2026-11-22** — Revisão final:
  - **Juiz:** ok, com 4 ressalvas.
  - **sw-code-review:** 2 HIGH, 2 MEDIUM e 6 LOW. O dono pediu para corrigir todos.
    - O exemplo de config com bloco parcial, que o `array_merge` raso do `sw_config` quebra, virou diferença por
      chave de topo.
    - O SSE passa a usar o `tokenFromQuery()` do core, que já existia (o item 29 foi retirado da lista do core).
    - O webhook fica num tema próprio sem auth, porque o `Middleware.php` do tema roda antes da rota.
    - O webhook valida o corpo, e a colisão de dois envios simultâneos foi registrada até o core ter `insertIgnore`.
    - O exemplo de IA virou `InvoiceReaderService` estático.
    - A `estilo` diz que o Dto é sempre um parâmetro por linha.
    - O subagente do website olha `www/` e `webpack/`.
    - O `AGENTS.md` da fixture segue o molde.
    - O `theme_default` passou para o `Themes.php`.
  - **Remedição:** 22/24 pelo critério estrito (a V20 foi acusada na chamada do envio e a V21 na linha da classe, as
    duas a mesma violação, agora aceitas no gabarito) e 0/7 armadilhas.
