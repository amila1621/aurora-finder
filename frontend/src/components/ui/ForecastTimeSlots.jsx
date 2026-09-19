import React from 'react';

// Deliberately not `formatClockTime` (which uses the browser's locale 12h/AM-PM format,
// e.g. "05:51 PM") — 9 slots need to fit the widget's width with no horizontal scroll, and
// 24h "17:51" is ~3 characters shorter per slot, which is the difference between fitting and
// not at this width.
function formatSlotTime(iso) {
  return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
}

/**
 * Discrete time-slot picker (e.g. "17:22 | 20:22 | 23:22 | ...") — always visible, even for
 * free users (labels are pure client-side time math off `offsets`, no forecast fetch
 * needed to show them). Selecting a slot is handled entirely by the parent: premium users
 * get real data, free users get a premium-upsell popup — see RegionalAuroraMap.jsx.
 *
 * Equal-width flex (not scrollable) — all `offsets` divide the widget's own width evenly and
 * must always fit without horizontal scrolling, rather than overflowing off a fixed-width row.
 */
function ForecastTimeSlots({ offsets, generatedAt, value, onSelect }) {
  return (
    <div className="flex items-stretch gap-1 px-3 py-2">
      {offsets.map((offset) => {
        const isActive = offset === value;
        const timeLabel = formatSlotTime(new Date(new Date(generatedAt).getTime() + offset * 3600_000).toISOString());
        return (
          <button
            key={offset}
            onClick={() => onSelect(offset)}
            className={`flex-1 min-w-0 px-1 py-1 rounded-lg text-[11px] font-semibold text-center transition-colors ${
              isActive
                ? 'bg-purple-600 text-white'
                : 'bg-slate-800/70 text-gray-300 hover:bg-slate-700/70 hover:text-white'
            }`}
            title={offset === 0 ? 'Live now' : `+${offset}h forecast · approximate`}
          >
            {timeLabel}
          </button>
        );
      })}
    </div>
  );
}

export default ForecastTimeSlots;
