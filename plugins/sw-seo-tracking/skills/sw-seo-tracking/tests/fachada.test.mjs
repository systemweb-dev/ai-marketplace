import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createTracker } from '../assets/fachada.js';

const catalog = JSON.parse(readFileSync(new URL('./fixtures/corrigido/tracking/events.json', import.meta.url)));
let sent;

beforeEach(() => {
    sent = [];
    globalThis.window = {
        gtag: (...args) => sent.push(['ga4', ...args]),
        fbq: (...args) => sent.push(['meta', ...args]),
        umami: { track: (...args) => sent.push(['umami', ...args]) },
    };
});

test('manda a cada destino o nome que o catálogo diz', () => {
    const track = createTracker(catalog.events);

    track('purchase', { value: 10 });

    assert.deepEqual(sent, [
        ['ga4', 'event', 'purchase', { value: 10 }],
        ['meta', 'track', 'Purchase', { value: 10 }],
        ['umami', 'purchase', { value: 10 }],
    ]);
});

test('evento próprio vai para a Meta como personalizado', () => {
    const track = createTracker(catalog.events);

    track('report_modal_opened');

    assert.deepEqual(sent[1], ['meta', 'trackCustom', 'report_modal_opened', {}]);
});

test('evento fora do catálogo não é enviado', () => {
    const track = createTracker(catalog.events);
    const avisos = [];
    const original = console.warn;
    console.warn = (texto) => avisos.push(texto);

    track('ReportModalOpen');
    console.warn = original;

    assert.deepEqual(sent, []);
    assert.deepEqual(avisos, ['[tracking] evento fora do catálogo: ReportModalOpen']);
});

test('destino que não carregou é pulado sem erro', () => {
    globalThis.window = { gtag: (...args) => sent.push(['ga4', ...args]) };
    const track = createTracker(catalog.events);

    track('purchase');

    assert.deepEqual(sent, [['ga4', 'event', 'purchase', {}]]);
});

test('destino desconhecido ou sem destinos no catálogo não derruba a tela', () => {
    const track = createTracker({
        odd: { destinations: { tiktok: 'x', ga4: 'odd' } },
        empty: {},
    });
    const original = console.warn;
    console.warn = () => {};

    track('odd');
    track('empty');
    console.warn = original;

    assert.deepEqual(sent, [['ga4', 'event', 'odd', {}]]);
});

test('um destino que falha não impede o envio aos outros', () => {
    globalThis.window.gtag = () => { throw new Error('bloqueado'); };
    const track = createTracker(catalog.events);
    const original = console.warn;
    console.warn = () => {};

    track('purchase');
    console.warn = original;

    assert.deepEqual(sent.map(([destination]) => destination), ['meta', 'umami']);
});
