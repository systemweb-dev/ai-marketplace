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
