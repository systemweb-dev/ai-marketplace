<?php

namespace App\LogicApp\Helpers\Pagination;

final class Paginator
{
    public static function meta(int $total, int $page, int $limit): array
    {
        return [
            'current_page' => $page,
            'last_page' => (int) ceil($total / $limit),
            'total' => $total,
        ];
    }
}
