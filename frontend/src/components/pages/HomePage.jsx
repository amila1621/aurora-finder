import React from 'react';
import AuroraScoreWidget from '../ui/AuroraScoreWidget';
import KpGaugeWidget from '../ui/KpGaugeWidget';
import BzWidget from '../ui/BzWidget';
import TrendChartsCard from '../ui/TrendChartsCard';
import DarkSkyWidget from '../ui/DarkSkyWidget';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';
import TonightCard from '../ui/TonightCard';
import Gated from '../ui/Gated';

/**
 * Mobile home tab, top to bottom: the Tonight card, Kp, Bz, Bz/Kp trend, dark sky, aurora score, then the
 * regional map — each its own full-width card (desktop spreads the same pieces across a
 * merged Kp/Bz/Dark-Sky card plus a separate trend card in Row 2). The map here is a preview
 * (`lockDrag`): a one-finger drag pans a Leaflet map, which would trap page scrolling once
 * the map fills the screen, so panning lives on the Map tab.
 */
function HomePage({ snapshot, tier, mapInitialOffset = 0 }) {
  const locked = tier !== 'premium';
  const kp = snapshot?.space_weather?.kp;
  const aurora = snapshot?.aurora;
  const darkSky = snapshot?.astronomy?.dark_sky;
  const location = snapshot?.location;
  const solarWind = snapshot?.space_weather?.solar_wind;

  return (
    <div className="grid grid-cols-1 gap-3 p-3">
      <TonightCard snapshot={snapshot} tier={tier} />
      <KpGaugeWidget kp={kp?.value} timeTag={kp?.time_tag} estimated={kp?.estimated} />
      <BzWidget bz={solarWind?.bz} latest={solarWind?.bz_latest} latestTime={solarWind?.bz_time} windSpeedKms={solarWind?.speed} />
      <Gated locked={locked} label="Bz & Kp trend" description="See how Bz and Kp have moved over the last 12 hours.">
        <TrendChartsCard locked={locked} />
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
