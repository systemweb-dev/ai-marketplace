import { analytics } from './analytics.js';

function trackHelp(name, data) {
    analytics.trackEvent(name, data);
}

export function clickSource() {
    trackHelp('help_source_click', { source_id: 7 });
}
