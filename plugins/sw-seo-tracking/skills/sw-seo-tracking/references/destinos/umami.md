# Umami

**No código:** uma tag `<script>` com `data-website-id="<uuid>"` no carregamento; `umami.track('<nome>', { ... })`
ou o atributo `data-umami-event="<nome>"` no envio. O id do site é público.

## Regras do nome

- Até 50 caracteres (<https://docs.umami.is/docs/track-events>).
- Não há lista de nomes oficiais: o Umami recebe o nome do catálogo, igual ao do GA4.
- Evento escrito no atributo `data-umami-event` vai só para o Umami, sem passar pela fachada. Mantenha o atributo
  com o nome do catálogo (a conferência aceita) e diga isso ao usuário; se o evento também interessa aos outros
  destinos, troque pelo envio no código.

Conferido em 2026-12-25.
