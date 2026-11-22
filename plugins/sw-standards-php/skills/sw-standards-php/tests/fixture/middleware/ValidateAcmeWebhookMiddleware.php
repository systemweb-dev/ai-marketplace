<?php

namespace Middleware;

use App\LogicApp\Dto\Acme\AcmePaymentEventDto;
use SysWeb\Api\ResponseApi;
use SysWeb\Request\Request;
use SysWeb\Response\Response;
use SysWeb\Validator\Validator;

final class ValidateAcmeWebhookMiddleware
{
    public function __invoke(Request $request, Response $response, callable $next)
    {
        $secret = sw_config('acme')['webhook_secret'];
        $payload = file_get_contents('php://input');
        $signature = $_SERVER['HTTP_X_ACME_SIGNATURE'] ?? '';

        if(!$secret){
            ResponseApi::error('webhook_not_configured', 'Webhook secret is not configured', 500);
        }

        if(hash_hmac('sha256', $payload, $secret) !== $signature){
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
}
