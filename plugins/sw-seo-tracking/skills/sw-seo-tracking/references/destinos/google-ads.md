# Google Ads (conversão)

**No código:** usa a mesma biblioteca do Google Analytics (`gtag.js`). Carregamento: uma linha
`gtag('config', 'AW-<id>')`; em site que já carrega o `gtag.js`, é só acrescentar essa linha, sem segundo `<script>`
(<https://support.google.com/google-ads/answer/7548399>). O id `AW-...` é público. A linha só funciona depois da
definição `function gtag(){dataLayer.push(arguments);}`: página que tem o `<script src>` e não tem a definição
precisa do bloco de baixo, sem repetir o `<script src>`.

Site sem `gtag.js`:

    <script async src="https://www.googletagmanager.com/gtag/js?id=AW-123456789"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'AW-123456789');
    </script>

## Conversão

    gtag('event', 'conversion', { send_to: 'AW-123456789/AbC-D_efG', value: 99.9, currency: 'BRL' });

O rótulo depois da barra vem do painel, na criação de cada conversão; a skill nunca inventa. No catálogo, o valor de
`google_ads` é o `send_to` inteiro. `value` e `currency` só vão quando o evento os tem. Evento sem conversão criada
no painel não vai para o Google Ads. A conta do `send_to` tem de ser a mesma que a página carrega; a conferência
acusa quando não é.

## O que a skill não faz

Criar a conversão no painel; importar eventos do GA4 como conversão (é configuração do painel).

Conferido em 2026-12-26.
