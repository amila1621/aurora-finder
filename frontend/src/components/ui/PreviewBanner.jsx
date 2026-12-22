import React from 'react';
import { Link } from 'react-router-dom';

/** Countdown strip shown while a free viewer's premium preview is running (see usePremiumPreview). */
function PreviewBanner({ secondsLeft }) {
  return (
    <p className="border-b border-line bg-card px-4 py-2 text-center text-sm">
      Everything is unlocked for <strong>{secondsLeft} s</strong>.{' '}
      <Link to="/pricing" className="link">Get a pass</Link> to keep it.
    </p>
  );
}

export default PreviewBanner;
