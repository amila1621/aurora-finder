import React from 'react';
import { Clock } from 'lucide-react';
import { formatClockTime } from './format';

/**
 * Steps through already-fetched forecast snapshots by ARRAY INDEX, not raw hours — every
 * position the slider can land on is data already in memory, so dragging never fires a
 * network request.
 */
function ForecastTimeSlider({ snapshots = [], generatedAt, value, onChange }) {
  const disabled = snapshots.length === 0;
  const index = Math.max(0, snapshots.findIndex((s) => s.hours_ahead === value));
  const active = snapshots[index];

  const targetTimeLabel = active
    ? formatClockTime(new Date(new Date(generatedAt).getTime() + active.hours_ahead * 3600_000).toISOString())
    : '--:--';

  return (
    <div className="flex items-center gap-2 px-4 py-1.5 text-xs text-gray-300">
      <Clock className="w-3.5 h-3.5 text-purple-300 flex-shrink-0" />
      <input
        type="range"
        min={0}
        max={Math.max(0, snapshots.length - 1)}
        step={1}
        value={index}
        disabled={disabled}
        onChange={(e) => {
          const snapshot = snapshots[Number(e.target.value)];
          if (snapshot) onChange(snapshot.hours_ahead);
        }}
        className="flex-1 accent-purple-500 disabled:opacity-40"
      />
      <span className="whitespace-nowrap font-semibold text-white">{targetTimeLabel}</span>
      <span className="whitespace-nowrap text-purple-300">
        {active?.hours_ahead === 0 ? 'Live now' : active ? `+${active.hours_ahead}h forecast · approximate` : ''}
      </span>
    </div>
  );
}

export default ForecastTimeSlider;
