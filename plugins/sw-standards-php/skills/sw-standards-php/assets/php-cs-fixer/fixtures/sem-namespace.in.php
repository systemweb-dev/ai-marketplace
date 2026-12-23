<?php

$jobs = \SysWeb\Jobs::create();
$jobs->add(
    new \Jobs\InvoiceCreatedJob(\App\LogicApp\Enums\EQueue::INVOICE_CREATED->queue()),
);

return [
    'authCompany' => \Middleware\AuthCompanyMiddleware::class,
];
