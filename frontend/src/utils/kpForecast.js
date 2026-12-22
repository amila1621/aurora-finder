import { formatClockTime } from '../components/ui/format';

const HOUR_MS = 60 * 60 * 1000;
export const SLOT_HOURS = 3;

// NOAA's forecast times are UTC but don't say so.
const toMs = (value) => new Date(/(Z|[+-]\d{2}:?\d{2})$/.test(value) ? value : `${value}Z`).getTime();
const weekday = (ms, timeZone) => new Date(ms).toLocaleDateString('en-GB', { weekday: 'long', timeZone });
const dateKey = (ms, timeZone) => new Date(ms).toLocaleDateString('en-CA', { timeZone });

/** The 3-hour slots from the current one onwards. */
export function upcomingSlots(forecast, timeZone, now = Date.now()) {
  return (forecast ?? [])
    .map(({ time_tag: tag, kp }) => ({ start: toMs(tag), kp: Number(kp) }))
    .filter((s) => Number.isFinite(s.start) && Number.isFinite(s.kp) && s.start + SLOT_HOURS * HOUR_MS > now)
    .map((s) => ({
      ...s,
      time: formatClockTime(new Date(s.start).toISOString(), timeZone),
      day: weekday(s.start, timeZone),
      dayKey: dateKey(s.start, timeZone),
    }));
}

/** The strongest slot of each night (17:00 to 08:00), first night first. A night is named after its evening. */
export function nights(slots, timeZone) {
  const byNight = new Map();
  slots.forEach((slot) => {
    const hour = Number(slot.time.slice(0, 2));
    if (hour >= 8 && hour < 17) return;
    const evening = slot.start - 12 * HOUR_MS;
    const key = dateKey(evening, timeZone);
    const best = byNight.get(key);
    if (!best || slot.kp > best.kp) byNight.set(key, { ...slot, key, name: weekday(evening, timeZone) });
  });
  return [...byNight.values()];
}

/**
 * One line on when solar activity is best. `better` is set when a later night clearly beats the first one,
 * so the hero can point to it. It is about solar activity only: the forecast knows nothing about cloud.
 */
export function forecastSummary(slots, timeZone, now = Date.now()) {
  const list = nights(slots, timeZone);
  if (!list.length) return { title: 'Solar activity forecast', better: null };

  const best = list.reduce((a, b) => (b.kp > a.kp ? b : a));
  if (best.kp < 3) return { title: 'Quiet nights ahead', better: null };

  const first = list[0];
  if (best !== first && best.kp - first.kp >= 0.7) {
    const better = `Activity picks up on ${best.name} night`;
    return { title: better, better };
  }
  const end = formatClockTime(new Date(first.start + SLOT_HOURS * HOUR_MS).toISOString(), timeZone);
  // After midnight the night under way is still named after yesterday's evening.
  const isTonight = first.key === dateKey(now, timeZone) || first.key === dateKey(now - 12 * HOUR_MS, timeZone);
  return { title: `${isTonight ? 'Tonight' : `${first.name} night`} peaks from ${first.time} to ${end}`, better: null };
}
