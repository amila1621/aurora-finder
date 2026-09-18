import React from 'react';
import { Wind, Zap, ArrowDown, ArrowUp, Minus, Flame } from 'lucide-react';
import { fmt, fmtInt, xrayClassColor } from './format';
import Gated from './Gated';

/**
 * Renders `snapshot.space_weather.solar_wind`, `.xray`, and `.flares`. Solar wind/X-ray
 * stay free; only the flares section is gated (`flaresLocked`) — flares comes back `[]`
 * from the backend for free users, so we lock the section rather than showing a
 * misleading "no flares" when it's actually just hidden.
 */
function SolarWindWidget({ solarWind, xray, flares = [], flaresLocked = false }) {
  if (!solarWind && !xray) {
    return (
      <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-6 border border-cyan-500/45 animate-pulse h-full">
        <div className="h-5 w-40 bg-white/5 rounded mb-4" />
        <div className="h-24 bg-white/5 rounded-lg" />
      </div>
    );
  }

  const bzSouthward = solarWind?.bz !== null && solarWind?.bz !== undefined && solarWind.bz < 0;

  const TrendIcon = xray?.trend === 'rising' ? ArrowUp : xray?.trend === 'falling' ? ArrowDown : Minus;
  const trendColor = xray?.trend === 'rising' ? 'text-red-400' : xray?.trend === 'falling' ? 'text-green-400' : 'text-gray-300';

  return (
    <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-cyan-500/45 h-full">
      <div className="flex items-center gap-2 mb-4">
        <Wind className="w-5 h-5 text-cyan-400" />
        <h3 className="text-sm md:text-base font-bold text-white">Solar Wind &amp; X-ray</h3>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-4">
        <div className="bg-slate-800/70 rounded-lg p-3 text-center">
          <div className="text-xl font-bold text-white">{fmtInt(solarWind?.speed, ' km/s')}</div>
          <div className="text-[10px] text-gray-300 mt-0.5">Speed</div>
        </div>
        <div className="bg-slate-800/70 rounded-lg p-3 text-center">
          <div className="text-xl font-bold text-white">{fmt(solarWind?.density, 1, ' p/cm³')}</div>
          <div className="text-[10px] text-gray-300 mt-0.5">Density</div>
        </div>
        <div className="bg-slate-800/70 rounded-lg p-3 text-center">
          <div className={`text-xl font-bold ${bzSouthward ? 'text-green-400' : 'text-white'}`}>{fmt(solarWind?.bz, 1, ' nT')}</div>
          <div className="text-[10px] text-gray-300 mt-0.5">Bz {bzSouthward && '(south)'}</div>
        </div>
        <div className="bg-slate-800/70 rounded-lg p-3 text-center">
          <div className="text-xl font-bold text-white">{fmt(solarWind?.bt, 1, ' nT')}</div>
          <div className="text-[10px] text-gray-300 mt-0.5">Bt</div>
        </div>
      </div>

      <div className="flex items-center justify-between bg-slate-800/60 rounded-lg px-3 py-2.5 mb-3">
        <div className="flex items-center gap-2">
          <Zap className={`w-4 h-4 ${xrayClassColor(xray?.xray_class)}`} />
          <span className="text-xs text-gray-300">X-ray class</span>
        </div>
        <div className="flex items-center gap-2">
          <span className={`text-sm font-bold ${xrayClassColor(xray?.xray_class)}`}>{xray?.xray_class ?? '--'}</span>
          <span className="text-[10px] text-gray-400">{xray?.flux ? xray.flux.toExponential(1) : '--'} W/m&sup2;</span>
          <TrendIcon className={`w-3.5 h-3.5 ${trendColor}`} />
        </div>
      </div>

      <Gated locked={flaresLocked} label="Flare alerts">
        {flares.length > 0 ? (
          <div>
            <div className="text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex items-center gap-1">
              <Flame className="w-3 h-3" /> Recent Flares
            </div>
            <div className="space-y-1.5">
              {flares.map((flare, i) => (
                <div key={`${flare.flare_class}-${i}`} className="flex items-center justify-between text-xs bg-slate-800/60 rounded-lg px-3 py-1.5">
                  <span className="font-semibold text-orange-300">{flare.flare_class}</span>
                  <span className="text-gray-400">
                    Arrival ~{flare.estimated_arrival ? new Date(flare.estimated_arrival).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '--'}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="text-xs text-gray-400 text-center py-2">No recent flare events</div>
        )}
      </Gated>
    </div>
  );
}

export default SolarWindWidget;
