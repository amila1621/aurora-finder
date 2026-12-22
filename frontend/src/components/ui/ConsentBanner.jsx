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
      <div className="max-w-3xl mx-auto bg-card border border-line rounded-[10px] p-4 flex flex-col sm:flex-row items-center gap-3">
        <p className="text-sm text-ink/90 flex-1 text-center sm:text-left">
          We use cookies for site analytics (Google Tag Manager). We won't set analytics cookies
          unless you accept — see our{' '}
          <Link to="/privacy" className="text-ink hover:text-ink underline">
            Privacy Policy
          </Link>
          .
        </p>
        <div className="flex gap-2 flex-shrink-0">
          <button
            onClick={() => choose(false)}
            className="text-sm font-semibold text-ink/90 hover:text-ink bg-ground hover:bg-line rounded-lg px-4 py-2 transition-colors"
          >
            Reject
          </button>
          <button
            onClick={() => choose(true)}
            className="text-sm font-semibold text-ground bg-ink hover:bg-white rounded-lg px-4 py-2 transition-colors"
          >
            Accept
          </button>
        </div>
      </div>
    </div>
  );
}

export default ConsentBanner;
