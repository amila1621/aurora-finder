import React from 'react';
import { CloudRain, Thermometer, Droplets, Gauge, Eye, Cloud } from 'lucide-react';
import WindCompass from '../ui/WindCompass';
import StatTile from '../ui/StatTile';
import { fmt, fmtInt } from '../ui/format';

function WeatherPage({ snapshot }) {
  const weather = snapshot?.weather;

  if (!weather) {
    return (
      <div className="p-4 space-y-3 animate-pulse">
        <div className="h-8 w-48 bg-white/5 rounded" />
        <div className="h-64 bg-white/5 rounded-xl" />
      </div>
    );
  }

  const {
    temperature_c: tempC, feels_like_c: feelsLikeC, cloud_cover_pct: cloudCover,
    humidity_pct: humidity, wind_speed_kmh: windSpeed, wind_direction_deg: windDir,
    pressure_hpa: pressure, visibility_m: visibility, source,
  } = weather;

  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-3">
          <CloudRain className="w-7 h-7 text-blue-400" />
          <h2 className="text-2xl font-bold">Weather Forecast</h2>
        </div>
        <span className="text-[11px] text-gray-400 uppercase tracking-wide">{source}</span>
      </div>

      <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 md:p-6 border border-blue-500/45">
        <h3 className="text-base font-semibold mb-4 text-blue-400">Current Conditions</h3>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <StatTile
            icon={Thermometer}
            iconColor="text-orange-400"
            value={fmt(tempC, 1, '°C')}
            label="Temperature"
            sub={feelsLikeC !== null && Math.abs((feelsLikeC ?? 0) - (tempC ?? 0)) > 0.5 ? `Feels like ${fmt(feelsLikeC, 1, '°C')}` : null}
          />
          <div className="bg-slate-700/50 rounded-xl p-4 flex items-center justify-center">
            <WindCompass direction={windDir} speed={windSpeed} size={56} />
          </div>
          <StatTile icon={Droplets} iconColor="text-cyan-400" value={fmtInt(humidity, '%')} label="Humidity" valueColor="text-cyan-400" />
          <StatTile icon={Cloud} iconColor="text-gray-300" value={fmtInt(cloudCover, '%')} label="Cloud Cover" />
        </div>

        <div className="grid grid-cols-2 md:grid-cols-3 gap-3 pt-4 border-t border-slate-700">
          <div className="flex items-center justify-between bg-slate-700/50 rounded-lg p-3">
            <span className="flex items-center gap-2 text-sm text-gray-300"><Gauge className="w-4 h-4 text-purple-400" /> Pressure</span>
            <span className="text-sm font-bold text-white">{fmtInt(pressure, ' hPa')}</span>
          </div>
          <div className="flex items-center justify-between bg-slate-700/50 rounded-lg p-3">
            <span className="flex items-center gap-2 text-sm text-gray-300"><Eye className="w-4 h-4 text-green-400" /> Visibility</span>
            <span className="text-sm font-bold text-white">{visibility !== null && visibility !== undefined ? `${(visibility / 1000).toFixed(1)} km` : '--'}</span>
          </div>
          <div className="flex items-center justify-between bg-slate-700/50 rounded-lg p-3">
            <span className="flex items-center gap-2 text-sm text-gray-300"><CloudRain className="w-4 h-4 text-blue-400" /> Wind Speed</span>
            <span className="text-sm font-bold text-white">{fmt(windSpeed, 1, ' km/h')}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default WeatherPage;
