<?php

final readonly class AcmeCompanyDto
{
    public function __construct(
        public string $legalName,
        public ?string $email = null,
    ) {
    }
}
