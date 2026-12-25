import { analytics } from './analytics.js';
import { EVENTS } from './events.js';

export function openReport() {
    analytics.trackEvent(EVENTS.REPORT_OPEN, { area: 'reports' });
}

export function searchHelp(query) {
    analytics.trackEvent('help_search', { query });
}

export function clickAnything() {
    analytics.trackEvent('button_click');
    analytics.trackEvent(EVENTS.MISSING);
    fbq('track', 'Lead');
}

document.querySelectorAll('[data-track]').forEach((element) => {
    element.addEventListener('click', () => analytics.trackEvent(element.dataset.track, {}));
});
