<?php

use Tests\Support\Boot;
use Tests\TestCase;

Boot::start();

pest()->extend(TestCase::class)->in('Unit', 'Integration', 'Http');

uses()->beforeEach(fn () => Boot::reset())->in('Integration', 'Http');
