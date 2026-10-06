import React from 'react';
import BzTrendChart from './BzTrendChart';
import KpTrendChart from './KpTrendChart';

/**
 * Bz and Kp trend, stacked in one standalone card (own card chrome, like KpForecastChart) —
 * different units/scales (nT, can go negative, vs the 0-9 Kp index), so one shared chart
 * would need a dual axis; two small charts read cleaner. Gating is the caller's job (see
 * DesktopDashboard/HomePage call sites) — this is just the shared card shell.
 */
function TrendChartsCard({ locked }) {
  return (
    <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 border border-indigo-500/45 h-full">
      <BzTrendChart locked={locked} embedded />
      <div className="border-t border-slate-700/50 mt-3 pt-3">
        <KpTrendChart locked={locked} embedded />
      </div>
    </div>
  );
}

export default TrendChartsCard;
