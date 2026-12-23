<?php

use Middleware\AuthCompanyMiddleware;
use Middleware\InvoiceExistsMiddleware;
use Middleware\ValidateAcmeWebhookMiddleware;
use Middleware\ValidateCustomerCreateMiddleware;
use Middleware\ValidateInvoiceCancelMiddleware;
use Middleware\ValidateInvoiceCreateMiddleware;

return [
    'authCompany' => AuthCompanyMiddleware::class,
    'invoiceExists' => InvoiceExistsMiddleware::class,
    'validateInvoiceCreate' => ValidateInvoiceCreateMiddleware::class,
    'validateInvoiceCancel' => ValidateInvoiceCancelMiddleware::class,
    'validateCustomerCreate' => ValidateCustomerCreateMiddleware::class,
    'validateAcmeWebhook' => ValidateAcmeWebhookMiddleware::class,
];
