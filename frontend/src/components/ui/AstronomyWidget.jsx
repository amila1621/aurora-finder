import React from 'react';
import { Sun, Clock, Sunrise } from 'lucide-react';
import { moonEmoji, formatClockTime, timeZoneFor, twilightColor } from './format';

/** Renders `snapshot.astronomy` — moon, twilight, and the optimal viewing window. */
function AstronomyWidget({ astronomy, location }) {
  if (!astronomy) {
    return (
      <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-6 border border-purple-500/45 animate-pulse h-full">
        <div className="h-5 w-40 bg-white/5 rounded mb-4" />
        <div className="h-24 bg-white/5 rounded-lg" />
      </div>
    );
  }

  const { moon, sun_elevation_deg: sunElevation, twilight_type: twilightType, magnetic_midnight_local: magneticMidnight, optimal_viewing_window: viewingWindow } = astronomy;
  const twilight = twilightColor(twilightType);
  const timeZone = timeZoneFor(location);

  return (
    <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-purple-500/45 h-full">
      <div className="flex items-center gap-2 mb-4">
        <Sun className="w-5 h-5 text-purple-400" />
        <h3 className="text-sm md:text-base font-bold text-white">Astronomy</h3>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-slate-800/70 rounded-lg p-3 text-center">
          <span className="text-3xl block mb-1">{moonEmoji(moon?.phase_name)}</span>
          <div className="text-xs font-semibold text-purple-300">{moon?.phase_name ?? '--'}</div>
          <div className="text-[10px] text-gray-400 mt-0.5">{moon?.illumination_pct ?? '--'}% illuminated</div>
        </div>
        <div className={`rounded-lg p-3 text-center border ${twilight.bg} ${twilight.border}`}>
          <Sunrise className={`w-6 h-6 mx-auto mb-1 ${twilight.color}`} />
          <div className={`text-xs font-semibold ${twilight.color}`}>{twilightType ?? '--'}</div>
          <div className="text-[10px] text-gray-400 mt-0.5">
            Sun {sunElevation !== null && sunElevation !== undefined ? `${sunElevation.toFixed(1)}°` : '--'}
          </div>
        </div>
      </div>

      <div className="space-y-2 text-xs">
        <div className="flex items-center justify-between bg-slate-800/60 rounded-lg px-3 py-2">
          <span className="flex items-center gap-1.5 text-gray-300">
            <Clock className="w-3.5 h-3.5" /> Magnetic midnight
          </span>
          <span className="font-semibold text-white">{formatClockTime(magneticMidnight)}</span>
        </div>
        <div className="flex items-center justify-between bg-slate-800/60 rounded-lg px-3 py-2">
          <span className="text-gray-300">Optimal viewing window</span>
          <span className="font-semibold text-purple-300">
            {formatClockTime(viewingWindow?.start, timeZone)} &ndash; {formatClockTime(viewingWindow?.end, timeZone)}
          </span>
        </div>
      </div>
    </div>
  );
}

export default AstronomyWidget;
