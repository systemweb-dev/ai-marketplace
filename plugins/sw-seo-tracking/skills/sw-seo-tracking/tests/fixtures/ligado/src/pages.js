import catalog from '../tracking/events.json';
import { createTracker } from './fachada.js';

const track = createTracker(catalog.events);

export function finish(total, planSlug) {
    track('purchase', { value: total, currency: 'BRL', plan_slug: planSlug });
}

export function openReport() {
    track('report_modal_opened', { area: 'reports' });
}
