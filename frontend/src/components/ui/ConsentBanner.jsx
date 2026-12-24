import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { getStoredConsent, setConsent } from '../../utils/consent';

/**
 * Sitewide cookie banner gating Google Tag Manager via Consent Mode (see the default-consent
 * script in public/index.html). Mounted once in App.js, outside <Routes>, so it shows on every
 * route — not just the pages that render <Footer />.
 */
function ConsentBanner() {
  const [decided, setDecided] = useState(() => getStoredConsent() !== null);

  if (decided) return null;

  const choose = (granted) => {
    setConsent(granted);
    setDecided(true);
  };

  return (
    <div className="fixed bottom-20 md:bottom-0 left-0 right-0 z-[10000] p-3">
      <div className="max-w-3xl mx-auto bg-slate-900 border border-purple-500/45 rounded-xl shadow-2xl shadow-black/40 p-4 flex flex-col sm:flex-row items-center gap-3">
        <p className="text-xs text-gray-300 flex-1 text-center sm:text-left">
          We use cookies for site analytics (Google Tag Manager). We won't set analytics cookies
          unless you accept — see our{' '}
          <Link to="/privacy" className="text-purple-300 hover:text-purple-200 underline">
            Privacy Policy
          </Link>
          .
        </p>
        <div className="flex gap-2 flex-shrink-0">
          <button
            onClick={() => choose(false)}
            className="text-xs font-semibold text-gray-300 hover:text-white bg-slate-800 hover:bg-slate-700 rounded-lg px-4 py-2 transition-colors"
          >
            Reject
          </button>
          <button
            onClick={() => choose(true)}
            className="text-xs font-semibold text-white bg-purple-600 hover:bg-purple-500 rounded-lg px-4 py-2 transition-colors"
          >
            Accept
          </button>
        </div>
      </div>
    </div>
  );
}

export default ConsentBanner;
