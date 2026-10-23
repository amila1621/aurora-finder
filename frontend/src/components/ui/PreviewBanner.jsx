import React from 'react';
import { Link } from 'react-router-dom';
import { Crown } from 'lucide-react';

/** Countdown strip shown while a free viewer's premium preview is running (see usePremiumPreview). */
function PreviewBanner({ secondsLeft }) {
  return (
    <p role="status" className="flex items-center justify-center gap-2 bg-purple-500/15 border-b border-purple-500/35 text-purple-100 text-xs px-3 py-1.5">
      <Crown className="w-3.5 h-3.5 text-amber-300 flex-shrink-0" />
      <span>
        Premium preview — all features unlocked for <span className="font-semibold tabular-nums">{secondsLeft}s</span>
      </span>
      <Link to="/pricing" className="text-purple-300 underline hover:text-purple-200 whitespace-nowrap">
        Get a pass
      </Link>
    </p>
  );
}

export default PreviewBanner;
