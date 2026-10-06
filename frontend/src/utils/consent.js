// Must match the key read synchronously in public/index.html's Consent Mode default script.
const CONSENT_KEY = 'aurora_cookie_consent';

export function getStoredConsent() {
  try {
    return localStorage.getItem(CONSENT_KEY); // 'granted' | 'denied' | null (undecided)
  } catch (_) {
    return null; // private-browsing/blocked storage — treat as undecided every visit
  }
}

/** Persists the choice and tells GTM's Consent Mode about it so configured tags can react. */
export function setConsent(granted) {
  const value = granted ? 'granted' : 'denied';
  try {
    localStorage.setItem(CONSENT_KEY, value);
  } catch (_) {
    // ignore — choice just won't be remembered next visit in this browser
  }
  if (typeof window.gtag === 'function') {
    window.gtag('consent', 'update', {
      analytics_storage: value,
      ad_storage: value,
      ad_user_data: value,
      ad_personalization: value,
    });
  }
}
