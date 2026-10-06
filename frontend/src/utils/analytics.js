// Pushes dataLayer events GTM can pick up with a Custom Event trigger. Consent Mode (see
// public/index.html + utils/consent.js) decides how any resulting tag actually behaves — this
// file doesn't need to know or check the current consent state.

function pushEvent(payload) {
  if (!window.dataLayer) return; // GTM/dataLayer isn't present in tests or a stale dev build
  window.dataLayer.push(payload);
}

/** GA4's standard ecommerce event for a checkout button click. */
export function trackBeginCheckout({ plan, title, priceCents }) {
  pushEvent({ ecommerce: null }); // clear any previous ecommerce object first (GA4 recommendation)
  pushEvent({
    event: 'begin_checkout',
    ecommerce: {
      currency: 'EUR',
      value: priceCents / 100,
      items: [{ item_id: plan, item_name: title, price: priceCents / 100, quantity: 1 }],
    },
  });
}
