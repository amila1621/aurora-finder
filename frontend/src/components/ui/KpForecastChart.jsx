import React from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, ReferenceLine, CartesianGrid } from 'recharts';
import { TrendingUp } from 'lucide-react';

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-slate-900/95 border border-purple-500/45 rounded-lg px-3 py-2 text-xs">
      <div className="text-gray-300">{new Date(label).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' })}</div>
      <div className="text-purple-300 font-bold">Kp {payload[0].value.toFixed(1)}</div>
    </div>
  );
}

/** Renders `snapshot.space_weather.kp_forecast` — a 3-day point series from the backend. */
function KpForecastChart({ forecast = [] }) {
  const hasData = forecast.length > 0;

  return (
    <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-purple-500/45 h-full">
      <div className="flex items-center gap-2 mb-3">
        <TrendingUp className="w-5 h-5 text-purple-400" />
        <h3 className="text-sm md:text-base font-bold text-white">Kp Forecast</h3>
      </div>

      {hasData ? (
        <div style={{ width: '100%', height: 180 }}>
          <ResponsiveContainer>
            <AreaChart data={forecast} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="kpForecastFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#c4b5fd" stopOpacity={0.7} />
                  <stop offset="100%" stopColor="#c4b5fd" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#475569" vertical={false} />
              <XAxis
                dataKey="time_tag"
                tickFormatter={(t) => new Date(t).toLocaleTimeString([], { hour: '2-digit' })}
                tick={{ fill: '#cbd5e1', fontSize: 10 }}
                axisLine={{ stroke: '#475569' }}
                tickLine={false}
              />
              <YAxis domain={[0, 9]} tick={{ fill: '#cbd5e1', fontSize: 10 }} axisLine={false} tickLine={false} width={24} />
              <ReferenceLine y={5} stroke="#fb923c" strokeDasharray="4 4" strokeOpacity={0.7} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="kp" stroke="#c4b5fd" strokeWidth={2.5} fill="url(#kpForecastFill)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="h-[180px] flex items-center justify-center text-xs text-gray-400">
          No forecast data available
        </div>
      )}
    </div>
  );
}

export default KpForecastChart;
