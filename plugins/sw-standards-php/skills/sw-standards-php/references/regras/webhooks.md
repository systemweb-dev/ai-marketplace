# Webhooks

## Regra
**Recebido:** a rota POST do webhook tem um `Validate<Fornecedor>WebhookMiddleware`. Ele valida o corpo, traduz o
evento num Dto (`Dto/<Fornecedor>/<Fornecedor><Evento>EventDto`) e o repassa por `Request::share`. O service grava
o evento cru uma vez só (o `insert()` devolve uma instância nova, ou `null`: use o retorno), com o id do fornecedor numa coluna `UNIQUE`, publica na fila depois do commit e responde
200 na hora. Evento repetido também responde 200. O processamento fica no job.

A rota do webhook fica **fora do middleware de auth do tema**: o `app/<Tema>/Middleware.php` roda antes dos
middlewares da rota (`TraitMiddleware::loadMiddlewareRegistry`, chamado pelo `System::_bootRoute`), e o core não
tem isenção por rota. Se o tema da rota exige auth, o fornecedor recebe 401 antes da assinatura ser conferida. O
webhook vai para um tema próprio, `app/Webhook/` (`Rotas.php`, `Middleware.php` sem auth e `Controllers/`),
registrado em `config/Themes.php`. A assinatura não é obrigatória:
entra quando o fornecedor oferece ou o caso pede, e então é comparada com `hash_equals`. O middleware recusa se o
segredo estiver vazio.

**Enviado:** depende da aplicação, e a resposta fica no `docs/sw-standards/config.md`. Quando o projeto envia, a
skill sugere (sem obrigar) o guard contra SSRF e a assinatura HMAC com timestamp no lugar do segredo em claro. O
guard é https, IP público fixado no `CURLOPT_RESOLVE`, sem redirect e com timeout, no cadastro e no envio.

## Por quê
O fornecedor reenvia quando demora: responder rápido e gravar uma vez evita processar em dobro. O `!==` deixa
medir pelo tempo de resposta quantos caracteres batem, e o segredo vazio faz qualquer assinatura vazia passar. O
Dto isola o formato do fornecedor num lugar só. No tema com auth, o fornecedor não tem o token e todo evento
volta 401.

## Certo
```php
// config/Themes.php
return [
    'theme_default' => 'Site',
    'themes' => [
        'api' => 'Api',
        'webhooks' => 'Webhook',   // tema sem auth: /webhooks/v1/acme
    ],
];
```

```php
// app/Webhook/Rotas.php (o app/Webhook/Middleware.php não registra auth)
Rota::post('v1/acme')->controller('webhook')->method('acme')->middlewareBefore('validateAcmeWebhook');
```

```php
// middleware/ValidateAcmeWebhookMiddleware.php
public function __invoke(Request $request, Response $response, callable $next)
{
    $secret = sw_config('acme')['webhook_secret'];
    $payload = file_get_contents('php://input');
    $signature = $_SERVER['HTTP_X_ACME_SIGNATURE'] ?? '';

    if(!$secret){
        ResponseApi::error('webhook_not_configured', 'Webhook secret is not configured', 500);
    }

    if(!hash_equals(hash_hmac('sha256', $payload, $secret), $signature)){
        ResponseApi::error('invalid_signature', 'Invalid signature', 401);
    }

    $event = json_decode($payload, true, 512, JSON_THROW_ON_ERROR);

    // o Validator só compara chave de topo: data.charge_id é conferido à parte
    if(!Validator::check($event, ['id' => 'require', 'type' => 'require', 'data' => 'require'])){
        ResponseApi::error('invalid_payload', Validator::error()->msg, 422);
    }

    if(!isset($event['data']['charge_id'])){
        ResponseApi::error('invalid_payload', 'Field data.charge_id is required', 422);
    }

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
- Rota de webhook dentro de um tema cujo `Middleware.php` exige auth.
- Middleware de webhook que monta o Dto sem validar o corpo (`$event['data']['charge_id']` sem conferir).
- Webhook processado na requisição (escrita de negócio ou chamada externa antes de responder), sem gravar o evento
  e publicar na fila.
- Tabela de evento sem `UNIQUE` no id do fornecedor.
- Service que navega no JSON cru do webhook em vez de receber o Dto.
- Projeto que envia webhook, segundo o `config.md`, sem guard SSRF: apontar como sugestão, não como violação.

## Como corrigir
1. Tire a rota do tema com auth: crie `app/Webhook/` com `Rotas.php`, `Middleware.php` sem auth e
   `Controllers/WebhookController.php`, registre `'webhooks' => 'Webhook'` em `config/Themes.php` e avise o
   fornecedor da URL nova.
2. Crie o `Validate<Fornecedor>WebhookMiddleware`, valide o corpo com `Validator::check` (chaves de topo) e
   `isset` nas aninhadas, com 422 no erro, e registre-o na rota.
3. Troque a comparação por `hash_equals(<esperado>, <recebido>)` e recuse o segredo vazio antes.
4. Crie o Dto do evento (regra `dto`) e repasse-o por `Request::share`.
5. No service, grave o evento cru com o id do fornecedor (`UNIQUE` na migration), publique só o id na fila depois
   da gravação e devolva `['received' => true]`.
6. Leve o processamento para o job (regra `jobs-e-scheduler`).

## Enquanto o core não corrigir
Vale para o core até a 1.11.0, inclusive; confira o CHANGELOG do core instalado.

- **Sem `insertIgnore`, dois envios simultâneos do mesmo evento podem esbarrar na `UNIQUE`.** Os dois passam pelo
  `existsByProviderId`, o segundo `insert()` falha na chave e o fornecedor recebe 500 (e reenvia). O evento não é
  gravado em dobro, que é o que importa. O `insertIgnore` está pedido ao core; quando chegar, o service troca o
  `insert()` por ele e trata o `null` como evento repetido (200).
