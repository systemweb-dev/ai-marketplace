<?php

namespace App\LogicApp\Integrations\Aws;

interface IAwsStorage
{
    public function put(string $key, string $contents): string;
}
