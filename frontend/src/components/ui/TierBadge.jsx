import React from 'react';
import { Link } from 'react-router-dom';

/** Header note: the pass is active, or where to get one. */
function TierBadge({ tier }) {
  if (tier === 'premium') return <span className="hidden text-sm text-mute sm:inline">Pass active</span>;
  return (
    <Link to="/pricing" className="link hidden min-h-[44px] items-center text-[15px] sm:inline-flex">
      Get a pass
    </Link>
  );
}

export default TierBadge;
