import React from 'react';
import { Moon, MapPin, Navigation } from 'lucide-react';

const BORTLE_COLORS = [
  '#4ADE80', '#86EFAC', '#BEF264', // 1-3 green
  '#FDE047', '#FACC15',            // 4-5 yellow
  '#FB923C', '#F97316',            // 6-7 orange
  '#EF4444', '#DC2626',            // 8-9 red
];

const getBortleTextColor = (b) => {
  if (b <= 3) return 'text-green-400';
  if (b <= 5) return 'text-yellow-400';
  if (b <= 7) return 'text-orange-400';
  return 'text-red-400';
};

/** Renders `snapshot.astronomy.dark_sky` — backend already decided visibility. */
function DarkSkyWidget({ darkSky, city, embedded = false }) {
  if (!darkSky) {
    return embedded ? null : (
      <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-6 border border-indigo-500/45 animate-pulse h-full">
        <div className="h-5 w-36 bg-white/5 rounded mb-4" />
        <div className="h-20 bg-white/5 rounded-lg" />
      </div>
    );
  }

  const {
    local_bortle: bortle,
    required_bortle: requiredBortle,
    is_visible: isVisible,
    nearest_place: nearestPlace,
    nearest_distance_km: nearestKm,
    estimated,
  } = darkSky;
  const currentColor = BORTLE_COLORS[Math.max(1, Math.min(9, bortle)) - 1];

  return (
    <div className={embedded ? '' : 'bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-indigo-500/45 h-full'}>
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2 min-w-0">
          <div className="p-1.5 bg-indigo-500/20 rounded-lg flex-shrink-0">
            <Moon className="w-4 h-4 text-indigo-400" />
          </div>
          <h3 className="text-sm md:text-base font-bold text-white">Dark Sky</h3>
        </div>
        {city && (
          <div className="flex items-center gap-1 text-[11px] text-gray-400 flex-shrink-0 max-w-[110px]">
            <MapPin className="w-3 h-3 flex-shrink-0" />
            <span className="truncate">{city}</span>
          </div>
        )}
      </div>

      <div className="flex items-baseline justify-between gap-3 mb-3">
        <p className="text-xs text-gray-400">{estimated ? 'Bortle Scale (estimated)' : 'Bortle Scale (local)'}</p>
        <div className="flex-shrink-0 text-right">
          <span className={`text-3xl font-bold leading-none ${getBortleTextColor(bortle)}`} style={{ textShadow: `0 0 16px ${currentColor}60` }}>
            {bortle}
          </span>
          <span className="text-xs text-gray-500 ml-0.5">/9</span>
        </div>
      </div>

      <div className="flex gap-1 mb-4">
        {BORTLE_COLORS.map((color, i) => {
          const level = i + 1;
          const isCurrent = level === bortle;
          return (
            <div key={level} className="flex-1 flex flex-col items-center gap-1">
              <div
                className="w-full rounded-sm transition-all duration-500"
                style={{
                  height: isCurrent ? 12 : 7,
                  background: level <= bortle ? color : 'rgba(255,255,255,0.12)',
                  boxShadow: isCurrent ? `0 0 8px ${color}` : 'none',
                }}
              />
            </div>
          );
        })}
      </div>

      {(nearestPlace || estimated) && (
        <p className="text-[11px] text-gray-500 mb-3">
          {estimated
            ? 'No light-pollution data near you, so this is a rough estimate.'
            : `Sky brightness taken from ${nearestPlace}, ${nearestKm} km away.`}
        </p>
      )}

      <div className={`rounded-lg p-3 border ${isVisible ? 'bg-green-500/20 border-green-500/45' : 'bg-orange-500/20 border-orange-500/45'}`}>
        <div className="flex items-center gap-2 mb-1">
          <Navigation className={`w-3.5 h-3.5 flex-shrink-0 ${isVisible ? 'text-green-400' : 'text-orange-400'}`} />
          <span className={`text-xs font-bold uppercase tracking-wider ${isVisible ? 'text-green-400' : 'text-orange-400'}`}>
            {isVisible ? 'Aurora Visible From Here' : 'Location Too Bright'}
          </span>
        </div>
        <p className="text-[11px] text-gray-400">
          Requires Bortle &le; {requiredBortle} at current activity &middot; here it's {bortle}
        </p>
      </div>
    </div>
  );
}

export default DarkSkyWidget;
