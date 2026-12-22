import React, { useMemo } from 'react';
import { History, AlertCircle, Inbox, Loader2 } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts';
import { useHistory } from '../../hooks/useHistory';
import Gated from '../ui/Gated';
import { formatClockTime, formatDayTime } from '../ui/format';

const DAY_MS = 24 * 60 * 60 * 1000;

// The `/api/history/range` shape isn't finalized yet — defensively pull the
// fields we need whether the backend sends flattened columns or the raw
// nested DashboardSnapshot per row (see docs/AGENT_CONTRACTS.md §3).
export function normalizeRow(row) {
  const time = row.captured_at ?? row.generated_at ?? row.time_tag ?? null;
  const kp = row.kp_index ?? row.kp ?? row.kp_value ?? row.space_weather?.kp?.value ?? null;
  const score = row.aurora_score ?? row.score ?? row.aurora?.score ?? null;
  const cloudCover = row.cloud_cover_pct ?? row.weather?.cloud_cover_pct ?? null;
  return { time, kp, score, cloudCover };
}

function HistoricalPage({ tier }) {
  const locked = tier !== 'premium';
  const { from, to } = useMemo(() => {
    const now = new Date();
    return { from: new Date(now.getTime() - DAY_MS).toISOString(), to: now.toISOString() };
  }, []);

  const { data, loading, error } = useHistory(from, to, !locked);
  const rows = useMemo(() => data.map(normalizeRow).filter((r) => r.time), [data]);

  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center gap-3 mb-2">
        <History className="w-7 h-7 text-indigo-400" />
        <h2 className="text-2xl font-bold">Historical Data</h2>
        <span className="text-xs text-gray-400">Last 24 hours</span>
      </div>

      <Gated locked={locked} label="Historical charts">
        <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 md:p-6 border border-indigo-500/45">
          {loading && (
            <div className="h-72 flex flex-col items-center justify-center gap-3 text-gray-300">
              <Loader2 className="w-8 h-8 animate-spin text-indigo-400" />
              <span className="text-sm">Loading historical data...</span>
            </div>
          )}

          {!loading && error && (
            <div className="h-72 flex flex-col items-center justify-center gap-3 text-center">
              <AlertCircle className="w-8 h-8 text-red-400" />
              <p className="text-sm text-red-300">Couldn't load history.</p>
              <p className="text-xs text-gray-400">{error}</p>
            </div>
          )}

          {!loading && !error && rows.length === 0 && (
            <div className="h-72 flex flex-col items-center justify-center gap-3 text-center">
              <Inbox className="w-8 h-8 text-gray-500" />
              <p className="text-sm text-gray-300">No historical data yet.</p>
              <p className="text-xs text-gray-500">History starts accumulating once the backend scheduler is recording snapshots.</p>
            </div>
          )}

          {!loading && !error && rows.length > 0 && (
            <div style={{ width: '100%', height: 320 }}>
              <ResponsiveContainer>
                <LineChart data={rows} margin={{ top: 8, right: 0, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#475569" vertical={false} />
                  <XAxis
                    dataKey="time"
                    tickFormatter={(t) => formatClockTime(t)}
                    tick={{ fill: '#cbd5e1', fontSize: 10 }}
                    axisLine={{ stroke: '#475569' }}
                    tickLine={false}
                  />
                  <YAxis yAxisId="score" domain={[0, 100]} tick={{ fill: '#4ade80', fontSize: 10 }} axisLine={false} tickLine={false} width={40} />
                  {/* Kp runs 0-9, so on the score's axis it would be a flat line at the bottom. */}
                  <YAxis yAxisId="kp" orientation="right" domain={[0, 9]} ticks={[0, 3, 6, 9]} tick={{ fill: '#c4b5fd', fontSize: 10 }} axisLine={false} tickLine={false} width={24} />
                  <Tooltip
                    contentStyle={{ background: 'rgba(15,23,42,0.97)', border: '1px solid #818cf8', borderRadius: 8, fontSize: 12 }}
                    labelFormatter={(t) => formatDayTime(t)}
                  />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Line type="monotone" yAxisId="kp" dataKey="kp" name="Kp index (right axis)" stroke="#c4b5fd" strokeWidth={2.5} dot={false} />
                  <Line type="monotone" yAxisId="score" dataKey="score" name="Aurora score" stroke="#4ade80" strokeWidth={2.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </Gated>
    </div>
  );
}

export default HistoricalPage;
