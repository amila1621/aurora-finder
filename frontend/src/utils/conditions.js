// Turns a dashboard snapshot into the plain headline and sentence on the Tonight card. Fixed rules only, so it
// reads the same whether or not the AI is available, and nothing here changes a score.

const missing = (value) => value === null || value === undefined || Number.isNaN(Number(value));

/** At this much cloud, a high score still means nothing to see. */
const OVERCAST_PCT = 85;

/** "Rovaniemi, Finland" -> "Rovaniemi". A browser location is called "Your location", so it returns null. */
function placeName(location) {
  const name = location?.city?.split(',')[0]?.trim();
  return !name || name === 'Your location' ? null : name;
}

/** The backend flags browser locations well south of the oval, but leaves their score as it is. */
function isFarSouth(snapshot) {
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

const isTooLight = (snapshot) => snapshot?.astronomy?.is_astronomical_night === false;

/**
 * The headline of the Tonight card: should you go out?
 * Darkness and full cloud are checked before the score, because the score counts neither as a blocker.
 */
export function verdict(snapshot) {
  const score = snapshot?.aurora?.score;
  const kp = snapshot?.space_weather?.kp?.value;
  const cloud = snapshot?.weather?.cloud_cover_pct;
  const darkSky = snapshot?.astronomy?.dark_sky;
  const place = placeName(snapshot?.location);

  if (isTooLight(snapshot)) {
    return {
      headline: 'Too light right now',
      sentence: `The sky${place ? ` over ${place}` : ''} is not dark enough to see the aurora.`,
    };
  }

  const parts = [skySentence(cloud, place), activitySentence(kp)].filter(Boolean).join(' and ');
  const sentence = parts ? `${parts[0].toUpperCase()}${parts.slice(1)}.` : 'Some readings are missing right now.';

  if (missing(score)) return { headline: 'No score right now', sentence };
  if (isFarSouth(snapshot)) {
    return {
      headline: 'Unlikely this far south',
      sentence: `${sentence} The aurora rarely reaches your latitude.`,
    };
  }
  if (score >= 20 && cloud >= OVERCAST_PCT) {
    return { headline: 'Hidden by cloud', sentence };
  }
  if (score >= 45) {
    const lights = !darkSky ? '' : darkSky.is_visible ? '' : ' Get away from the city lights to see it.';
    return {
      headline: score >= 70 ? 'Go out tonight' : 'Worth a look tonight',
      sentence: sentence + lights,
    };
  }
  if (score >= 20) return { headline: 'Low chance tonight', sentence };
  return { headline: 'Stay in tonight', sentence };
}

const OUTLOOK_HEADLINE = {
  go_out: 'Go out tonight',
  worth_a_look: 'Worth a look tonight',
  low_chance: 'Low chance tonight',
  stay_in: 'Stay in tonight',
  hidden_by_cloud: 'Hidden by cloud tonight',
  far_south: 'Unlikely this far south',
  no_dark_hours: 'No dark hours tonight',
};

// These need no forecast numbers, so their reason is the same for everyone.
const OUTLOOK_REASON = {
  far_south: 'The aurora rarely reaches your latitude.',
  no_dark_hours: 'The sky does not get dark enough to see the aurora.',
};

function cloudForecast(cloud) {
  if (cloud >= 95) return 'fully overcast';
  if (cloud >= 55) return 'mostly cloudy';
  if (cloud >= 35) return 'partly cloudy';
  return cloud >= 15 ? 'mostly clear' : 'clear';
}

/**
 * What to expect tonight, for the hours before dark. Null after dark or without a forecast: show `verdict` then.
 * `reason` is for everyone. `details` holds the paid numbers, so never show it to free viewers.
 */
export function tonightOutlook(snapshot) {
  const tonight = snapshot?.tonight;
  const headline = OUTLOOK_HEADLINE[tonight?.outlook];
  if (!isTooLight(snapshot) || !headline) return null;

  const reason = OUTLOOK_REASON[tonight.outlook] ?? null;
  const { kp_max: kp, cloud_cover_pct: cloud } = tonight;
  const details =
    reason || missing(kp) || missing(cloud)
      ? null
      : `Kp should reach about ${Number(kp).toFixed(1)}, and the sky is forecast to be ${cloudForecast(cloud)}.`;
  return { headline, reason, details };
}
