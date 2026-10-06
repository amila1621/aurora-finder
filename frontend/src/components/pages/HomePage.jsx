import React from 'react';
import AuroraScoreWidget from '../ui/AuroraScoreWidget';
import KpGaugeWidget from '../ui/KpGaugeWidget';
import BzWidget from '../ui/BzWidget';
import BzTrendChart from '../ui/BzTrendChart';
import DarkSkyWidget from '../ui/DarkSkyWidget';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';
import Gated from '../ui/Gated';

/**
 * Mobile home tab, top to bottom: Kp, dark sky, aurora score, then the regional map. The map here
 * is a preview (`lockDrag`): a one-finger drag pans a Leaflet map, which would trap page scrolling
 * once the map fills the screen, so panning lives on the Map tab.
 */
function HomePage({ snapshot, tier, mapInitialOffset = 0 }) {
  const locked = tier !== 'premium';
  const kp = snapshot?.space_weather?.kp;
  const aurora = snapshot?.aurora;
  const darkSky = snapshot?.astronomy?.dark_sky;
  const location = snapshot?.location;
  const bz = snapshot?.space_weather?.solar_wind?.bz;
  const windSpeedKms = snapshot?.space_weather?.solar_wind?.speed;

  return (
    <div className="grid grid-cols-1 gap-3 p-3">
      <KpGaugeWidget kp={kp?.value} timeTag={kp?.time_tag} />
      <BzWidget bz={bz} windSpeedKms={windSpeedKms} />
      <Gated locked={locked} label="Bz trend" description="See how Bz has moved over the last 12 hours.">
        <BzTrendChart locked={locked} />
      </Gated>
      <DarkSkyWidget darkSky={darkSky} city={location?.city} />
      <AuroraScoreWidget aurora={aurora} tier={tier} />
      <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl border border-emerald-500/45 overflow-hidden">
        <RegionalAuroraMap embedded lockDrag tier={tier} initialOffset={mapInitialOffset} />
      </div>
    </div>
  );
}

export default HomePage;
