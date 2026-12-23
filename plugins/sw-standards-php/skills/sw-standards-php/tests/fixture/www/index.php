<?php

use SysWeb\System;

include_once __DIR__ . '/../vendor/autoload.php';

require __DIR__ . '/../config/ExceptionHandler.php';

$start = new System();
$start->start();
