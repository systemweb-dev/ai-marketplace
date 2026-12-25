# Google Analytics 4

**No código:** `googletagmanager.com/gtag/js?id=G-XXXXXXX` no carregamento e `gtag('event', '<nome>', { ... })` no
envio. O identificador `G-...` é público.

## Regras do nome

- Começa por letra; só letras, números e `_`; diferencia maiúscula de minúscula
  (<https://support.google.com/analytics/answer/13316687>).
- Até 40 caracteres; acima disso o evento não é processado
  (<https://support.google.com/analytics/answer/9267744>).
- Prefixos reservados: `firebase_`, `ga_`, `google_`, `gtag.`.
- Renomear pelo painel só vale dali para frente; o histórico fica com o nome antigo, e o evento principal
  (conversão) perde a marca (<https://support.google.com/analytics/answer/10085872>).

## Eventos recomendados

A lista usada pelo script está em [`oficiais.json`](oficiais.json), chave `ga4`. Fonte:
<https://developers.google.com/analytics/devguides/collection/ga4/reference/recommended-events>.

Os mais comuns: `login`, `sign_up`, `generate_lead`, `search`, `share`, `select_content`, `view_item`,
`view_item_list`, `add_to_cart`, `begin_checkout`, `add_payment_info`, `purchase`, `refund`.

`page_view` é enviado sozinho no carregamento; não entra no catálogo.

Conferido em 2026-12-25.
