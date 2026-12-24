import React from 'react';
import { Magnet, Navigation } from 'lucide-react';
import { fmt, formatClockTime } from './format';

// Left to right = worst to best, so the filled portion grows as conditions improve — a bar
// filling further right/left reads as "increasing" to most people, and here that increase
// should mean "better odds," not literally "more northward."
const BZ_BANDS = [
  { label: 'Unfavorable', color: '#EF4444' },
  { label: 'Weak', color: '#FB923C' },
  { label: 'Fair', color: '#FDE047' },
  { label: 'Good', color: '#86EFAC' },
  { label: 'Excellent', color: '#4ADE80' },
];

// Mirrors the southward-Bz tiers in backend/app/modules/aurora/scorer.py (score_base): <= -10
// is the scorer's top tier, <= -5 and <= 0 step down from there. Anything northward (> 0) scores
// zero either way; split into two shades here only so the bar doesn't jump straight to the
// reddest red the instant Bz crosses zero. Indices run worst (0) to best (4) to match BZ_BANDS.
function bzBandIndex(bz) {
  if (bz <= -10) return 4;
  if (bz <= -5) return 3;
  if (bz <= 0) return 2;
  if (bz <= 5) return 1;
  return 0;
}

const BZ_TEXT_COLORS = ['text-red-400', 'text-orange-400', 'text-yellow-400', 'text-green-300', 'text-green-400'];

// ACE/DSCOVR sit at the Sun-Earth L1 point, ~1.5M km upstream — this is a reading of solar
// wind that hasn't reached us yet, not a forecast. Deriving the actual transit time from
// today's speed (instead of quoting a fixed "30-60 min") is accurate and asked-for; genuinely
// forecasting Bz further out isn't — see BzTrendChart's docstring for why.
const L1_DISTANCE_KM = 1_500_000;

function formatEta(minutes) {
  const rounded = Math.round(minutes);
  if (rounded < 60) return `${rounded} min`;
  const hours = Math.floor(rounded / 60);
  const mins = rounded % 60;
  return mins === 0 ? `${hours}h` : `${hours}h ${mins}min`;
}

/**
 * Renders `snapshot.space_weather.solar_wind.bz` as a plain-language gauge, same visual
 * language as DarkSkyWidget's Bortle bar — Bz is the one space-weather number most visitors
 * have never heard of and have no intuition for, so the bar + verdict does the explaining.
 * `bz` is a 10-minute average; `latest` is the newest one-minute reading, for comparing with other sites.
 */
function BzWidget({ bz, latest, latestTime, windSpeedKms, embedded = false }) {
  const hasValue = bz !== null && bz !== undefined;
  const etaMinutes = windSpeedKms > 0 ? (L1_DISTANCE_KM / windSpeedKms) / 60 : null;

  if (!hasValue) {
    return embedded ? null : (
      <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-6 border border-indigo-500/45 animate-pulse h-full">
        <div className="h-5 w-36 bg-white/5 rounded mb-4" />
        <div className="h-20 bg-white/5 rounded-lg" />
      </div>
    );
  }

  const index = bzBandIndex(bz);
  const band = BZ_BANDS[index];
  const favorable = index >= 3;
  const marginal = index === 2;

  return (
    <div className={embedded ? '' : 'bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-indigo-500/45 h-full'}>
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2 min-w-0">
          <div className="p-1.5 bg-indigo-500/20 rounded-lg flex-shrink-0">
            <Magnet className="w-4 h-4 text-indigo-400" />
          </div>
          <h3 className="text-sm md:text-base font-bold text-white">Magnetic Field (Bz)</h3>
        </div>
      </div>

      <div className="flex items-baseline justify-between gap-3 mb-3">
        <div>
          <p className="text-xs text-gray-400">{bz <= 0 ? 'Pointing south' : 'Pointing north'}</p>
          {etaMinutes != null && (
            <p className="text-[10px] text-gray-500 mt-0.5">Reaching Earth in ~{formatEta(etaMinutes)}</p>
          )}
        </div>
        <div className="flex-shrink-0 text-right">
          <span
            className={`text-3xl font-bold leading-none ${BZ_TEXT_COLORS[index]}`}
            style={{ textShadow: `0 0 16px ${band.color}60` }}
          >
            {fmt(bz, 1)}
          </span>
          <span className="text-xs text-gray-500 ml-0.5">nT</span>
          <p className="text-[10px] text-gray-400 mt-1">10-min average</p>
          {latest != null && (
            <p className="text-[10px] text-gray-400">
              Latest {fmt(latest, 1)} nT at {formatClockTime(latestTime)}
            </p>
          )}
        </div>
      </div>

      <div className="flex gap-1 mb-1">
        {BZ_BANDS.map((b, i) => {
          const isCurrent = i === index;
          return (
            <div key={b.label} className="flex-1">
              <div
                className="w-full rounded-sm transition-all duration-500"
                style={{
                  height: isCurrent ? 12 : 7,
                  background: i <= index ? b.color : 'rgba(255,255,255,0.12)',
                  boxShadow: isCurrent ? `0 0 8px ${b.color}` : 'none',
                }}
              />
            </div>
          );
        })}
      </div>
      <div className="flex justify-between text-[10px] text-gray-500 mb-3">
        <span>Northward &mdash; worst</span>
        <span>Southward &mdash; best</span>
      </div>

      <p className="text-[11px] text-gray-500 mb-3">
        Southward Bz opens the door for solar wind to reach Earth's magnetic field and power the
        aurora &mdash; the more south, the better the odds. Northward Bz shuts that door.
      </p>

      <div
        className={`rounded-lg p-3 border ${
          favorable ? 'bg-green-500/20 border-green-500/45' : marginal ? 'bg-yellow-500/20 border-yellow-500/45' : 'bg-orange-500/20 border-orange-500/45'
        }`}
      >
        <div className="flex items-center gap-2 mb-1">
          <Navigation
            className={`w-3.5 h-3.5 flex-shrink-0 ${favorable ? 'text-green-400' : marginal ? 'text-yellow-400' : 'text-orange-400'}`}
          />
          <span
            className={`text-xs font-bold uppercase tracking-wider ${favorable ? 'text-green-400' : marginal ? 'text-yellow-400' : 'text-orange-400'}`}
          >
            {band.label} For Aurora
          </span>
        </div>
        <p className="text-[11px] text-gray-400">
          {favorable
            ? 'Conditions right now are helping the aurora along.'
            : marginal
              ? "Conditions right now are neutral — not helping, not hurting."
              : 'Conditions right now are working against the aurora.'}
        </p>
      </div>
    </div>
  );
}

export default BzWidget;
