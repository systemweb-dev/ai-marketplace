<?php

use Scheduler\InvoiceOverdueScheduler;
use SysWeb\Scheduler\Scheduler;

include_once __DIR__ . '/../vendor/autoload.php';

$scheduler = new Scheduler();
$scheduler->task(InvoiceOverdueScheduler::class)->hours(6)->minutes(0)->log();
$scheduler->run();
