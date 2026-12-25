// Ponto único de envio de eventos. O nome vem do catálogo (tracking/events.json), que diz como
// cada evento se chama em cada destino. Nenhum outro arquivo chama gtag, fbq ou umami.

const META_STANDARD = [
    'AddPaymentInfo', 'AddToCart', 'AddToWishlist', 'CompleteRegistration', 'Contact', 'CustomizeProduct',
    'Donate', 'FindLocation', 'InitiateCheckout', 'Lead', 'Purchase', 'Schedule', 'Search', 'StartTrial',
    'SubmitApplication', 'Subscribe', 'ViewContent',
];

const senders = {
    ga4: (name, params) => window.gtag && window.gtag('event', name, params),
    meta: (name, params) => window.fbq
        && window.fbq(META_STANDARD.includes(name) ? 'track' : 'trackCustom', name, params),
    umami: (name, params) => window.umami && window.umami.track(name, params),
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
