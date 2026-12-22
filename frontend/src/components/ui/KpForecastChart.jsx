import React from 'react';
import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';
import { Card } from './Card';
import { TONE_BG, TONE_TEXT, kpTone } from '../../utils/conditions';
import { forecastSummary, upcomingSlots } from '../../utils/kpForecast';
import { LOWEST_PASS_PRICE } from '../../config/passes';
import { fmt, timeZoneFor, timeZoneLabel } from './format';

const PLOT_HEIGHT = 230;
// Decoration for the locked card. Fixed on purpose: it must never hint at the real forecast.
const PLACEHOLDER = [62, 75, 69, 82, 72, 60, 78, 87, 75, 90, 81, 70, 84, 66, 75, 79, 69, 85, 75];

function LockedForecast() {
  return (
    <Card title="Which night looks best?" sub="Forecast solar activity every three hours, for the next three nights.">
      <div className="relative flex min-h-[250px] flex-1 items-center justify-center">
        <div className="absolute inset-0 flex items-end gap-1.5" aria-hidden="true">
          {PLACEHOLDER.map((height, i) => (
            <span key={i} className={`flex-1 rounded-t-sm bg-off/50 ${i > 8 ? 'hidden sm:block' : ''}`} style={{ height: `${height}%` }} />
          ))}
        </div>
        <div className="relative max-w-[340px] rounded-[10px] border border-line bg-ground p-5 text-center">
          <p className="mb-3.5">
            See the best hours tonight and the best night to go out. From {LOWEST_PASS_PRICE} for 24 hours.
          </p>
          <Link to="/pricing" className="btn">
            <Lock className="h-4 w-4" aria-hidden="true" /> Get a pass
          </Link>
        </div>
      </div>
    </Card>
  );
}

/** `snapshot.space_weather.kp_forecast` as one bar per 3-hour slot, from now on. Premium only. */
function KpForecastChart({ forecast, location, locked = false }) {
  if (locked) return <LockedForecast />;

  const timeZone = timeZoneFor(location);
  const slots = upcomingSlots(forecast, timeZone);
  if (!slots.length) {
    return (
      <Card title="Solar activity forecast">
        <p className="py-8 text-center text-sm text-mute">The forecast has not arrived yet.</p>
      </Card>
    );
  }

  const top = Math.max(5, ...slots.map((s) => s.kp));
  const days = [];
  slots.forEach((s) => {
    const last = days[days.length - 1];
    if (last?.key === s.dayKey) last.count += 1;
    else days.push({ key: s.dayKey, name: s.day, count: 1 });
  });

  return (
    <Card
      title={forecastSummary(slots, timeZone).title}
      sub={`Forecast solar activity (Kp) every three hours, ${timeZoneLabel(timeZone)}. Cloud is not included.`}
    >
      <div className="relative mt-auto overflow-x-auto" tabIndex={0} role="group" aria-label="Kp forecast, scrolls sideways on small screens">
        <div style={{ minWidth: slots.length * 36 }}>
          <ol className="flex items-end gap-1.5">
            {slots.map((s) => {
              const tone = kpTone(s.kp);
              return (
                <li key={s.start} className="flex min-w-0 flex-1 flex-col items-center gap-1.5 text-[13px]">
                  <span className="sr-only">{s.day}</span>
                  <span className={`font-semibold ${tone === 'poor' ? 'text-mute' : TONE_TEXT[tone]}`}>{fmt(s.kp, 1)}</span>
                  <span
                    className={`w-full rounded-t-sm ${tone === 'poor' ? 'bg-off' : TONE_BG[tone]}`}
                    style={{ height: Math.max(2, (s.kp / top) * PLOT_HEIGHT) }}
                    aria-hidden="true"
                  />
                  <span className="text-mute">{s.time.slice(0, 2)}</span>
                </li>
              );
            })}
          </ol>
          <div className="mt-2 flex gap-1.5" aria-hidden="true">
            {days.map((d) => (
              <span key={d.key} className="min-w-0 border-t border-line pt-2 text-sm font-semibold" style={{ flex: `${d.count} 1 0` }}>
                {d.count > 2 ? d.name : d.name.slice(0, 3)}
              </span>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

export default KpForecastChart;
