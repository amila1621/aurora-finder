import React, { useMemo } from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, ReferenceLine, CartesianGrid } from 'recharts';
import { TrendingUp, Loader2, AlertCircle } from 'lucide-react';
import { useHistory } from '../../hooks/useHistory';
import { fmt } from './format';

const WINDOW_MS = 12 * 60 * 60 * 1000;

// Mirrors HistoricalPage.jsx's normalizeRow — the /api/history/range row shape isn't
// finalized yet, so pull whichever field name is actually there.
// `time` is converted to epoch ms (not kept as an ISO string) so XAxis below can use a
// numeric scale — ticks are then spaced by actual elapsed time instead of by array index.
function normalizeRow(row) {
  const time = row.captured_at ?? row.generated_at ?? null;
  const bz = row.bz_gsm ?? row.bz ?? row.space_weather?.solar_wind?.bz ?? null;
  return { time: time ? new Date(time).getTime() : null, bz };
}

export function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length || payload[0].value == null) return null;
  return (
    <div className="bg-slate-900/95 border border-indigo-500/45 rounded-lg px-3 py-2 text-xs">
      <div className="text-gray-300">{new Date(label).toLocaleString([], { hour: '2-digit', minute: '2-digit' })}</div>
      <div className="text-indigo-300 font-bold">Bz {fmt(payload[0].value, 1)} nT</div>
    </div>
  );
}

/**
 * Trailing 12h of Bz (nT) from persisted history (`/api/history/range`, same premium-gated
 * endpoint HistoricalPage uses). There's no Bz *forecast* here on purpose — unlike Kp, the
 * interplanetary field's orientation isn't predictable beyond the ~30-60 min it takes the
 * solar wind to travel from the L1 satellites to Earth, so this only ever looks backward.
 *
 * `embedded` (desktop): skips its own card chrome — it sits inside DesktopDashboard's merged
 * Kp/Bz card instead. Mobile (HomePage) renders it as its own card, same as BzWidget.
 */
function BzTrendChart({ locked, embedded = false }) {
  const { from, to } = useMemo(() => {
    // Rounded to the minute (irrelevant for a 12h chart) so the desktop and mobile
    // instances — both always mounted, see App.js — compute an identical range and
    // useHistory's dedup can actually match them instead of racing two fetches.
    const now = new Date();
    now.setSeconds(0, 0);
    return { from: new Date(now.getTime() - WINDOW_MS).toISOString(), to: now.toISOString() };
  }, []);
  const { data, loading, error } = useHistory(from, to, !locked);
  const rows = useMemo(() => data.map(normalizeRow).filter((r) => r.time && r.bz != null), [data]);

  return (
    <div className={embedded ? '' : 'bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-indigo-500/45 h-full'}>
      <div className="flex items-center gap-2 mb-2">
        <TrendingUp className="w-4 h-4 text-indigo-300" />
        <h3 className="text-sm font-bold text-white">Bz Trend</h3>
        <span className="text-[10px] text-gray-400">Last 12h</span>
      </div>

      {loading && (
        <div className="h-[140px] flex items-center justify-center text-gray-300">
          <Loader2 className="w-5 h-5 animate-spin text-indigo-400" />
        </div>
      )}

      {!loading && error && (
        <div className="h-[140px] flex flex-col items-center justify-center gap-1 text-center">
          <AlertCircle className="w-5 h-5 text-red-400" />
          <p className="text-xs text-red-300">Couldn't load Bz history.</p>
        </div>
      )}

      {!loading && !error && rows.length === 0 && (
        <div className="h-[140px] flex items-center justify-center text-xs text-gray-400 text-center px-4">
          Not enough history yet.
        </div>
      )}

      {!loading && !error && rows.length > 0 && (
        <div style={{ width: '100%', height: 140 }}>
          <ResponsiveContainer>
            <AreaChart data={rows} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="bzTrendFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#818cf8" stopOpacity={0.6} />
                  <stop offset="100%" stopColor="#818cf8" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#475569" vertical={false} />
              <XAxis
                dataKey="time"
                type="number"
                domain={['dataMin', 'dataMax']}
                tickFormatter={(t) => new Date(t).toLocaleTimeString([], { hour: '2-digit' })}
                tick={{ fill: '#cbd5e1', fontSize: 10 }}
                axisLine={{ stroke: '#475569' }}
                tickLine={false}
              />
              <YAxis tick={{ fill: '#cbd5e1', fontSize: 10 }} axisLine={false} tickLine={false} width={28} />
              <ReferenceLine y={0} stroke="#64748b" strokeDasharray="4 4" />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="bz" stroke="#818cf8" strokeWidth={2} fill="url(#bzTrendFill)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

export default BzTrendChart;
