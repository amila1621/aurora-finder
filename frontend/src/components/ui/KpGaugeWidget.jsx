import React from 'react';
import { TONE_HEX, TONE_TEXT, kpTone, kpWord } from '../../utils/conditions';
import { formatClockTime } from './format';

const R = 80;
const BANDS = [
  { from: 0, to: 3, tone: 'poor' },
  { from: 3, to: 4, tone: 'fair' },
  { from: 4, to: 9, tone: 'good' },
];

const point = (kp) => {
  const rad = Math.PI * (1 - kp / 9);
  return `${100 + R * Math.cos(rad)} ${100 - R * Math.sin(rad)}`;
};

/**
 * Semicircle Kp gauge. `kp` is the backend's reading; `estimated` marks NOAA's live estimate, as opposed to
 * the official 3-hour index.
 */
function KpGaugeWidget({ kp, timeTag, estimated = false }) {
  const hasValue = kp !== null && kp !== undefined;
  const angle = ((hasValue ? Math.min(9, Math.max(0, kp)) : 0) / 9) * 180 - 90;

  return (
    <div className="flex items-center justify-center gap-5 xl:flex-col xl:gap-3.5 xl:text-center">
      <svg viewBox="8 8 184 104" className="w-40 flex-shrink-0 xl:w-[270px] xl:max-w-full" aria-hidden="true">
        {BANDS.map(({ from, to, tone }) => (
          <path
            key={tone}
            d={`M ${point(from ? from + 0.05 : 0)} A ${R} ${R} 0 0 1 ${point(to < 9 ? to - 0.05 : 9)}`}
            fill="none"
            stroke={TONE_HEX[tone]}
            strokeWidth="14"
          />
        ))}
        {hasValue && (
          <line x1="100" y1="100" x2="100" y2="36" stroke="#f0f1ec" strokeWidth="4" strokeLinecap="round" transform={`rotate(${angle} 100 100)`} />
        )}
        <circle cx="100" cy="100" r="7" fill="#f0f1ec" />
      </svg>
      <div>
        <p className="text-4xl font-bold leading-none xl:text-[52px]">{hasValue ? kp.toFixed(1) : '--'}</p>
        <p className={`mt-1.5 text-[15px] font-semibold ${TONE_TEXT[kpTone(kp)]}`}>{kpWord(kp)}</p>
        <p className="text-[13px] text-mute">
          {timeTag ? `${estimated ? 'Live estimate' : '3-hour value from'} ${formatClockTime(timeTag)}` : 'Awaiting data'}
        </p>
      </div>
    </div>
  );
}

export default KpGaugeWidget;
