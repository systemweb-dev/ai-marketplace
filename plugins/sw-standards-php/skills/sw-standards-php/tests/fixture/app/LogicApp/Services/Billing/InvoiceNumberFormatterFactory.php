<?php

namespace App\LogicApp\Services\Billing;

final class InvoiceNumberFormatterFactory
{
    public static function make(): InvoiceNumberFormatter
    {
        return new InvoiceNumberFormatter();
    }
}
