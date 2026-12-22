// Turns a dashboard snapshot into the plain words and good/fair/poor tones the UI shows. Fixed rules only,
// so the page reads the same whether or not the AI is available, and nothing here changes a score.

export const TONE_TEXT = { good: 'text-good', fair: 'text-fair', poor: 'text-poor', none: 'text-ink' };
export const TONE_BG = { good: 'bg-good', fair: 'bg-fair', poor: 'bg-poor', none: 'bg-off' };
// For SVG and Leaflet, which need a real colour. Keep in sync with tailwind.config.js.
export const TONE_HEX = { good: '#62d392', fair: '#f2bd50', poor: '#f08470', none: '#3a4654' };

const missing = (value) => value === null || value === undefined || Number.isNaN(Number(value));

/** At this much cloud, a high score still means nothing to see. */
export const OVERCAST_PCT = 85;

export function scoreTone(score) {
  if (missing(score)) return 'none';
  if (score >= 45) return 'good';
  return score >= 20 ? 'fair' : 'poor';
}

export function scoreWord(score) {
  if (missing(score)) return 'not available';
  if (score >= 70) return 'excellent';
  if (score >= 45) return 'good';
  return score >= 20 ? 'low' : 'very low';
}

export function kpTone(kp) {
  if (missing(kp)) return 'none';
  if (kp >= 4) return 'good';
  return kp >= 3 ? 'fair' : 'poor';
}

export function kpWord(kp) {
  if (missing(kp)) return 'No reading';
  if (kp >= 7) return 'Storm';
  if (kp >= 5) return 'Strong';
  if (kp >= 4) return 'Active';
  if (kp >= 3) return 'Moderate';
  return kp >= 1 ? 'Low' : 'Very low';
}

export function cloudTone(cloud) {
  if (missing(cloud)) return 'none';
  if (cloud < 35) return 'good';
  return cloud < 75 ? 'fair' : 'poor';
}

export function cloudWord(cloud) {
  if (missing(cloud)) return 'No reading';
  if (cloud < 15) return 'Clear';
  if (cloud < 35) return 'Mostly clear';
  if (cloud < 55) return 'Partly cloudy';
  if (cloud < 75) return 'Mostly cloudy';
  return cloud < 95 ? 'Overcast' : 'Completely overcast';
}

// Mirrors the southward-Bz tiers in backend/app/modules/aurora/scorer.py (score_base). Anything northward
// scores zero there; it is split in two only so the bar doesn't jump the moment Bz crosses zero.
export function bzLevel(bz) {
  if (bz <= -10) return 4;
  if (bz <= -5) return 3;
  if (bz <= 0) return 2;
  return bz <= 5 ? 1 : 0;
}

export function bzTone(bz) {
  if (missing(bz)) return 'none';
  return ['poor', 'poor', 'fair', 'good', 'good'][bzLevel(bz)];
}

export function bzWord(bz) {
  if (missing(bz)) return 'No reading';
  return [
    'North, which blocks the aurora',
    'Slightly north, which holds it back',
    'Slightly south, which helps a little',
    'Well south, which feeds the aurora',
    'Strongly south, which feeds the aurora',
  ][bzLevel(bz)];
}

/** "Rovaniemi, Finland" -> "Rovaniemi". A browser location is called "Your location", so it returns null. */
export function placeName(location) {
  const name = location?.city?.split(',')[0]?.trim();
  return !name || name === 'Your location' ? null : name;
}

/** The backend flags browser locations well south of the oval, but leaves their score as it is. */
export function isFarSouth(snapshot) {
  return Boolean(snapshot?.aurora?.key_factors?.some((f) => f.name === 'Far from the aurora oval'));
}

function skySentence(cloud, place) {
  const over = place ? ` over ${place}` : '';
  if (missing(cloud)) return null;
  if (cloud >= 95) return `Cloud covers the whole sky${over}`;
  if (cloud >= OVERCAST_PCT) return `Cloud covers most of the sky${over}`;
  if (cloud >= 55) return `The sky${over} is mostly cloudy`;
  if (cloud >= 35) return `The sky${over} is partly cloudy`;
  return cloud >= 15 ? `The sky${over} is mostly clear` : `The sky${over} is clear`;
}

function activitySentence(kp) {
  if (missing(kp)) return null;
  if (kp >= 5) return 'solar activity is strong';
  if (kp >= 3) return 'solar activity is moderate';
  return kp >= 1 ? 'solar activity is low' : 'there is almost no solar activity';
}

/**
 * The page's headline: should you go out? `reasonTitle` heads the card that explains it.
 * Darkness and full cloud are checked before the score, because the score counts neither as a blocker.
 */
export function verdict(snapshot) {
  const score = snapshot?.aurora?.score;
  const kp = snapshot?.space_weather?.kp?.value;
  const cloud = snapshot?.weather?.cloud_cover_pct;
  const darkSky = snapshot?.astronomy?.dark_sky;
  const place = placeName(snapshot?.location);

  if (snapshot?.astronomy?.is_astronomical_night === false) {
    return {
      headline: 'Too light right now',
      sentence: `The sky${place ? ` over ${place}` : ''} is not dark enough to see the aurora.`,
      reasonTitle: 'Conditions right now',
    };
  }

  const parts = [skySentence(cloud, place), activitySentence(kp)].filter(Boolean).join(' and ');
  const sentence = parts ? `${parts[0].toUpperCase()}${parts.slice(1)}.` : 'Some readings are missing right now.';

  if (missing(score)) return { headline: 'No score right now', sentence, reasonTitle: 'Conditions right now' };
  if (isFarSouth(snapshot)) {
    return {
      headline: 'Unlikely this far south',
      sentence: `${sentence} The aurora rarely reaches your latitude.`,
      reasonTitle: 'Conditions right now',
    };
  }
  if (score >= 20 && cloud >= OVERCAST_PCT) {
    return { headline: 'Hidden by cloud', sentence, reasonTitle: 'What decides tonight' };
  }
  if (score >= 45) {
    const lights = !darkSky ? '' : darkSky.is_visible ? '' : ' Get away from the city lights to see it.';
    return {
      headline: score >= 70 ? 'Go out tonight' : 'Worth a look tonight',
      sentence: sentence + lights,
      reasonTitle: 'Why tonight is good',
    };
  }
  if (score >= 20) return { headline: 'Low chance tonight', sentence, reasonTitle: 'What decides tonight' };
  return { headline: 'Stay in tonight', sentence, reasonTitle: 'Why tonight is poor' };
}
