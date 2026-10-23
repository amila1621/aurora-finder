// Pass start dates are Finnish calendar dates ('YYYY-MM-DD'), matching backend/app/modules/billing/pass_dates.py:
// today means "start now", a later date starts at 12:00 Finnish time, at most 12 months ahead.

const FINNISH_DATE = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Helsinki' });

export function todayInFinland(now = new Date()) {
  return FINNISH_DATE.format(now);
}

export function latestStartDate(today = todayInFinland()) {
  const [y, m, d] = today.split('-').map(Number);
  // 29 Feb with no leap day next year falls back to 28 Feb, like the backend.
  const day = m === 2 && d === 29 ? 28 : d;
  return `${y + 1}-${String(m).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
}

/** "12 Dec 2026, 12:00" in Finnish time — for a pass's starts_at/expires_at from the API. */
export function formatPassTime(iso) {
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Helsinki',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(iso));
}

/** The 'YYYY-MM-DD' Finnish date of an ISO timestamp — seeds the change-date picker. */
export function finnishDateOf(iso) {
  return FINNISH_DATE.format(new Date(iso));
}
