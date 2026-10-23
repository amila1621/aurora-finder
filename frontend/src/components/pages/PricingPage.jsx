import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Sparkles, Check, Loader2, CalendarDays } from 'lucide-react';
import { postCheckout } from '../../services/apiClient';
import { trackBeginCheckout } from '../../utils/analytics';
import { latestStartDate, todayInFinland } from '../../utils/passDates';
import Footer from '../ui/Footer';

// Display-only amounts in EUR cents — must match the Stripe prices behind STRIPE_PRICE_ID_*.
// Checkout charges whatever Stripe has; changing a number here does not change what is billed.
const formatEur = (cents) => `€${(cents / 100).toFixed(2)}`;

// Trip-length framing, not "subscription" language — the audience is tourists planning a trip,
// and these are one-time purchases. The 3-day pass is highlighted because it matches a typical
// Lapland stay. Prices are set well above Stripe's fixed per-charge fee, and the AI/server cost of
// serving one more pass holder is pennies, so the discounts on longer passes are deliberate.
const PLANS = [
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

function PricingPage() {
  const [loadingPlan, setLoadingPlan] = useState(null);
  const [error, setError] = useState(null);
  // Guests often book a Lapland trip months ahead — let them buy now and have the pass start then.
  const today = todayInFinland();
  const [startDate, setStartDate] = useState(today);
  const startsLater = startDate > today;

  const handleChoose = async (plan) => {
    setError(null);
    setLoadingPlan(plan);
    const { title, priceCents } = PLANS.find((p) => p.plan === plan);
    trackBeginCheckout({ plan, title, priceCents });
    try {
      const { checkout_url } = await postCheckout(plan, startsLater ? startDate : null);
      window.location.href = checkout_url;
    } catch (err) {
      setError(err.message || 'Could not start checkout.');
      setLoadingPlan(null);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 px-4 py-10">
      <div className="max-w-4xl mx-auto space-y-8">
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <Sparkles className="w-6 h-6 text-purple-400" />
            <h1 className="text-2xl font-bold text-white">Get the full forecast</h1>
          </div>
          <p className="text-sm text-gray-400 max-w-lg mx-auto">
            The live score, weather, and regional map are always free, and so are a few AI chat
            messages a day. A pass unlocks the Kp forecast, flare alerts, the optimal viewing
            window, historical charts, and unlimited AI chat for your trip.
          </p>
        </div>

        <div className="max-w-md mx-auto bg-slate-900/70 border border-slate-700 rounded-2xl p-4 space-y-2">
          <label htmlFor="pass-start-date" className="flex items-center gap-2 text-sm font-semibold text-white">
            <CalendarDays className="w-4 h-4 text-purple-300" />
            When does your trip start?
          </label>
          <input
            id="pass-start-date"
            type="date"
            value={startDate}
            min={today}
            max={latestStartDate(today)}
            onChange={(e) => setStartDate(e.target.value || today)}
            className="w-full rounded-lg bg-slate-800 border border-slate-600 px-3 py-2 text-sm text-white [color-scheme:dark] focus:outline-none focus:border-purple-400"
          />
          <p className="text-xs text-gray-400">
            {startsLater
              ? 'Your pass starts at 12:00 (Finnish time) on this date, so it covers that whole night. You can change the date any time before it starts.'
              : 'Your pass starts right after payment. Travelling later? Pick your arrival date, up to 12 months ahead.'}
          </p>
        </div>

        {error && <p className="text-sm text-red-400 text-center">{error}</p>}

        <div className="grid sm:grid-cols-3 gap-4">
          {PLANS.map(({ plan, title, subtitle, features, highlight, priceCents, days }) => (
            <div
              key={plan}
              className={`rounded-2xl p-5 border backdrop-blur-sm flex flex-col gap-4 ${
                highlight ? 'bg-purple-900/30 border-purple-400/60' : 'bg-slate-900/70 border-slate-700'
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h2 className="text-lg font-bold text-white">{title}</h2>
                  {highlight && (
                    <span className="text-[10px] font-semibold uppercase tracking-wide bg-purple-500/30 text-purple-200 rounded-full px-2 py-0.5">
                      Most popular
                    </span>
                  )}
                </div>
                <p className="text-xs text-gray-400">{subtitle}</p>
              </div>
              <div>
                <p className="flex items-baseline gap-1.5">
                  <span className="text-4xl font-bold text-white">{formatEur(priceCents)}</span>
                  <span className="text-xs text-gray-400">one-time</span>
                </p>
                <p className="text-xs text-gray-400 mt-1 h-4">
                  {days > 1 ? `≈ ${formatEur(Math.round(priceCents / days))} per day` : 'Single 24-hour access'}
                </p>
              </div>
              <ul className="space-y-1.5 flex-1">
                {features.map((f) => (
                  <li key={f} className="flex items-start gap-1.5 text-xs text-gray-300">
                    <Check className="w-3.5 h-3.5 text-green-400 flex-shrink-0 mt-0.5" />
                    {f}
                  </li>
                ))}
              </ul>
              <button
                onClick={() => handleChoose(plan)}
                disabled={loadingPlan !== null}
                className={`flex items-center justify-center gap-2 rounded-lg py-2.5 text-sm font-semibold transition-colors disabled:opacity-60 ${
                  highlight
                    ? 'bg-purple-600 hover:bg-purple-500 text-white'
                    : 'bg-slate-800 hover:bg-slate-700 text-white'
                }`}
              >
                {loadingPlan === plan && <Loader2 className="w-4 h-4 animate-spin" />}
                Get {title} · {formatEur(priceCents)}
              </button>
            </div>
          ))}
        </div>

        <p className="text-xs text-center text-gray-500">
          One-time payment in EUR, no subscription, no auto-renewal. Already have a pass?{' '}
          <Link to="/login" className="text-purple-300 hover:text-purple-200 underline">
            Log in
          </Link>
        </p>
        <p className="text-xs text-center">
          <Link to="/" className="text-gray-500 hover:text-gray-400">
            &larr; Back to dashboard
          </Link>
        </p>
      </div>
      <Footer />
    </div>
  );
}

export default PricingPage;
