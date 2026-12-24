import React from 'react';
import { Activity } from 'lucide-react';
import { formatClockTime, kpStatus } from './format';

/**
 * Semicircle Kp-index gauge. Pure display — `kp` is already the computed
 * NOAA reading from `snapshot.space_weather.kp.value`. `estimated` marks NOAA's live estimate, as
 * opposed to the official 3-hour index.
 */
function KpGaugeWidget({ kp, timeTag, estimated = false, embedded = false, compact = false }) {
  const hasValue = kp !== null && kp !== undefined;
  const status = kpStatus(kp);

  // Needle angle: 0 (Kp 0) -> -90deg, 9 (Kp 9) -> +90deg across the semicircle.
  const clamped = hasValue ? Math.min(9, Math.max(0, kp)) : 0;
  const angle = (clamped / 9) * 180 - 90;

  // Semicircle arc geometry (radius 80, centered at 100,100).
  const R = 80;
  const CX = 100;
  const CY = 100;
  const describeArc = (startAngleDeg, endAngleDeg) => {
    const toXY = (deg) => {
      const rad = ((deg - 180) * Math.PI) / 180;
      return [CX + R * Math.cos(rad), CY + R * Math.sin(rad)];
    };
    const [x1, y1] = toXY(startAngleDeg);
    const [x2, y2] = toXY(endAngleDeg);
    const largeArc = endAngleDeg - startAngleDeg > 180 ? 1 : 0;
    return `M ${x1} ${y1} A ${R} ${R} 0 ${largeArc} 1 ${x2} ${y2}`;
  };

  // Color bands across 0-9: quiet(cyan) / moderate(yellow) / strong(orange) / storm(red)
  const bands = [
    { from: 0, to: 3, color: '#22d3ee' },
    { from: 3, to: 5, color: '#facc15' },
    { from: 5, to: 7, color: '#fb923c' },
    { from: 7, to: 9, color: '#f87171' },
  ];

  return (
    <div
      className={
        embedded
          ? ''
          : `bg-gradient-to-br ${status.bg} rounded-xl p-4 border ${status.border} backdrop-blur-sm h-full`
      }
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-purple-400" />
          <span className="text-sm font-semibold text-purple-300">Kp Index</span>
        </div>
        <div className={`px-2 py-1 rounded-full text-xs font-bold ${status.color} bg-slate-800/60`}>
          {status.level}
        </div>
      </div>

      <div className="flex justify-center mb-2">
        <svg viewBox="0 0 200 115" className={`w-full ${compact ? 'max-w-[160px]' : 'max-w-[220px]'}`}>
          {bands.map((band) => (
            <path
              key={band.from}
              d={describeArc((band.from / 9) * 180, (band.to / 9) * 180)}
              fill="none"
              stroke={band.color}
              strokeWidth="14"
              strokeLinecap="butt"
              opacity="1"
            />
          ))}
          {/* Needle */}
          {hasValue && (
            <g transform={`rotate(${angle} ${CX} ${CY})`}>
              <line x1={CX} y1={CY} x2={CX} y2={CY - R + 14} stroke="white" strokeWidth="3" strokeLinecap="round" />
            </g>
          )}
          <circle cx={CX} cy={CY} r="6" fill="white" />
        </svg>
      </div>

      <div className="text-center -mt-2">
        <div className={`${compact ? 'text-2xl' : 'text-4xl'} font-bold ${status.color}`}>
          {hasValue ? kp.toFixed(2) : '--'}
        </div>
        <div className="text-xs text-gray-400 mt-1">
          {timeTag ? `${estimated ? 'Live estimate' : '3-hour value from'} ${formatClockTime(timeTag)}` : 'Awaiting data'}
        </div>
      </div>
    </div>
  );
}

export default KpGaugeWidget;
