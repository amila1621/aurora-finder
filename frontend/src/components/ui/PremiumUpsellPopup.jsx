import React from 'react';
import { Link } from 'react-router-dom';
import { Lock, X } from 'lucide-react';

/**
 * Centered popup over a widget, triggered by a free user interacting with a specific
 * premium control (e.g. clicking a forecast time-slot) — clearer than a passive lock icon,
 * since it explains what's being unlocked at the exact moment someone tries to use it.
 */
function PremiumUpsellPopup({ title, description, onClose }) {
  return (
    <div
      // Leaflet's own panes (tile/overlay/marker/popup) use z-index up to ~700 internally —
      // this has to clear all of them to actually sit above the map, not just above normal
      // page content.
      className="absolute inset-0 z-[1000] flex items-center justify-center bg-slate-950/80 backdrop-blur-sm rounded-xl"
      onClick={onClose}
    >
      <div
        className="relative flex flex-col items-center gap-2 bg-slate-900 border border-purple-500/45 rounded-xl px-6 py-5 text-center max-w-xs mx-4"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          className="absolute top-2 right-2 text-gray-400 hover:text-white transition-colors"
          aria-label="Close"
        >
          <X className="w-4 h-4" />
        </button>
        <Lock className="w-6 h-6 text-purple-300" />
        <span className="text-sm font-semibold text-white">{title}</span>
        <span className="text-xs text-gray-300 leading-snug">{description}</span>
        <Link
          to="/pricing"
          className="mt-1 text-xs font-semibold text-white bg-purple-600 hover:bg-purple-500 rounded-lg px-4 py-1.5 transition-colors"
        >
          Get a pass
        </Link>
      </div>
    </div>
  );
}

export default PremiumUpsellPopup;
