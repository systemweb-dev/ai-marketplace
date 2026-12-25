export function finish(total, user, payload) {
    window.gtag?.('event', 'purchase', { value: total, user_email: user.email });
    window.fbq?.('track', 'Purchase', payload);
    window.umami?.track('ReportModalOpen');
}
