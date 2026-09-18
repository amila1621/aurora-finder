import React from 'react';
import { Link } from 'react-router-dom';
import { Crown } from 'lucide-react';

/** "Premium"/"Free" pill for the header, mirroring ConnectionStatus's pill pattern. */
function TierBadge({ tier }) {
  if (tier === 'premium') {
    return (
      <div
        className="flex items-center gap-1 text-[11px] font-semibold text-amber-300"
        title="You have an active pass"
      >
        <Crown className="w-3.5 h-3.5" />
        <span className="hidden sm:inline">Premium</span>
      </div>
    );
  }

  return (
    <Link
      to="/pricing"
      className="flex items-center gap-1 text-[11px] font-medium text-gray-400 hover:text-purple-300 transition-colors"
      title="Get a pass for the full forecast"
    >
      <span className="hidden sm:inline">Free</span>
    </Link>
  );
}

export default TierBadge;
