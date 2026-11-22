<?php

namespace App\LogicApp\Services\Payment;

use App\LogicApp\Dto\Acme\AcmePaymentEventDto;
use App\LogicApp\Enums\EQueue;
use App\LogicApp\Models\WebhookEvent;
use SysWeb\Jobs\Queue;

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
