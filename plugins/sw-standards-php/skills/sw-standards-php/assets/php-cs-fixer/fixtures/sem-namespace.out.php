<?php

use App\LogicApp\Enums\EQueue;
use Jobs\InvoiceCreatedJob;
use Middleware\AuthCompanyMiddleware;
use SysWeb\Jobs;

$jobs = Jobs::create();
$jobs->add(
    new InvoiceCreatedJob(EQueue::INVOICE_CREATED->queue()),
);

return [
    'authCompany' => AuthCompanyMiddleware::class,
];
