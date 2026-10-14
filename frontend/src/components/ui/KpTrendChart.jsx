import React, { useMemo } from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, ReferenceLine, CartesianGrid } from 'recharts';
import { Activity, Loader2, AlertCircle } from 'lucide-react';
import { useHistory } from '../../hooks/useHistory';
import { fmt } from './format';

const WINDOW_MS = 12 * 60 * 60 * 1000;

// `kp_index` is the real flattened column (see backend/app/modules/history/models.py);
// the other two are defensive fallbacks, same pattern as BzTrendChart's normalizeRow.
function normalizeRow(row) {
  const time = row.captured_at ?? row.generated_at ?? null;
  const kp = row.kp_index ?? row.kp ?? row.space_weather?.kp?.value ?? null;
  return { time: time ? new Date(time).getTime() : null, kp };
}

export function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length || payload[0].value == null) return null;
  return (
    <div className="bg-slate-900/95 border border-cyan-500/45 rounded-lg px-3 py-2 text-xs">
      <div className="text-gray-300">{new Date(label).toLocaleString([], { hour: '2-digit', minute: '2-digit' })}</div>
      <div className="text-cyan-300 font-bold">Kp {fmt(payload[0].value, 1)}</div>
    </div>
  );
}

/**
 * Trailing 12h of Kp from persisted history (`/api/history/range`, same premium-gated
 * endpoint BzTrendChart/HistoricalPage use) — the forward-looking view is KpForecastChart;
 * this is where it's actually been. `from`/`to` use the same minute-rounded window as
 * BzTrendChart so a sibling instance in the same card shares one fetch via useHistory's dedup.
 *
 * `embedded`: skips its own card chrome when nested inside another card (see BzTrendChart).
 */
function KpTrendChart({ locked, embedded = false }) {
  const { from, to } = useMemo(() => {
    const now = new Date();
    now.setSeconds(0, 0);
    return { from: new Date(now.getTime() - WINDOW_MS).toISOString(), to: now.toISOString() };
  }, []);
  const { data, loading, error } = useHistory(from, to, !locked);
  const rows = useMemo(() => data.map(normalizeRow).filter((r) => r.time && r.kp != null), [data]);

  return (
    <div className={embedded ? '' : 'bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-cyan-500/45 h-full'}>
      <div className="flex items-center gap-2 mb-2">
        <Activity className="w-4 h-4 text-cyan-300" />
        <h3 className="text-sm font-bold text-white">Kp Trend</h3>
        <span className="text-[10px] text-gray-400">Last 12h</span>
      </div>

      {loading && (
        <div className="h-[140px] flex items-center justify-center text-gray-300">
          <Loader2 className="w-5 h-5 animate-spin text-cyan-400" />
        </div>
      )}

      {!loading && error && (
        <div className="h-[140px] flex flex-col items-center justify-center gap-1 text-center">
          <AlertCircle className="w-5 h-5 text-red-400" />
          <p className="text-xs text-red-300">Couldn't load Kp history.</p>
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
                <linearGradient id="kpTrendFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.6} />
                  <stop offset="100%" stopColor="#22d3ee" stopOpacity={0.05} />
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
              <YAxis domain={[0, 9]} ticks={[0, 3, 5, 7, 9]} tick={{ fill: '#cbd5e1', fontSize: 10 }} axisLine={false} tickLine={false} width={28} />
              <ReferenceLine y={5} stroke="#f87171" strokeDasharray="4 4" />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="kp" stroke="#22d3ee" strokeWidth={2} fill="url(#kpTrendFill)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

export default KpTrendChart;
