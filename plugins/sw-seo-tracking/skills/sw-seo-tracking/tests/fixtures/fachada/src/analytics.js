import { currentUser } from './session.js';

export const analytics = {
    trackEvent(eventName, data = {}) {
        const enriched = {
            user_id: currentUser.id,
            user_email: currentUser.email,
            ...data,
        };

        window.gtag('event', eventName, enriched);
        window.fbq('trackCustom', eventName, enriched);
        window.umami.track(eventName, enriched);
    },

    trackPurchase(value) {
        return this.trackEvent('Purchase', { value, currency: 'BRL' });
    },
};
