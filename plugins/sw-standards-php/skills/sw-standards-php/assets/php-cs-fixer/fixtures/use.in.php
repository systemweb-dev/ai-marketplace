<?php

namespace App\LogicApp\Services\Knowledge;

use App\LogicApp\Models\Knowledge;

final class KnowledgeSummaryService
{
    public static function summarize(Knowledge $knowledge): array
    {
        try{
            $summary = (new \App\LogicApp\Services\Knowledge\WebKnowledgeSummaryHelper())->run($knowledge);
            $queue = \App\LogicApp\Enums\EQueue::KNOWLEDGE_SUMMARY->queue();
        }catch(\Throwable $exception){
            throw new \RuntimeException($exception->getMessage());
        }

        return [$summary, $queue, new \GuzzleHttp\Client(), new \Predis\Client()];
    }
}
