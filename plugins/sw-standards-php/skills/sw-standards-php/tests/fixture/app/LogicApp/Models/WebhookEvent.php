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
