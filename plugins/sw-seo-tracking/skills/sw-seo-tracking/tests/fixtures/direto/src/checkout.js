export function finish(total, user, kind) {
    gtag('event', 'purchase', { value: total, currency: 'BRL', user_email: user.email });
    fbq('track', 'Purchase', { value: total, currency: 'BRL' });
    umami.track('ReportModalOpen');
    fbq('trackCustom', 'button_click', { button: 'cta' });
    gtag('event', 'click_' + kind);
}
