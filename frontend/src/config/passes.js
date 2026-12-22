// Display-only amounts in EUR cents — must match the Stripe prices behind STRIPE_PRICE_ID_*.
// Checkout charges whatever Stripe has; changing a number here does not change what is billed.
export const formatEur = (cents) => `€${(cents / 100).toFixed(2)}`;

// Trip-length framing, not "subscription" language — the audience is tourists planning a trip,
// and these are one-time purchases. The 3-day pass is highlighted because it matches a typical
// Lapland stay. Prices are set well above Stripe's fixed per-charge fee, and the AI/server cost of
// serving one more pass holder is pennies, so the discounts on longer passes are deliberate.
export const PLANS = [
  {
    plan: 'day',
    title: 'Day Pass',
    subtitle: '24-hour pass',
    priceCents: 299,
    days: 1,
    features: ['Kp forecast', 'Flare alerts', 'Optimal viewing window', 'Historical charts', 'Unlimited AI chat'],
  },
  {
    plan: '3day',
    title: '3-Day Pass',
    subtitle: '72-hour pass',
    priceCents: 599,
    days: 3,
    features: ['Everything in Day Pass', 'Covers a typical Lapland trip'],
    highlight: true,
  },
  {
    plan: 'week',
    title: 'Week Pass',
    subtitle: '7-day pass',
    priceCents: 899,
    days: 7,
    features: ['Everything in 3-Day Pass', 'Best value for a longer stay'],
  },
];

export const LOWEST_PASS_PRICE = formatEur(Math.min(...PLANS.map((p) => p.priceCents)));

// Display only: keep in step with the backend's AI_CHAT_FREE_DAILY_LIMIT, which is what is enforced.
export const FREE_QUESTIONS_PER_DAY = 5;
