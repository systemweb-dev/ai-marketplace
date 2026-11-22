# SSE

## Regra
Para o servidor avisar o navegador que algo terminou ou mudou, use o SSE do core (`SysWeb\Sse`, desde a 1.11.0):
1. `Channel::listen` recebe o closure `fn () => $this->response->sse()`, nunca o stream já aberto.
2. O canal sai do usuário autenticado, pelo enum do projeto `EChannel` (`EChannel::USER->name($idUser)`), nunca da
   request.
3. `publish` só depois do commit, com frase genérica, sem `getMessage()`.
4. `max_seconds` e `heartbeat` ficam no bloco `sse` do config.

O `EventSource` não manda header. Em API JWT, a rota fica no bloco `Rota::authJwt` com `tokenFromQuery()` e o
front passa o token na query (`?token=`); o JWT do core não lê cookie. Em `Rota::authSession`, o cookie vai
sozinho e o front usa `withCredentials`.

## Por quê
Com o closure, o Redis conecta antes dos headers: fora do ar, a resposta é 500 e o navegador para de reconectar.
Com o stream aberto, o erro sai dentro de um 200 e ele reconecta sem fim. Canal vindo da request deixa um usuário
escutar as notificações de outro. Publicar antes do commit mostra na tela algo que pode ser desfeito.

## Certo
```php
// app/Api/Rotas.php
Rota::authJwt('', function ($auth) {
    Rota::get('v1/events')->controller('event')->method('stream')->auth($auth)->tokenFromQuery();
});
```

```js
// front, API JWT (em authSession: new EventSource('/api/v1/events', { withCredentials: true }))
const events = new EventSource(`/api/v1/events?token=${accessToken}`);
```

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
    $user = $this->shared('user', User::class);

    (new Channel())->listen(fn () => $this->response->sse(), EChannel::USER->name($user->id));
}
```

O nome `user` vem do middleware de auth do projeto, que compartilha o usuário autenticado; use o nome que ele usa.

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
- Rota de SSE dentro de `Rota::authJwt` sem `tokenFromQuery()`.
- `listen(` com uma variável de stream já aberta em vez do closure.
- Nome de canal montado com `Request::get`, `Request::post` ou parâmetro de rota.
- Nome de canal escrito à mão (`"user.{$id}"`) em vez do `EChannel`.
- `->publish(` entre `DB::startTransaction()` e `DB::commit()`, ou com `getMessage()` nos dados.
- `max_seconds`/`heartbeat` fixos no código.
- Stream de eventos próprio (`header('Content-Type: text/event-stream')`) em vez do core.

## Como corrigir
1. Troque o stream aberto pelo closure `fn () => $this->response->sse()`.
2. Crie o `EChannel` e monte o canal com o id do usuário que o middleware de auth do projeto compartilha.
3. Em API JWT, marque a rota com `tokenFromQuery()` e passe o token na query do `EventSource`.
4. Mova o `publish` para depois do `DB::commit()` e troque a mensagem da exceção por uma frase genérica.
5. Ponha `max_seconds` e `heartbeat` no bloco `sse` do config.
6. Apague o stream próprio e use o core.
