import React from 'react';
import { Sparkles, Activity } from 'lucide-react';
import AuroraScoreWidget from '../ui/AuroraScoreWidget';
import SolarWindWidget from '../ui/SolarWindWidget';
import KpForecastChart from '../ui/KpForecastChart';
import AstronomyWidget from '../ui/AstronomyWidget';
import { kpStatus } from '../ui/format';

function AuroraPage({ snapshot, tier }) {
  const spaceWeather = snapshot?.space_weather;
  const aurora = snapshot?.aurora;
  const astronomy = snapshot?.astronomy;
  const kp = spaceWeather?.kp?.value;
  const status = kpStatus(kp);

  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center gap-3 mb-2">
        <Sparkles className="w-7 h-7 text-purple-400" />
        <h2 className="text-2xl font-bold">Aurora Forecast</h2>
      </div>

      {kp >= 5 && (
        <div className="bg-green-500/15 border border-green-500/40 rounded-xl px-4 py-3 flex items-center gap-3 animate-pulse">
          <Activity className="w-4 h-4 text-green-400 flex-shrink-0" />
          <div>
            <span className="text-sm font-bold text-green-300">AURORA ALERT &mdash; </span>
            <span className="text-sm text-gray-300">Strong geomagnetic activity detected ({status.level.toLowerCase()}). Get outside now.</span>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <AuroraScoreWidget aurora={aurora} tier={tier} />
        <KpForecastChart forecast={spaceWeather?.kp_forecast} location={snapshot?.location} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <SolarWindWidget solarWind={spaceWeather?.solar_wind} xray={spaceWeather?.xray} flares={spaceWeather?.flares} />
        <AstronomyWidget astronomy={astronomy} location={snapshot?.location} />
      </div>
    </div>
  );
}

export default AuroraPage;
