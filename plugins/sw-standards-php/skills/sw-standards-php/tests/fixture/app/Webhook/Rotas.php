<?php

// Webhooks: tema sem auth, o fornecedor não tem token; a assinatura é conferida no middleware da rota
Rota::post('v1/acme')->controller('webhook')->method('acme')->middlewareBefore('validateAcmeWebhook');
