import React, { useMemo } from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, ReferenceLine } from 'recharts';
import { useHistory } from '../../hooks/useHistory';
import { fmt, formatClockTime } from './format';

const WINDOW_MS = 12 * 60 * 60 * 1000;

// Mirrors HistoricalPage.jsx's normalizeRow: pull whichever field name is actually there.
// `time` becomes epoch ms so the axis is spaced by elapsed time, not by row.
function normalizeRow(row) {
  const time = row.captured_at ?? row.generated_at ?? null;
  const bz = row.bz_gsm ?? row.bz ?? row.space_weather?.solar_wind?.bz ?? null;
  return { time: time ? new Date(time).getTime() : null, bz: bz == null ? null : Number(bz) };
}

export function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length || payload[0].value == null) return null;
  return (
    <div className="rounded-md border border-line bg-ground px-3 py-2 text-[13px]">
      <div className="text-mute">{formatClockTime(label)}</div>
      <div className="font-bold">Bz {fmt(payload[0].value, 1)} nT</div>
    </div>
  );
}

/**
 * Trailing 12h of Bz from `/api/history/range` (premium). There is no Bz forecast on purpose: its direction
 * isn't predictable beyond the 30-60 min the solar wind takes to reach Earth.
 */
function BzTrendChart() {
  const { from, to } = useMemo(() => {
    // Rounded to the minute so the desktop and mobile instances (both always mounted, see App.js) compute the
    // same range and useHistory can share one request.
    const now = new Date();
    now.setSeconds(0, 0);
    return { from: new Date(now.getTime() - WINDOW_MS).toISOString(), to: now.toISOString() };
  }, []);
  const { data, loading, error } = useHistory(from, to);
  const rows = useMemo(() => data.map(normalizeRow).filter((r) => r.time && r.bz != null), [data]);

  if (loading || error || rows.length === 0) {
    return (
      <p className="flex h-[132px] items-center justify-center text-sm text-mute">
        {loading ? 'Loading the last 12 hours...' : error ? "Couldn't load Bz history." : 'Not enough history yet.'}
      </p>
    );
  }

  return (
    <div>
      <div style={{ width: '100%', height: 110 }}>
        <ResponsiveContainer>
          <LineChart data={rows} margin={{ top: 4, right: 0, left: 0, bottom: 4 }}>
            <XAxis dataKey="time" type="number" domain={['dataMin', 'dataMax']} hide />
            <YAxis domain={[(min) => Math.min(-5, min), (max) => Math.max(5, max)]} hide />
            <ReferenceLine y={0} stroke="#aeb7c2" strokeDasharray="4 4" />
            <Tooltip content={<CustomTooltip />} />
            <Line type="monotone" dataKey="bz" stroke="#f0f1ec" strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="flex justify-between gap-2 text-[13px] text-mute">
        <span>{formatClockTime(rows[0].time)}</span>
        <span>North above the line, south below</span>
        <span>{formatClockTime(rows[rows.length - 1].time)}</span>
      </div>
    </div>
  );
}

export default BzTrendChart;
