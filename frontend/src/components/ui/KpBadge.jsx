import React from 'react';
import { kpStatus } from './format';

/** Compact Kp pill used in the header — same visual language as the gauge. */
function KpBadge({ kp }) {
  if (kp === null || kp === undefined) return null;
  const status = kpStatus(kp);

  return (
    <div className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border flex-shrink-0 bg-slate-800/60 ${status.border}`}>
      <div className={`w-1.5 h-1.5 rounded-full animate-pulse ${status.dot}`} />
      <span className={`text-xs font-semibold whitespace-nowrap ${status.color}`}>Kp {kp.toFixed(1)}</span>
      <span className={`text-[10px] font-medium hidden sm:block ${status.color} opacity-70`}>{status.level.toUpperCase()}</span>
    </div>
  );
}

export default KpBadge;
