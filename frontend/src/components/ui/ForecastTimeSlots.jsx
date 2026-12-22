import React from 'react';
import { Lock } from 'lucide-react';
import { formatClockTime } from './format';

/**
 * Time picker for the map: now, then every three hours. Shown to free viewers too, with a lock; what a tap
 * does is up to the parent (premium gets the forecast, free gets the pass offer).
 */
function ForecastTimeSlots({ offsets, generatedAt, value, onSelect, locked = false }) {
  return (
    <div className="grid grid-cols-5 gap-1.5 xl:grid-cols-9">
      {offsets.map((offset) => {
        const active = offset === value;
        const isLocked = locked && offset !== 0;
        return (
          <button
            key={offset}
            type="button"
            onClick={() => onSelect(offset)}
            aria-pressed={active}
            className={`flex min-h-[44px] min-w-0 items-center justify-center gap-1 rounded-md border text-[13px] font-semibold transition-colors ${
              active ? 'border-ink bg-ink text-ground' : `border-line hover:border-field ${isLocked ? 'text-mute' : 'text-ink'}`
            }`}
          >
            {isLocked && <Lock className="h-3 w-3 flex-shrink-0" aria-label="Requires a pass" />}
            {offset === 0 ? 'Now' : formatClockTime(new Date(generatedAt).getTime() + offset * 3600_000)}
          </button>
        );
      })}
    </div>
  );
}

export default ForecastTimeSlots;
