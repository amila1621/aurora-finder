import React from 'react';
import WeatherCard from '../ui/WeatherCard';
import SolarWindWidget from '../ui/SolarWindWidget';

/** Phone "Weather" tab: weather on the ground, then weather from the sun. */
function WeatherPage({ snapshot, tier }) {
  const spaceWeather = snapshot?.space_weather;
  return (
    <div className="grid grid-cols-1 gap-3 p-3">
      <WeatherCard snapshot={snapshot} full />
      <SolarWindWidget
        solarWind={spaceWeather?.solar_wind}
        xray={spaceWeather?.xray}
        flares={spaceWeather?.flares}
        locked={tier !== 'premium'}
        forecastLoaded={Boolean(spaceWeather?.kp_forecast?.length)}
      />
    </div>
  );
}

export default WeatherPage;
