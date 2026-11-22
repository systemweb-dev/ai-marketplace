<?php

use SysWeb\Jobs\ESystemJobs;

return [
    'both' => [
        'jwtSerialKey' => sw_env('JWT_SERIAL_KEY'),
        'aws' => [
            'region' => sw_env('AWS_REGION'),
            'bucket' => sw_env('AWS_BUCKET'),
            'key' => sw_env('AWS_ACCESS_KEY_ID'),
            'secret' => sw_env('AWS_SECRET_ACCESS_KEY'),
        ],
        'billing' => [
            'plans' => [
                ['name' => 'Basic', 'amount_in_cents' => 4900, 'yearly' => false],
                ['name' => 'Pro', 'amount_in_cents' => 9900, 'yearly' => false],
                ['name' => 'Pro anual', 'amount_in_cents' => 99000, 'yearly' => true],
            ],
        ],
        'queue' => [
            'driver' => ESystemJobs::RABBITMQ->value,
            'host' => sw_env('RABBITMQ_HOST'),
            'port' => sw_env('RABBITMQ_PORT'),
            'user' => sw_env('RABBITMQ_USER'),
            'password' => sw_env('RABBITMQ_PASSWORD'),
            'heartbeat' => 120,   // os jobs da fixture levam menos de 1 s
        ],
        'cache' => [
            'driver' => 'redis',
            'host' => sw_env('REDIS_HOST'),
            'port' => sw_env('REDIS_PORT'),
            'password' => sw_env('REDIS_PASSWORD'),
        ],
        'logger' => [
            'discord' => [
                'webhook' => sw_env('DISCORD_LOG_WEBHOOK_URL'),
            ],
        ],
        'acme' => [
            'webhook_secret' => sw_env('ACME_WEBHOOK_SECRET'),
        ],
        'sendgrid' => [
            'key' => sw_env('SENDGRID_API_KEY'),
            'from' => sw_env('SENDGRID_FROM'),
        ],
        'sse' => [
            'max_seconds' => 60,
            'heartbeat' => 15,
        ],
    ],
    'prod' => [],
    'test' => [],
    'dev' => [],
];
