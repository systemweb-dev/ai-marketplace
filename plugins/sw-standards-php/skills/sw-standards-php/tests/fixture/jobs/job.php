<?php

use App\LogicApp\Enums\EQueue;
use Jobs\InvoiceCreatedJob;
use Jobs\InvoiceOverdueJob;
use SysWeb\Jobs;

include_once __DIR__ . '/../vendor/autoload.php';

$jobs = Jobs::create();
$jobs->registerJobs([
    new InvoiceCreatedJob(EQueue::INVOICE_CREATED->queue()),
    new InvoiceOverdueJob(EQueue::INVOICE_OVERDUE->queue()),
]);
$jobs->listen();
