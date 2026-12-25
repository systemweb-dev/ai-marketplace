# Meta Pixel

**No código:** `connect.facebook.net/.../fbevents.js` e `fbq('init', '<id do pixel>')` no carregamento;
`fbq('track', '<evento padrão>', { ... })` ou `fbq('trackCustom', '<evento próprio>', { ... })` no envio. O id do
pixel é público.

## Eventos padrão

São 17, enviados com `track` (<https://developers.facebook.com/docs/meta-pixel/reference>): `AddPaymentInfo`,
`AddToCart`, `AddToWishlist`, `CompleteRegistration`, `Contact`, `CustomizeProduct`, `Donate`, `FindLocation`,
`InitiateCheckout`, `Lead`, `Purchase`, `Schedule`, `Search`, `StartTrial`, `SubmitApplication`, `Subscribe`,
`ViewContent`. Qualquer outro nome vai com `trackCustom` e vira evento personalizado.

`PageView` é enviado junto do carregamento; não entra no catálogo.

## Tradução a partir do nome da casa

Os nove pares abaixo são os que a própria Meta publica na tabela de equivalência com os eventos do Google
(<https://developers.facebook.com/docs/marketing-api/conversions-api/guides/gtm-server-side>).

| No código | Na Meta |
|---|---|
| `purchase` | `Purchase` |
| `sign_up` | `CompleteRegistration` |
| `generate_lead` | `Lead` |
| `begin_checkout` | `InitiateCheckout` |
| `add_to_cart` | `AddToCart` |
| `add_payment_info` | `AddPaymentInfo` |
| `add_to_wishlist` | `AddToWishlist` |
| `search` | `Search` |
| `view_item` | `ViewContent` |

Evento próprio que corresponde a um padrão da Meta sem par no Google usa o padrão dela: `trial_started` →
`StartTrial`, `subscription_started` → `Subscribe`, `contact_requested` → `Contact`. O resto vai com o próprio nome.

A mesma tabela, para o script, está em [`oficiais.json`](oficiais.json), chaves `meta` e `ga4_to_meta`.

Conferido em 2026-12-25.
