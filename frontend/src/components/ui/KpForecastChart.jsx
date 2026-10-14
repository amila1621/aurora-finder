import React from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, ReferenceLine, CartesianGrid } from 'recharts';
import { TrendingUp, Clock, Moon, Sparkles } from 'lucide-react';
import { fmt, formatClockTime } from './format';

export function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-slate-900/95 border border-purple-500/45 rounded-lg px-3 py-2 text-xs">
      <div className="text-gray-300">{new Date(label).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' })}</div>
      <div className="text-purple-300 font-bold">Kp {fmt(payload[0].value, 1)}</div>
    </div>
  );
}

/**
 * Renders `snapshot.space_weather.kp_forecast` — a 3-day point series from the backend — plus
 * two forward-looking astronomy stats (magnetic midnight, optimal viewing window). All three
 * are premium-only data (the whole widget sits behind `<Gated>` in DesktopDashboard), so they're
 * grouped here as one "tonight's forecast" story rather than split across separate cards.
 */
function KpForecastChart({ forecast = [], magneticMidnight, viewingWindow }) {
  const hasData = forecast.length > 0;

  return (
    <div className="relative bg-gradient-to-br from-purple-950/60 via-slate-900/75 to-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-purple-400/40 shadow-[0_0_24px_-8px_rgba(168,85,247,0.35)] h-full">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-purple-300" />
          <h3 className="text-sm md:text-base font-bold text-white">Kp Forecast</h3>
        </div>
        <span className="flex items-center gap-1 text-[10px] font-bold uppercase tracking-wide text-amber-300 bg-amber-400/10 border border-amber-400/30 rounded-full px-2 py-0.5">
          <Sparkles className="w-3 h-3" /> Premium
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 mb-4">
        <div className="flex items-center gap-2 bg-gradient-to-br from-purple-500/20 to-slate-800/40 border border-purple-400/30 rounded-lg px-3 py-2 min-w-0">
          <Clock className="w-4 h-4 text-purple-300 flex-shrink-0" />
          <div className="min-w-0">
            <div className="text-[9px] font-semibold text-purple-200/80 uppercase tracking-wide">Mag. midnight</div>
            <div className="text-sm font-bold text-white truncate">{formatClockTime(magneticMidnight)}</div>
          </div>
        </div>
        <div className="flex items-center gap-2 bg-gradient-to-br from-amber-500/20 to-slate-800/40 border border-amber-400/30 rounded-lg px-3 py-2 min-w-0">
          <Moon className="w-4 h-4 text-amber-300 flex-shrink-0" />
          <div className="min-w-0">
            <div className="text-[9px] font-semibold text-amber-200/80 uppercase tracking-wide">Viewing window</div>
            <div className="text-sm font-bold text-amber-200 truncate">
              {formatClockTime(viewingWindow?.start)}&ndash;{formatClockTime(viewingWindow?.end)}
            </div>
          </div>
        </div>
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
