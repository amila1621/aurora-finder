import React from 'react';

/** The moon as it looks from the north. `phase` runs 0 (new) to 0.5 (full) to 1 (new again). */
function MoonIcon({ phase = 0, size = 16 }) {
  const waxing = phase <= 0.5;
  const terminator = Math.cos(2 * Math.PI * phase) * 10;
  const lit = `M12 2 A10 10 0 0 ${waxing ? 1 : 0} 12 22 A${Math.abs(terminator)} 10 0 0 ${(terminator > 0) === waxing ? 0 : 1} 12 2 Z`;
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true">
      <circle cx="12" cy="12" r="10" fill="#3a4654" />
      <path d={lit} fill="#f0f1ec" />
    </svg>
  );
}

export default MoonIcon;
