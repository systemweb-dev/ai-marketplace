// Ponto único de envio de eventos. O nome vem do catálogo (tracking/events.json), que diz como
// cada evento se chama em cada destino. Nenhum outro arquivo chama gtag, fbq, umami, ttq ou lintrk.

const META_STANDARD = [
    'AddPaymentInfo', 'AddToCart', 'AddToWishlist', 'CompleteRegistration', 'Contact', 'CustomizeProduct',
    'Donate', 'FindLocation', 'InitiateCheckout', 'Lead', 'Purchase', 'Schedule', 'Search', 'StartTrial',
    'SubmitApplication', 'Subscribe', 'ViewContent',
];

// o Google Ads só recebe o rótulo da conversão e, quando o evento tem, valor e moeda
function adsConversion(label, { value, currency }) {
    const conversion = { send_to: label };

    if (value !== undefined) conversion.value = value;
    if (currency !== undefined) conversion.currency = currency;

    return conversion;
}

const senders = {
    ga4: (name, params) => window.gtag && window.gtag('event', name, params),
    meta: (name, params) => window.fbq
        && window.fbq(META_STANDARD.includes(name) ? 'track' : 'trackCustom', name, params),
    umami: (name, params) => window.umami && window.umami.track(name, params),
    tiktok: (name, params) => window.ttq && window.ttq.track(name, params),
    google_ads: (label, params) => window.gtag && window.gtag('event', 'conversion', adsConversion(label, params)),
    linkedin: (id) => window.lintrk && window.lintrk('track', { conversion_id: id }),
};

export function createTracker(events) {
    return function track(name, params = {}) {
        const event = events[name];

        if (!event) {
            console.warn(`[tracking] evento fora do catálogo: ${name}`);
            return;
        }

        // um destino bloqueado, com erro ou desconhecido não pode derrubar os outros nem a tela
        Object.entries(event.destinations || {}).forEach(([destination, sent]) => {
            try {
                senders[destination](sent, params);
            } catch (error) {
                console.warn(`[tracking] ${destination} falhou em ${name}`, error);
            }
        });
    };
}
