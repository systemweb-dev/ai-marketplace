<?php

namespace App\LogicApp\Services\Knowledge;

use App\LogicApp\Enums\EQueue;
use App\LogicApp\Models\Knowledge;
use GuzzleHttp\Client;
use RuntimeException;
use Throwable;

final class KnowledgeSummaryService
{
    public static function summarize(Knowledge $knowledge): array
    {
        try{
            $summary = (new WebKnowledgeSummaryHelper())->run($knowledge);
            $queue = EQueue::KNOWLEDGE_SUMMARY->queue();
        }catch(Throwable $exception){
            throw new RuntimeException($exception->getMessage());
        }

        return [$summary, $queue, new Client(), new \Predis\Client()];
    }
}
