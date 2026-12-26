# LinkedIn Insight Tag

**No código:** o trecho de carregamento é gerado no Campaign Manager e deve ficar antes do fim do `<body>`
(<https://www.linkedin.com/help/lms/answer/a418880>). A skill não escreve esse trecho: o dono cola o do painel. O id
de parceiro é público. No trecho ele aparece como `_linkedin_partner_id = "<id>"`; a página de solução de problemas do
LinkedIn cita também `_linkedin_data_partner_id` (<https://www.linkedin.com/help/lms/answer/a425696>), e a skill aceita
as duas grafias.

## Conversão

O LinkedIn não usa nome de evento. Cada conversão é criada no Campaign Manager, que gera o código dela
(<https://www.linkedin.com/help/lms/answer/a425606>). No catálogo, o valor de `linkedin` é o **número** da conversão,
e o ponto único envia só esse número:

    window.lintrk('track', { conversion_id: 7654321 });

Parâmetro do evento não é enviado; o valor da conversão é definido no painel. Evento sem conversão criada no painel
não vai para o LinkedIn.

O formato da chamada acima não aparece em página pública do LinkedIn: confira sempre com o código que o painel gerou
(`conferir_trecho.py linkedin_conversao`). Formato diferente: pare e mostre os dois lados ao dono.

## Dado pessoal

A skill não liga o envio de e-mail do visitante (`lintrk("setUserData", ...)`,
<https://www.linkedin.com/help/lms/answer/a6246095>) e a conferência acusa a chamada como `dado_pessoal`. O LinkedIn pede que a marca não seja
instalada em página com dado sensível.

Conferido em 2026-12-26.
