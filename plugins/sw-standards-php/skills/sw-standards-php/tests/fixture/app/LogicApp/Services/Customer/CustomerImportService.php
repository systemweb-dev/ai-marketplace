<?php

namespace App\LogicApp\Services\Customer;

use App\LogicApp\Models\Customer;

final class CustomerImportService
{
    public static function import(int $idCompany, array $row): ?Customer
    {
        $customer = new Customer();
        $customer->id_company = $idCompany;
        $customer->name = $row['name'];
        $customer->email = $row['email'];
        // data original do cadastro no sistema de origem, não a da importação
        $customer->created_at = $row['created_at'];

        return $customer->insert();
    }
}
