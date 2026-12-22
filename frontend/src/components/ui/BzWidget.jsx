import React from 'react';
import { Card, PassLink, ScaleBar } from './Card';
import BzTrendChart from './BzTrendChart';
import { bzLevel } from '../../utils/conditions';
import { fmt, formatClockTime } from './format';

// Left to right = worst to best.
const TONES = ['poor', 'poor', 'fair', 'good', 'good'];

/**
 * Bz in plain language. `bz` is a 10-minute average; `latest` is the newest one-minute reading, for comparing
 * with other sites. The 12-hour line under it is premium.
 */
function BzWidget({ bz, latest, latestTime, locked = false }) {
  const hasValue = bz !== null && bz !== undefined;

  return (
    <Card title="Magnetic field (Bz)">
      <div>
        <div className="flex items-baseline justify-between gap-3">
          <span className="text-[15px]">10-min average</span>
          <span className="whitespace-nowrap font-bold">
            <span className="text-[26px]">{fmt(bz, 1)}</span>
            <span className="text-sm font-medium text-mute"> nT</span>
          </span>
        </div>
        {latest != null && (
          <p className="text-[13px] text-mute">
            Latest {fmt(latest, 1)} nT at {formatClockTime(latestTime)}
          </p>
        )}
      </div>
      <ScaleBar tones={TONES} current={hasValue ? bzLevel(bz) : -1} left="North, blocks aurora" right="South, feeds aurora" />
      {locked ? (
        <div className="flex flex-wrap items-center justify-between gap-x-3 border-t border-line pt-2 text-[15px]">
          Last 12 hours <PassLink />
        </div>
      ) : (
        <BzTrendChart />
      )}
    </Card>
  );
}

export default BzWidget;
