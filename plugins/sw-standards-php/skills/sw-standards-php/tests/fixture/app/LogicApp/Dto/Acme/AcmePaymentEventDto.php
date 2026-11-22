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
