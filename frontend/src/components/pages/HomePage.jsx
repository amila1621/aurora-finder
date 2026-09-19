import React from 'react';
import AuroraScoreWidget from '../ui/AuroraScoreWidget';
import KpGaugeWidget from '../ui/KpGaugeWidget';
import DarkSkyWidget from '../ui/DarkSkyWidget';

/** Mobile home tab: stack 3 cards; matches the old HomePage's 3-column intent. */
function HomePage({ snapshot, tier }) {
  const kp = snapshot?.space_weather?.kp;
  const aurora = snapshot?.aurora;
  const darkSky = snapshot?.astronomy?.dark_sky;
  const location = snapshot?.location;

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-3 p-3">
      <AuroraScoreWidget aurora={aurora} tier={tier} />
      <KpGaugeWidget kp={kp?.value} timeTag={kp?.time_tag} />
      <DarkSkyWidget darkSky={darkSky} city={location?.city} />
    </div>
  );
}

export default HomePage;
