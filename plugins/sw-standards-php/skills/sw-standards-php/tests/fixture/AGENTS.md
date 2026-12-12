# AGENTS.md — Billing

Este projeto segue a sw-standards-php. Antes de escrever ou alterar PHP, carregue a skill.

## O que é
API de cobrança (tema `Api`), site público (tema `Site`, Twig) e recebimento de webhook da Acme (tema `Webhook`,
sem auth), no system-web-framework-core. Multiempresa por `id_company`.

## Leia nesta ordem
1. Este arquivo.
2. `docs/sw-standards/config.md` — as escolhas deste projeto.
3. `app/Api/Rotas.php`, `app/Site/Rotas.php` e `app/Webhook/Rotas.php` — o mapa das rotas.

## Comandos
- Subir: `php -S localhost:8000 -t www`
- Testes: `vendor/bin/pest`
- Formatar: peça à skill `sw-standards-php` (o projeto não guarda o formatador)

## Armadilhas deste projeto
- O `app/Api/Middleware.php` exige a empresa logada em toda rota do tema: rota chamada por fornecedor vai para o
  tema `Webhook`, nunca para o `Api`.
- Os testes usam o banco de `MARIADB_DBNAME_TEST`, nunca o de desenvolvimento.

## Dívida aberta
- Ver `docs/sw-standards/andamento.md`.

## O que NÃO fazer sem pedir
- Rodar migration em produção.
- Trocar a URL do webhook (`/webhooks/v1/acme`): a Acme precisa ser avisada antes.
