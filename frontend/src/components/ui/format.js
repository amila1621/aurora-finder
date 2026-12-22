// Small, pure display-formatting helpers shared across widgets. They format values that already arrive computed
// from the backend; nothing here derives a new metric. Words and colours for conditions are in utils/conditions.js.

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
// browser's own zone is the local one. The box matches `_local_timezone` in the backend's
// astronomy/magnetic.py.
export function timeZoneFor(location) {
  const { lat, lon } = location || {};
  if (lat == null || lon == null) return FINNISH_TIME;
  return lat > 59.5 && lat < 70.2 && lon > 19 && lon < 31.7 ? FINNISH_TIME : Intl.DateTimeFormat().resolvedOptions().timeZone;
}

export function timeZoneLabel(timeZone) {
  return timeZone === FINNISH_TIME ? 'Finnish time' : 'your local time';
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

export function windDirectionLabel(deg) {
  if (deg === null || deg === undefined) return '--';
  const directions = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'];
  return directions[Math.round(deg / 22.5) % 16];
}
