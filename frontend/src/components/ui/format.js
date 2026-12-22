// Small, pure display-formatting helpers shared across widgets. These format
// or color-categorize values that ALREADY arrived fully computed from the
// backend — nothing here derives a new metric (no scoring, no unit
// conversion). Threshold -> color bands are a presentation convention, the
// same way a badge picks a color for an already-known status.

export function fmt(value, digits = 1, suffix = '', fallback = '--') {
  if (value === null || value === undefined || Number.isNaN(value)) return fallback;
  return `${Number(value).toFixed(digits)}${suffix}`;
}

export function fmtInt(value, suffix = '', fallback = '--') {
  if (value === null || value === undefined || Number.isNaN(value)) return fallback;
  return `${Math.round(Number(value))}${suffix}`;
}

const FINNISH_TIME = 'Europe/Helsinki';

// Times are shown on the clock of the place on screen, not the viewer's: someone planning a trip from
// abroad needs Finnish time. A browser location outside Finland is where the viewer is, so there the
// browser's own zone (`undefined`) is the local one. The box matches `_local_timezone` in the backend's
// astronomy/magnetic.py.
export function timeZoneFor(location) {
  const { lat, lon } = location || {};
  if (lat == null || lon == null) return FINNISH_TIME;
  return lat > 59.5 && lat < 70.2 && lon > 19 && lon < 31.7 ? FINNISH_TIME : undefined;
}

// NOAA timestamps ("2026-12-15T00:00:00") are UTC but don't say so, and browsers read those as local.
function parseTime(value) {
  const naive = typeof value === 'string' && /T\d{2}:\d{2}/.test(value) && !/(Z|[+-]\d{2}:?\d{2})$/.test(value);
  return new Date(naive ? `${value}Z` : value);
}

export function formatClockTime(value, timeZone = FINNISH_TIME) {
  if (!value) return '--:--';
  // Already "HH:MM" local (e.g. astronomy.magnetic_midnight_local)
  if (/^\d{2}:\d{2}$/.test(value)) return value;
  const d = parseTime(value);
  if (Number.isNaN(d.getTime())) return '--:--';
  // Always 24h, to match the "HH:MM" values above and to stay short enough for the stat boxes.
  return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone });
}

/** Clock time with its day, e.g. "Tue 22 Dec, 21:30". */
export function formatDayTime(value, timeZone = FINNISH_TIME) {
  const d = parseTime(value);
  if (!value || Number.isNaN(d.getTime())) return '--';
  const day = d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone });
  return `${day.replace(',', '')}, ${formatClockTime(value, timeZone)}`;
}

export function formatRelativeUpdated(date) {
  if (!date) return 'never';
  const seconds = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  if (seconds < 5) return 'just now';
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ago`;
}

export function kpStatus(kp) {
  if (kp === null || kp === undefined) {
    return { level: 'Unknown', color: 'text-gray-300', bg: 'from-slate-700/30 to-slate-800/15', border: 'border-slate-500/40', dot: 'bg-gray-400' };
  }
  if (kp >= 7) return { level: 'Storm', color: 'text-red-400', bg: 'from-red-500/20 to-red-600/10', border: 'border-red-400/50', dot: 'bg-red-400' };
  if (kp >= 5) return { level: 'Strong', color: 'text-orange-400', bg: 'from-orange-500/20 to-orange-600/10', border: 'border-orange-400/50', dot: 'bg-orange-400' };
  if (kp >= 3) return { level: 'Moderate', color: 'text-yellow-400', bg: 'from-yellow-500/20 to-yellow-600/10', border: 'border-yellow-400/50', dot: 'bg-yellow-400' };
  return { level: 'Quiet', color: 'text-cyan-400', bg: 'from-cyan-500/20 to-cyan-600/10', border: 'border-cyan-400/50', dot: 'bg-cyan-400' };
}

export function scoreStatus(score) {
  if (score === null || score === undefined) {
    return { label: 'Unknown', color: 'text-gray-400', ring: 'stroke-gray-600' };
  }
  if (score >= 70) return { label: 'Excellent', color: 'text-green-400', ring: 'stroke-green-400' };
  if (score >= 45) return { label: 'Good', color: 'text-yellow-400', ring: 'stroke-yellow-400' };
  if (score >= 20) return { label: 'Low', color: 'text-orange-400', ring: 'stroke-orange-400' };
  return { label: 'Very Low', color: 'text-gray-400', ring: 'stroke-gray-500' };
}

export function xrayClassColor(xrayClass) {
  if (!xrayClass) return 'text-gray-400';
  const c = xrayClass.charAt(0).toUpperCase();
  if (c === 'X') return 'text-red-400';
  if (c === 'M') return 'text-orange-400';
  if (c === 'C') return 'text-yellow-400';
  return 'text-cyan-400';
}

export function trendIcon(trend) {
  if (trend === 'rising') return 'up';
  if (trend === 'falling') return 'down';
  return 'flat';
}

export function twilightColor(twilightType) {
  switch (twilightType) {
    case 'Daylight':
      return { color: 'text-yellow-300', bg: 'bg-yellow-500/20', border: 'border-yellow-500/45' };
    case 'Civil':
      return { color: 'text-orange-300', bg: 'bg-orange-500/20', border: 'border-orange-500/45' };
    case 'Nautical':
      return { color: 'text-blue-300', bg: 'bg-blue-500/20', border: 'border-blue-500/45' };
    case 'Astronomical Night':
    default:
      return { color: 'text-indigo-300', bg: 'bg-indigo-500/20', border: 'border-indigo-500/45' };
  }
}

const MOON_EMOJI = {
  'New Moon': '\u{1F311}',
  'Waxing Crescent': '\u{1F312}',
  'First Quarter': '\u{1F313}',
  'Waxing Gibbous': '\u{1F314}',
  'Full Moon': '\u{1F315}',
  'Waning Gibbous': '\u{1F316}',
  'Last Quarter': '\u{1F317}',
  'Waning Crescent': '\u{1F318}',
};

export function moonEmoji(phaseName) {
  return MOON_EMOJI[phaseName] || '\u{1F311}';
}

export function cloudStatus(clouds) {
  if (clouds === null || clouds === undefined) return { label: 'Unknown', color: 'text-gray-400' };
  if (clouds < 15) return { label: 'Crystal Clear', color: 'text-green-400' };
  if (clouds < 35) return { label: 'Mostly Clear', color: 'text-green-400' };
  if (clouds < 55) return { label: 'Partly Cloudy', color: 'text-yellow-400' };
  if (clouds < 75) return { label: 'Mostly Cloudy', color: 'text-orange-400' };
  return { label: 'Overcast', color: 'text-red-400' };
}

export function windDirectionLabel(deg) {
  if (deg === null || deg === undefined) return '--';
  const directions = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'];
  return directions[Math.round(deg / 22.5) % 16];
}
