import React, { useState } from 'react';
import useRefreshingSrc from '../../hooks/useRefreshingSrc';
import { HERO_CAMERA } from '../../config/webcams';
import { OVERCAST_PCT, TONE_BG, isFarSouth, scoreTone, scoreWord, verdict } from '../../utils/conditions';
import { forecastSummary, upcomingSlots } from '../../utils/kpForecast';
import { formatClockTime, timeZoneFor } from './format';
import { PassLink } from './Card';

const REFRESH_MS = 5 * 60 * 1000;

/**
 * The page's answer: go out or stay in, why, and the score, over the latest frame from a real camera.
 * Free viewers never get the best hours or the "picks up on ..." line: both come from the paid forecast.
 */
function TonightHero({ snapshot, tier }) {
  const locked = tier !== 'premium';
  const { headline, sentence } = verdict(snapshot);
  const score = snapshot?.aurora?.score;
  const timeZone = timeZoneFor(snapshot?.location);
  const viewing = snapshot?.astronomy?.optimal_viewing_window;
  const better = locked ? null : forecastSummary(upcomingSlots(snapshot?.space_weather?.kp_forecast, timeZone), timeZone).better;
  const src = useRefreshingSrc(HERO_CAMERA.still, REFRESH_MS);
  const [failedSrc, setFailedSrc] = useState(null);
  const forecastLoaded = Boolean(snapshot?.space_weather?.kp_forecast?.length);
  const cloudy = snapshot?.weather?.cloud_cover_pct >= OVERCAST_PCT;
  const farSouth = isFarSouth(snapshot);
  const daylight = snapshot?.astronomy?.is_astronomical_night === false;
  const showPhoto = src && failedSrc !== src;

  return (
    <div className={`relative flex items-end overflow-hidden ${showPhoto ? 'min-h-[480px] md:min-h-[520px]' : ''}`}>
      {showPhoto && (
        <>
          {/* Taller than the band and pinned to the top, which crops off the camera's own caption. */}
          <img
            src={src}
            alt=""
            referrerPolicy="no-referrer"
            onError={() => setFailedSrc(src)}
            // YouTube answers a missing frame with a tiny grey picture, which counts as loaded.
            onLoad={(e) => e.target.naturalWidth <= 120 && setFailedSrc(src)}
            // Snow in daylight is near white, which the text on top couldn't be read against.
            className={`absolute left-0 top-0 h-[132%] w-full object-cover object-[8%_100%] md:object-bottom ${daylight ? 'brightness-50' : ''}`}
          />
          <div className="absolute inset-0 bg-gradient-to-t from-ground via-ground/60 to-ground/10" />
          <p className="absolute left-3 top-3 rounded bg-ground/80 px-2 py-1 text-[13px] md:left-auto md:right-8">
            {HERO_CAMERA.caption}
          </p>
        </>
      )}

      <div className="relative mx-auto flex w-full max-w-[1440px] flex-wrap items-end justify-between gap-x-8 gap-y-6 px-4 pb-6 pt-16 md:px-8 md:pb-8">
        <div className="min-w-0 max-w-[760px] flex-[1_1_480px]">
          <h1 className="text-[clamp(3rem,7vw,5.25rem)] font-extrabold leading-[0.98] tracking-[-0.025em]">{headline}</h1>
          <p className="mt-4 max-w-[34em] text-[17px] leading-snug md:text-[21px]">
            {sentence}
            {better && ` ${better}.`}
          </p>
        </div>

        <div className="w-full min-w-[260px] md:w-[340px]">
          <p className="mb-2 text-[15px] font-semibold">Aurora score</p>
          <p className="flex items-baseline gap-2">
            <span className="text-6xl font-extrabold leading-[0.9] md:text-[84px]">{score ?? '--'}</span>
            <span className="text-lg text-ink/85">of 100, {farSouth ? 'not counting distance' : scoreWord(score)}</span>
          </p>
          <div className="mt-3.5 h-2 overflow-hidden rounded bg-field/60" aria-hidden="true">
            <div className={`h-full ${TONE_BG[farSouth ? 'poor' : scoreTone(score)]}`} style={{ width: `${Math.max(0, Math.min(100, score ?? 0))}%` }} />
          </div>
          <div className="mt-1.5 flex min-h-[44px] items-center text-[15px]">
            {locked ? (
              <PassLink>See the best hours tonight</PassLink>
            ) : viewing?.start && viewing?.end ? (
              <p>
                Best hours{cloudy ? ' if it clears' : ''}: <strong>{formatClockTime(viewing.start, timeZone)} to {formatClockTime(viewing.end, timeZone)}</strong>
              </p>
            ) : (
              // A viewer whose premium has just started still has the trimmed snapshot on screen for a moment.
              <p>{forecastLoaded ? 'No dark hours tonight' : 'Best hours have not arrived yet'}</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default TonightHero;
