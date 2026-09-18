import React, { useEffect, useRef, useState } from 'react';
import { Share2, Check } from 'lucide-react';

const COPIED_LABEL_MS = 2000;

/**
 * Free, ungated — the map's growth/acquisition lever. `navigator.share` where available
 * (mobile), falling back to clipboard copy (desktop). Shares a URL, never a screenshot — no
 * new dependency needed for that.
 */
function ShareMapButton({ url, title }) {
  const [copied, setCopied] = useState(false);
  const timerRef = useRef(null);

  useEffect(() => () => clearTimeout(timerRef.current), []);

  const handleShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({ url, title });
        return;
      } catch (err) {
        if (err?.name === 'AbortError') return; // user cancelled the native share sheet
        // Any other failure (no share targets registered, permission denied, etc.) falls
        // through to the clipboard fallback below rather than silently doing nothing —
        // `navigator.share` existing doesn't guarantee it actually works everywhere.
      }
    }

    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      clearTimeout(timerRef.current);
      timerRef.current = setTimeout(() => setCopied(false), COPIED_LABEL_MS);
    } catch (err) {
      // Clipboard API unavailable/denied — nothing further we can do silently.
    }
  };

  return (
    <button
      onClick={handleShare}
      className="flex items-center gap-1.5 text-xs text-gray-300 hover:text-purple-300 transition-colors px-2 py-1 rounded-lg hover:bg-slate-800/70"
      title="Share this map"
    >
      {copied ? <Check className="w-3.5 h-3.5 text-green-400" /> : <Share2 className="w-3.5 h-3.5" />}
      <span className="whitespace-nowrap">{copied ? 'Link copied' : 'Share'}</span>
    </button>
  );
}

export default ShareMapButton;
