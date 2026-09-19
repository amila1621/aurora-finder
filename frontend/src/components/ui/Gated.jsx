import React from 'react';
import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';

/**
 * Wraps premium content with a visible-but-locked overlay when `locked` is true — deliberately
 * not hidden entirely, since seeing a locked feature (and what it looks like) converts better
 * than not knowing it exists.
 *
 * `variant="card"` (default): blurs the wrapped content and centers a CTA overlay on top.
 * Pass `description` for a second line explaining specifically what unlocking gets you —
 * free users should never have to guess what a locked feature actually does.
 * `variant="inline"`: for tight spaces (a single stat row) — swaps the content for a small
 * lock + label rather than blurring, since there's no room for an overlay.
 */
function Gated({ locked, variant = 'card', label = 'Premium', description, children }) {
  if (!locked) return children;

  if (variant === 'inline') {
    return (
      <Link
        to="/pricing"
        className="inline-flex items-center gap-1 text-purple-300 hover:text-purple-200 transition-colors"
      >
        <Lock className="w-3 h-3" />
        <span className="text-[10px] font-semibold">{label}</span>
      </Link>
    );
  }

  return (
    // min-h-[7rem]: some callers wrap very short content (e.g. SolarWindWidget's flares
    // section can be a single line, "No recent flare events") — without a floor here, the
    // overlay CTA box below (which needs ~7rem to fit its icon + two lines + padding) would
    // be centered inside a shorter-than-that wrapper and visually overflow past its own
    // card's edges into whatever renders after it in the page, with no clipping to stop it.
    <div className="relative h-full min-h-[7rem]">
      <div className="blur-sm pointer-events-none select-none opacity-60 h-full">{children}</div>
      <div className="absolute inset-0 z-20 flex items-center justify-center rounded-xl p-3">
        <Link
          to="/pricing"
          className="flex flex-col items-center gap-1.5 bg-slate-900/90 backdrop-blur-sm border border-purple-500/40 rounded-xl px-5 py-4 text-center hover:border-purple-400/60 transition-colors max-w-xs"
        >
          <Lock className="w-5 h-5 text-purple-300" />
          <span className="text-xs font-semibold text-white">{label} feature</span>
          {description && <span className="text-[11px] text-gray-300 leading-snug">{description}</span>}
          <span className="text-[10px] text-purple-300 underline">Get a pass</span>
        </Link>
      </div>
    </div>
  );
}

export default Gated;
