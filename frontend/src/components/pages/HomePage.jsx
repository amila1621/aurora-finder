import React from 'react';
import KpForecastChart from '../ui/KpForecastChart';
import WhyCard from '../ui/WhyCard';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';
import SolarActivityCard from '../ui/SolarActivityCard';
import BzWidget from '../ui/BzWidget';
import SkyCameras from '../ui/SkyCameras';

/**
 * Phone "Tonight" tab, under the headline that App.js renders. The map here is a preview (`lockDrag`): a
 * one-finger drag pans a Leaflet map, which would trap page scrolling, so panning lives on the Map tab.
 */
function HomePage({ snapshot, tier, mapInitialOffset = 0, isDefaultPlace = true, onOpenHistory }) {
  const locked = tier !== 'premium';
  const solarWind = snapshot?.space_weather?.solar_wind;

  return (
    <div className="grid grid-cols-1 gap-3 p-3">
      <KpForecastChart forecast={snapshot?.space_weather?.kp_forecast} location={snapshot?.location} locked={locked} />
      <WhyCard snapshot={snapshot} tier={tier} isDefaultPlace={isDefaultPlace} />
      <RegionalAuroraMap lockDrag tier={tier} initialOffset={mapInitialOffset} city={snapshot?.location?.city} />
      <SolarActivityCard snapshot={snapshot} locked={locked} onOpenHistory={onOpenHistory} />
      <BzWidget bz={solarWind?.bz} latest={solarWind?.bz_latest} latestTime={solarWind?.bz_time} locked={locked} />
      <SkyCameras snapshot={snapshot} />
    </div>
  );
}

export default HomePage;
