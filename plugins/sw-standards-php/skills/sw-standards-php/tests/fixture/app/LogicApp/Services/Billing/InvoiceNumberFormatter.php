<?php

namespace App\LogicApp\Services\Billing;

final class InvoiceNumberFormatter
{
    public function format(int $idInvoice): string
    {
        return 'NF-' . str_pad((string) $idInvoice, 8, '0', STR_PAD_LEFT);
    }
}
