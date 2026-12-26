# TikTok Pixel

**No código:** o trecho de carregamento é gerado no painel (Gerenciador de Eventos) e traz `ttq.load('<id do pixel>')`
e `ttq.page()`; o envio é `ttq.track('<evento>', { ... })`. O id do pixel é público. A skill não escreve o trecho de
carregamento: o dono cola o do painel. Nenhuma página pública legível do TikTok mostra essas chamadas (lido em
2026-12-26): o formato é conferido no trecho colado (`conferir_trecho.py tiktok`).

## Eventos padrão

São 18 (<https://ads.tiktok.com/help/article/standard-events-parameters>): `AddPaymentInfo`, `AddToCart`,
`AddToWishlist`, `ApplicationApproval`, `CompleteRegistration`, `Contact`, `CustomizeProduct`, `Download`,
`FindLocation`, `InitiateCheckout`, `Purchase`, `Schedule`, `Search`, `StartTrial`, `SubmitApplication`, `SubmitForm`,
`Subscribe`, `ViewContent`. `PageView` sai junto do carregamento; não entra no catálogo.

## Evento próprio

Aceito, mas não serve para otimizar campanha (<https://ads.tiktok.com/help/article/custom-events>). Até 50
caracteres; letras, números, `_` e `-`; começa por letra; diferente de um evento padrão. Nome reservado é convertido
sozinho num padrão (`CompletePayment` vira `Purchase`) e não deve ser usado
(<https://ads.tiktok.com/help/article/reserved-events>); a lista está em [`oficiais.json`](oficiais.json), chave
`tiktok_reserved`.

Por isso o padrão é **não enviar** evento sem nome oficial: mostre a lista e só inclua os que o dono marcar.

## Tradução a partir do nome da casa

O TikTok não publica tabela de equivalência com os nomes do Google. Os pares abaixo são regra da casa: o evento
padrão do TikTok com o mesmo nome que a Meta publica para o evento do Google.

| No código | No TikTok |
|---|---|
| `purchase` | `Purchase` |
| `sign_up` | `CompleteRegistration` |
| `begin_checkout` | `InitiateCheckout` |
| `add_to_cart` | `AddToCart` |
| `add_payment_info` | `AddPaymentInfo` |
| `add_to_wishlist` | `AddToWishlist` |
| `search` | `Search` |
| `view_item` | `ViewContent` |

`generate_lead` não tem par certo (`SubmitForm` ou `Contact`): pergunte.

## Dado pessoal

O TikTok pede para não enviar dado sensível nos eventos. A skill não liga o envio de e-mail ou telefone do visitante
(`ttq.identify`) e a conferência acusa a chamada como `dado_pessoal`.

Conferido em 2026-12-26.
