import React from 'react';
import { Navigation } from 'lucide-react';
import { windDirectionLabel } from './format';

/** `direction` in degrees, `speed` in km/h (Weather.wind_speed_kmh). */
function WindCompass({ direction, speed, size = 96 }) {
  const hasDirection = direction !== null && direction !== undefined;
  const speedColor = (s) => {
    if (s === null || s === undefined) return 'text-gray-300';
    if (s >= 40) return 'text-red-400';
    if (s >= 25) return 'text-yellow-400';
    if (s >= 12) return 'text-green-400';
    return 'text-blue-400';
  };

  return (
    <div className="flex flex-col items-center gap-2">
      <div
        className="relative rounded-full border-2 border-slate-600 bg-slate-800/70 flex-shrink-0"
        style={{ width: size, height: size }}
      >
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="absolute -top-1 text-[10px] font-bold text-gray-300">N</div>
          <div className="absolute -right-1 text-[10px] font-bold text-gray-300">E</div>
          <div className="absolute -bottom-1 text-[10px] font-bold text-gray-300">S</div>
          <div className="absolute -left-1 text-[10px] font-bold text-gray-300">W</div>
        </div>
        <div
          className="absolute inset-0 flex items-center justify-center transition-transform duration-500 motion-reduce:transition-none"
          style={{ transform: `rotate(${direction || 0}deg)` }}
        >
          <Navigation className={`w-6 h-6 ${speedColor(speed)}`} style={{ transform: 'rotate(-45deg)' }} />
        </div>
        <div className="absolute top-1/2 left-1/2 w-1.5 h-1.5 bg-white rounded-full -translate-x-1/2 -translate-y-1/2" />
      </div>
      <div className="text-center">
        <div className={`text-sm font-bold ${speedColor(speed)}`}>
          {hasDirection ? windDirectionLabel(direction) : '--'}
        </div>
        <div className="text-xs text-gray-300">
          {speed !== null && speed !== undefined ? `${speed.toFixed(0)} km/h` : '--'}
        </div>
      </div>
    </div>
  );
}

export default WindCompass;
