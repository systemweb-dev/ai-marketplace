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
