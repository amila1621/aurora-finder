import React from 'react';
import KpForecastChart from '../ui/KpForecastChart';
import WhyCard from '../ui/WhyCard';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';
import SolarActivityCard from '../ui/SolarActivityCard';
import BzWidget from '../ui/BzWidget';
import SolarWindWidget from '../ui/SolarWindWidget';
import WeatherCard from '../ui/WeatherCard';
import SkyCameras from '../ui/SkyCameras';
import ChatPanel from '../ui/ChatPanel';

/**
 * Tablet and desktop: every card at once, three columns from `lg` and two below it. Dense flow lets a narrow
 * card move up beside another one on tablets, instead of leaving a gap next to a wide card.
 */
export default function DesktopDashboard({ snapshot, tier, metered, mapInitialOffset = 0, chatLocation = null, onOpenHistory }) {
  const locked = tier !== 'premium';
  const spaceWeather = snapshot?.space_weather;
  const solarWind = spaceWeather?.solar_wind;
  const isDefaultPlace = chatLocation === null;

  return (
    <div className="mx-auto grid max-w-[1440px] grid-flow-row-dense grid-cols-2 gap-4 px-4 pt-4 md:px-8 lg:grid-cols-3">
      <div className="col-span-2">
        <KpForecastChart forecast={spaceWeather?.kp_forecast} location={snapshot?.location} locked={locked} />
      </div>
      <WhyCard snapshot={snapshot} tier={tier} isDefaultPlace={isDefaultPlace} />
      <div className="col-span-2">
        <RegionalAuroraMap tier={tier} initialOffset={mapInitialOffset} city={snapshot?.location?.city} />
      </div>
      <SolarActivityCard snapshot={snapshot} locked={locked} onOpenHistory={onOpenHistory} />
      <BzWidget bz={solarWind?.bz} latest={solarWind?.bz_latest} latestTime={solarWind?.bz_time} locked={locked} />
      <SolarWindWidget
        solarWind={solarWind}
        xray={spaceWeather?.xray}
        flares={spaceWeather?.flares}
        locked={locked}
        forecastLoaded={Boolean(spaceWeather?.kp_forecast?.length)}
      />
      <WeatherCard snapshot={snapshot} />
      <div className="col-span-2">
        <SkyCameras snapshot={snapshot} />
      </div>
      <ChatPanel location={chatLocation} metered={metered} />
    </div>
  );
}
