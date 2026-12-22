import React from 'react';
import { ScaleBar } from './Card';

const LEVELS = [1, 2, 3, 4, 5, 6, 7, 8, 9];

/** `snapshot.astronomy.dark_sky`: how bright the sky is here, and whether that is dark enough right now. */
function DarkSkyWidget({ darkSky, place }) {
  if (!darkSky) return <p className="text-sm text-mute">No city light data for this place.</p>;

  const { local_bortle: bortle, required_bortle: required, is_visible: visible, nearest_place: nearest, nearest_distance_km: km, estimated } = darkSky;
  // Green up to what the current activity can outshine, red from two steps past it.
  const tones = LEVELS.map((n) => (n <= required ? 'good' : n <= required + 2 && n < bortle ? 'fair' : 'poor'));

  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-[15px]">City lights{place ? ` in ${place}` : ''}</span>
        <span className="whitespace-nowrap text-[26px] font-bold">
          {bortle}
          <span className="text-sm font-medium text-mute"> of 9</span>
        </span>
      </div>
      <ScaleBar tones={tones} current={bortle - 1} left="Dark countryside" right="City centre" />
      <p className="text-sm text-mute">
        {visible
          ? 'Dark enough for the current activity. A darker spot still looks better.'
          : `Too bright for the current activity. Look for a sky of ${required} or darker.`}
      </p>
      {estimated ? (
        <p className="text-[13px] text-mute">No light data near you, so this is a rough estimate.</p>
      ) : (
        nearest && <p className="text-[13px] text-mute">Taken from {nearest}, {km} km away.</p>
      )}
    </div>
  );
}

export default DarkSkyWidget;
