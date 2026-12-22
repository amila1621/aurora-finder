import React, { useMemo } from 'react';
import { ArrowLeft } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { useHistory } from '../../hooks/useHistory';
import Gated from '../ui/Gated';
import { Card } from '../ui/Card';
import { formatClockTime, formatDayTime } from '../ui/format';

const DAY_MS = 24 * 60 * 60 * 1000;
const AXIS = { fill: '#aeb7c2', fontSize: 13 };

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

/** One measure over the last day. Score and Kp get a chart each, because their scales differ (0-100 and 0-9). */
function DayChart({ rows, dataKey, name, domain, ticks }) {
  return (
    <figure>
      <figcaption className="mb-2 text-[15px] font-semibold">{name}</figcaption>
      <div style={{ width: '100%', height: 200 }}>
        <ResponsiveContainer>
          <LineChart data={rows} margin={{ top: 6, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid stroke="#2e3845" vertical={false} />
            <XAxis dataKey="ms" type="number" domain={['dataMin', 'dataMax']} tickFormatter={(t) => formatClockTime(t)} tick={AXIS} axisLine={{ stroke: '#2e3845' }} tickLine={false} minTickGap={40} />
            <YAxis domain={domain} ticks={ticks} tick={AXIS} axisLine={false} tickLine={false} width={34} />
            <Tooltip
              contentStyle={{ background: '#11161d', border: '1px solid #2e3845', borderRadius: 6, fontSize: 13 }}
              itemStyle={{ color: '#f0f1ec' }}
              labelFormatter={(t) => formatDayTime(t)}
            />
            <Line type="monotone" dataKey={dataKey} name={name} stroke="#f0f1ec" strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

function HistoricalPage({ tier, onBack }) {
  const locked = tier !== 'premium';
  const { from, to } = useMemo(() => {
    const now = new Date();
    return { from: new Date(now.getTime() - DAY_MS).toISOString(), to: now.toISOString() };
  }, []);

  const { data, loading, error } = useHistory(from, to, !locked);
  const rows = useMemo(
    () => data.map(normalizeRow).filter((r) => r.time).map((r) => ({ ...r, ms: new Date(r.time).getTime() })),
    [data]
  );

  return (
    <div className="mx-auto max-w-[1440px] p-3 md:px-8">
      {onBack && (
        <button type="button" onClick={onBack} className="link mb-2 inline-flex min-h-[44px] items-center gap-1.5">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back to tonight
        </button>
      )}
      <Card title="The last 24 hours" sub="Measured in Rovaniemi, Finnish time.">
        <Gated locked={locked} description="See how the score and solar activity moved over the last 24 hours.">
          {locked ? (
            <div className="h-64 rounded-md bg-off/40" />
          ) : rows.length === 0 ? (
            <p className="flex h-64 items-center justify-center text-sm text-mute">
              {loading ? 'Loading the last 24 hours...' : error ? `Couldn't load history. ${error}` : 'No history yet.'}
            </p>
          ) : (
            <div className="grid gap-6 lg:grid-cols-2">
              <DayChart rows={rows} dataKey="score" name="Aurora score" domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} />
              <DayChart rows={rows} dataKey="kp" name="Solar activity (Kp)" domain={[0, 9]} ticks={[0, 3, 6, 9]} />
            </div>
          )}
        </Gated>
      </Card>
    </div>
  );
}

export default HistoricalPage;
