<?php

namespace Tests\Support\Fake;

use App\LogicApp\Integrations\Aws\IAwsStorage;

final class FakeAwsStorage implements IAwsStorage
{
    public array $files = [];

    public function put(string $key, string $contents): string
    {
        $this->files[$key] = $contents;

        return $key;
    }
}
