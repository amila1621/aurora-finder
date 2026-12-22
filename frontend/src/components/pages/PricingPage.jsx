import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, Loader2, CalendarDays } from 'lucide-react';
import { postCheckout } from '../../services/apiClient';
import { trackBeginCheckout } from '../../utils/analytics';
import { latestStartDate, todayInFinland } from '../../utils/passDates';
import Footer from '../ui/Footer';
import { PLANS, formatEur } from '../../config/passes';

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
    <div className="min-h-screen bg-ground px-4 py-10">
      <div className="max-w-4xl mx-auto space-y-8">
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <h1 className="text-2xl font-bold text-ink">Get the full forecast</h1>
          </div>
          <p className="text-sm text-mute max-w-lg mx-auto">
            The live score, weather, and regional map are always free, and so are a few AI chat
            messages a day. A pass unlocks the Kp forecast, flare alerts, the optimal viewing
            window, historical charts, and unlimited AI chat for your trip.
          </p>
        </div>

        <div className="max-w-md mx-auto bg-card border border-line rounded-[10px] p-4 space-y-2">
          <label htmlFor="pass-start-date" className="flex items-center gap-2 text-sm font-semibold text-ink">
            <CalendarDays className="w-4 h-4 text-mute" />
            When does your trip start?
          </label>
          <input
            id="pass-start-date"
            type="date"
            value={startDate}
            min={today}
            max={latestStartDate(today)}
            onChange={(e) => setStartDate(e.target.value || today)}
            className="w-full rounded-lg bg-ground border border-line px-3 py-2 text-sm text-ink [color-scheme:dark] "
          />
          <p className="text-sm text-mute">
            {startsLater
              ? 'Your pass starts at 12:00 (Finnish time) on this date, so it covers that whole night. You can change the date any time before it starts.'
              : 'Your pass starts right after payment. Travelling later? Pick your arrival date, up to 12 months ahead.'}
          </p>
        </div>

        {error && <p className="text-sm text-poor text-center">{error}</p>}

        <div className="grid sm:grid-cols-3 gap-4">
          {PLANS.map(({ plan, title, subtitle, features, highlight, priceCents, days }) => (
            <div
              key={plan}
              className={`rounded-[10px] p-5 border flex flex-col gap-4 ${
                highlight ? 'bg-card border-ink' : 'bg-card border-line'
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h2 className="text-lg font-bold text-ink">{title}</h2>
                  {highlight && (
                    <span className="text-sm font-semibold text-mute whitespace-nowrap">
                      Most popular
                    </span>
                  )}
                </div>
                <p className="text-sm text-mute">{subtitle}</p>
              </div>
              <div>
                <p className="flex items-baseline gap-1.5">
                  <span className="text-4xl font-bold text-ink">{formatEur(priceCents)}</span>
                  <span className="text-sm text-mute">one-time</span>
                </p>
                <p className="text-sm text-mute mt-1 h-4">
                  {days > 1 ? `≈ ${formatEur(Math.round(priceCents / days))} per day` : 'Single 24-hour access'}
                </p>
              </div>
              <ul className="space-y-1.5 flex-1">
                {features.map((f) => (
                  <li key={f} className="flex items-start gap-1.5 text-sm text-ink/90">
                    <Check className="w-3.5 h-3.5 text-good flex-shrink-0 mt-0.5" />
                    {f}
                  </li>
                ))}
              </ul>
              <button
                onClick={() => handleChoose(plan)}
                disabled={loadingPlan !== null}
                className={highlight ? 'btn' : 'btn-quiet'}
              >
                {loadingPlan === plan && <Loader2 className="w-4 h-4 animate-spin" />}
                Get {title} · {formatEur(priceCents)}
              </button>
            </div>
          ))}
        </div>

        <p className="text-sm text-center text-mute">
          One-time payment in EUR, no subscription, no auto-renewal. Already have a pass?{' '}
          <Link to="/login" className="text-ink hover:text-ink underline">
            Log in
          </Link>
        </p>
        <p className="text-sm text-center">
          <Link to="/" className="text-mute hover:text-ink">
            &larr; Back to dashboard
          </Link>
        </p>
      </div>
      <Footer />
    </div>
  );
}

export default PricingPage;
