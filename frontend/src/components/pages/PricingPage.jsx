import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Sparkles, Check, Loader2 } from 'lucide-react';
import { postCheckout } from '../../services/apiClient';

// Trip-length framing, deliberately not "day/week/month pass" — the audience is tourists
// planning a trip, not habitual subscribers, and these are one-time purchases either way.
const PLANS = [
  {
    plan: 'day',
    title: 'Weekend',
    subtitle: '24-hour pass',
    features: ['Kp forecast', 'Flare alerts', 'Optimal viewing window', 'Historical charts'],
  },
  {
    plan: 'week',
    title: 'Week',
    subtitle: '7-day pass',
    features: ['Everything in Weekend', 'Covers a full trip'],
    highlight: true,
  },
  {
    plan: 'month',
    title: 'Month',
    subtitle: '30-day pass',
    features: ['Everything in Week', 'Best value for a longer stay'],
  },
];

function PricingPage() {
  const [loadingPlan, setLoadingPlan] = useState(null);
  const [error, setError] = useState(null);

  const handleChoose = async (plan) => {
    setError(null);
    setLoadingPlan(plan);
    try {
      const { checkout_url } = await postCheckout(plan);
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
            The live score, weather, and regional map are always free. A pass unlocks the Kp
            forecast, flare alerts, the optimal viewing window, and historical charts for your
            trip.
          </p>
        </div>

        {error && <p className="text-sm text-red-400 text-center">{error}</p>}

        <div className="grid sm:grid-cols-3 gap-4">
          {PLANS.map(({ plan, title, subtitle, features, highlight }) => (
            <div
              key={plan}
              className={`rounded-2xl p-5 border backdrop-blur-sm flex flex-col gap-4 ${
                highlight ? 'bg-purple-900/30 border-purple-400/60' : 'bg-slate-900/70 border-slate-700'
              }`}
            >
              <div>
                <h2 className="text-lg font-bold text-white">{title}</h2>
                <p className="text-xs text-gray-400">{subtitle}</p>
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
                Get {title}
              </button>
            </div>
          ))}
        </div>

        <p className="text-xs text-center text-gray-500">
          One-time payment, no subscription. Already have a pass?{' '}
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
    </div>
  );
}

export default PricingPage;
