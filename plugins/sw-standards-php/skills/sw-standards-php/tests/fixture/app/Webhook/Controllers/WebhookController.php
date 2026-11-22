<?php

namespace App\Webhook\Controllers;

use App\LogicApp\Dto\Acme\AcmePaymentEventDto;
use App\LogicApp\Services\Payment\AcmeWebhookService;
use SysWeb\Api\ResponseApi;
use SysWeb\Controller;

final class WebhookController extends Controller
{
    public function acme(): void
    {
        $event = $this->shared('acmeEvent', AcmePaymentEventDto::class);

        $received = AcmeWebhookService::receive($event);

        if(is_array($received) && isset($received['error'])){
            ResponseApi::error($received['error'], $received['message'], $received['status']);
        }

        ResponseApi::success('webhook_received', $received);
    }
}
