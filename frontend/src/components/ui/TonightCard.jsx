import React from 'react';
import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';
import { tonightOutlook, verdict } from '../../utils/conditions';
import { forecastTitle, upcomingSlots } from '../../utils/kpForecast';
import { fmt, formatClockTime, timeZoneFor } from './format';

const PLOT_HEIGHT = 130;
// Fixed on purpose: must never hint at the real forecast.
const PLACEHOLDER = [62, 75, 69, 82, 72, 60, 78, 87, 75, 90, 81, 70, 84, 66, 75, 79, 69, 85, 75];

// Same bands as KpGaugeWidget, so a bar and the gauge below it always agree.
function band(kp) {
  if (kp >= 7) return { bg: 'bg-red-400', text: 'text-red-400' };
  if (kp >= 5) return { bg: 'bg-orange-400', text: 'text-orange-400' };
  if (kp >= 3) return { bg: 'bg-yellow-400', text: 'text-yellow-400' };
  return { bg: 'bg-cyan-400/70', text: 'text-cyan-400' };
}

function Bars({ slots }) {
  const top = Math.max(5, ...slots.map((s) => s.kp));
  const days = [];
  slots.forEach((s) => {
    const last = days[days.length - 1];
    if (last?.key === s.dayKey) last.count += 1;
    else days.push({ key: s.dayKey, name: s.day, count: 1 });
  });
  return (
    <div className="overflow-x-auto" tabIndex={0} role="group" aria-label="Kp forecast, scrolls sideways on small screens">
      <div style={{ minWidth: slots.length * 24 }}>
        <ol className="flex items-end gap-1">
          {slots.map((s) => (
            <li key={s.start} className="relative flex min-w-0 flex-1 flex-col items-center gap-1 text-[11px]">
              <span className="sr-only">{s.day}</span>
              <span className={`font-semibold ${band(s.kp).text}`}>{fmt(s.kp, 1)}</span>
              <span className={`w-full rounded-t-sm ${band(s.kp).bg}`} style={{ height: Math.max(2, (s.kp / top) * PLOT_HEIGHT) }} aria-hidden="true" />
              <span className="text-gray-400">{s.time.slice(0, 2)}</span>
            </li>
          ))}
        </ol>
        <div className="mt-1 flex gap-1" aria-hidden="true">
          {days.map((d) => (
            <span key={d.key} className="min-w-0 border-t border-slate-600 pt-1 text-xs font-semibold text-gray-200" style={{ flex: `${d.count} 1 0` }}>
              {d.count > 2 ? d.name : d.name.slice(0, 3)}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

function LockedBars() {
  return (
    <div className="relative flex h-[178px] items-center justify-center">
      <div className="absolute inset-0 flex items-end gap-1" aria-hidden="true">
        {PLACEHOLDER.map((h, i) => (
          <span key={i} className="flex-1 rounded-t-sm bg-slate-700/60" style={{ height: `${h}%` }} />
        ))}
      </div>
      <Link to="/pricing" className="relative flex max-w-xs flex-col items-center gap-1.5 rounded-xl border border-purple-500/40 bg-slate-900/95 px-5 py-4 text-center">
        <Lock className="h-5 w-5 text-purple-300" />
        <span className="text-xs font-semibold text-white">Which night looks best?</span>
        <span className="text-[11px] leading-snug text-gray-300">See the Kp forecast every three hours for the next three nights.</span>
        <span className="text-[11px] text-purple-300 underline">Get a pass</span>
      </Link>
    </div>
  );
}

/** The line under the headline before dark: the reason or the forecast numbers, or for free viewers what a pass adds. */
function OutlookText({ outlook, viewing, timeZone, locked }) {
  if (outlook.reason) return outlook.reason;
  if (locked) {
    return (
      <Link to="/pricing" className="inline-flex items-center gap-1.5 text-purple-300 underline hover:text-purple-200">
        <Lock className="h-4 w-4 flex-shrink-0" aria-hidden="true" />
        See the expected Kp, cloud and best hours
      </Link>
    );
  }
  // For a moment after premium starts, the trimmed snapshot is still on screen.
  if (!outlook.details) return 'The details are on their way.';
  return (
    <>
      {outlook.details}
      {viewing?.start && viewing?.end && (
        <> Best hours: <strong className="whitespace-nowrap text-white">{formatClockTime(viewing.start, timeZone)} to {formatClockTime(viewing.end, timeZone)}</strong>.</>
      )}
    </>
  );
}

/**
 * Go out or stay in, why, and the Kp forecast as one bar per 3-hour slot. The headline is free; the bars and
 * their title come from the paid forecast, so free viewers get a locked placeholder instead. Before dark the
 * headline is tonight's outlook, whose numbers are paid too.
 */
export default function TonightCard({ snapshot, tier }) {
  const locked = tier !== 'premium';
  const timeZone = timeZoneFor(snapshot?.location);
  const outlook = tonightOutlook(snapshot);
  const live = verdict(snapshot);
  const slots = locked ? [] : upcomingSlots(snapshot?.space_weather?.kp_forecast, timeZone);
  const title = forecastTitle(slots, timeZone);

  return (
    <section className="grid items-center gap-x-8 gap-y-5 rounded-xl border border-purple-500/45 bg-slate-800/70 p-4 backdrop-blur-sm md:p-6 lg:grid-cols-12">
      <div className="min-w-0 lg:col-span-5">
        {outlook && <p className="mb-2 text-sm font-semibold text-purple-300">Forecast for tonight</p>}
        <h1 className="text-[clamp(2.5rem,4.6vw,4.5rem)] font-extrabold leading-none tracking-tight text-white">{(outlook ?? live).headline}</h1>
        <p className="mt-3 max-w-[34em] text-base leading-snug text-gray-300 xl:text-lg">
          {outlook ? (
            <OutlookText outlook={outlook} viewing={snapshot?.astronomy?.optimal_viewing_window} timeZone={timeZone} locked={locked} />
          ) : (
            live.sentence
          )}
        </p>
      </div>
      <div className="min-w-0 lg:col-span-7">
        {!locked && <h2 className="text-sm font-bold text-white md:text-base">{title}</h2>}
        {!locked && (
          <p className="mb-3 text-xs text-gray-400">
            Forecast Kp every three hours, {timeZone ? 'Finnish time' : 'your local time'}. Cloud is not included.
          </p>
        )}
        {locked ? <LockedBars /> : slots.length ? <Bars slots={slots} /> : <p className="text-sm text-gray-400">The forecast has not arrived yet.</p>}
      </div>
    </section>
  );
}
