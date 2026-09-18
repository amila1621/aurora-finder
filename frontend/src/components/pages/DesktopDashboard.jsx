import React from 'react';
import { Activity, Sparkles, MessageSquare } from 'lucide-react';
import AuroraScoreWidget from '../ui/AuroraScoreWidget';
import KpGaugeWidget from '../ui/KpGaugeWidget';
import DarkSkyWidget from '../ui/DarkSkyWidget';
import KpForecastChart from '../ui/KpForecastChart';
import SolarWindWidget from '../ui/SolarWindWidget';
import WebcamCard from '../ui/WebcamCard';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';
import ChatPanel from '../ui/ChatPanel';
import StatTile from '../ui/StatTile';
import WindCompass from '../ui/WindCompass';
import Gated from '../ui/Gated';
import { Thermometer, Droplets, Cloud, Gauge, Eye, Clock } from 'lucide-react';
import { fmt, fmtInt, kpStatus, formatClockTime } from '../ui/format';

/**
 * Desktop: every widget renders together in one unified grid (not
 * page-switched like the mobile tabs). Fed entirely from the single
 * `useDashboardSocket()` snapshot passed down from App.js.
 *
 * `tier` gates the forward-looking widgets (Kp forecast, flares, viewing window) — the
 * live score/weather/map stay free regardless of tier.
 */
export default function DesktopDashboard({ snapshot, tier }) {
  const locked = tier !== 'premium';
  const spaceWeather = snapshot?.space_weather;
  const weather = snapshot?.weather;
  const astronomy = snapshot?.astronomy;
  const aurora = snapshot?.aurora;
  const webcams = snapshot?.webcams ?? [];
  const location = snapshot?.location;
  const kp = spaceWeather?.kp?.value;
  const status = kpStatus(kp);

  return (
    <div className="max-w-[1800px] mx-auto p-3 space-y-3">

      {/* Row 1: Kp + Dark Sky (merged) / Aurora score / Aurora map */}
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-4">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-3 border border-purple-500/45 h-full space-y-2">
            <KpGaugeWidget kp={kp} timeTag={spaceWeather?.kp?.time_tag} embedded compact />
            <div className="border-t border-slate-700/50 pt-2">
              <DarkSkyWidget darkSky={astronomy?.dark_sky} city={location?.city} embedded />
            </div>
            <div className="border-t border-slate-700/50 pt-2 space-y-1">
              <div className="flex items-center justify-between bg-slate-800/60 rounded-lg px-2.5 py-1 text-[10px]">
                <span className="flex items-center gap-1 text-gray-300"><Clock className="w-3 h-3" /> Mag. midnight</span>
                <span className="font-semibold text-white whitespace-nowrap">{formatClockTime(astronomy?.magnetic_midnight_local)}</span>
              </div>
              <div className="flex items-center justify-between bg-slate-800/60 rounded-lg px-2.5 py-1 text-[10px]">
                <span className="text-gray-300">Viewing window</span>
                <Gated locked={locked} variant="inline">
                  <span className="font-semibold text-purple-300 whitespace-nowrap">
                    {formatClockTime(astronomy?.optimal_viewing_window?.start)}&ndash;{formatClockTime(astronomy?.optimal_viewing_window?.end)}
                  </span>
                </Gated>
              </div>
            </div>
          </div>
        </div>
        <div className="col-span-3">
          <AuroraScoreWidget aurora={aurora} />
        </div>
        <div className="col-span-5">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl border border-emerald-500/45 overflow-hidden h-full">
            <div className="px-4 pt-4 pb-1">
              <h3 className="text-sm font-bold text-white">Aurora Map — Lapland</h3>
            </div>
            <RegionalAuroraMap embedded tier={tier} />
          </div>
        </div>
      </div>

      {kp >= 5 && (
        <div className="bg-green-500/15 border border-green-500/40 rounded-xl px-4 py-3 flex items-center gap-3 animate-pulse">
          <Activity className="w-4 h-4 text-green-400 flex-shrink-0" />
          <span className="text-sm font-bold text-green-300">AURORA ALERT &mdash; </span>
          <span className="text-sm text-gray-300">Strong geomagnetic activity detected ({status.level.toLowerCase()}). Get outside now.</span>
        </div>
      )}

      {/* Row 2: Kp forecast + Solar wind/X-ray + Current weather */}
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-4">
          <Gated locked={locked}>
            <KpForecastChart forecast={spaceWeather?.kp_forecast} />
          </Gated>
        </div>
        <div className="col-span-4">
          <SolarWindWidget
            solarWind={spaceWeather?.solar_wind}
            xray={spaceWeather?.xray}
            flares={spaceWeather?.flares}
            flaresLocked={locked}
          />
        </div>
        <div className="col-span-4">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 border border-blue-500/45 h-full">
            <div className="flex items-center gap-2 mb-3">
              <Cloud className="w-5 h-5 text-blue-400" />
              <h3 className="text-sm font-bold text-white">Current Weather</h3>
            </div>
            <div className="grid grid-cols-4 gap-3">
              <StatTile icon={Thermometer} iconColor="text-orange-400" value={fmt(weather?.temperature_c, 1, '°C')} label="Temp" sub={weather?.feels_like_c != null ? `Feels ${fmt(weather.feels_like_c, 1, '°C')}` : null} />
              <div className="bg-slate-700/50 rounded-xl p-3 flex items-center justify-center">
                <WindCompass direction={weather?.wind_direction_deg} speed={weather?.wind_speed_kmh} size={44} />
              </div>
              <StatTile icon={Droplets} iconColor="text-cyan-400" value={fmtInt(weather?.humidity_pct, '%')} label="Humidity" valueColor="text-cyan-400" />
              <StatTile icon={Cloud} iconColor="text-gray-300" value={fmtInt(weather?.cloud_cover_pct, '%')} label="Clouds" />
            </div>
            <div className="grid grid-cols-2 gap-2 mt-3 pt-3 border-t border-slate-700">
              <div className="flex items-center justify-between bg-slate-700/50 rounded-lg px-3 py-1.5">
                <span className="flex items-center gap-1.5 text-xs text-gray-300"><Gauge className="w-3.5 h-3.5 text-purple-400" /> Pressure</span>
                <span className="text-xs font-bold text-white">{fmtInt(weather?.pressure_hpa, ' hPa')}</span>
              </div>
              <div className="flex items-center justify-between bg-slate-700/50 rounded-lg px-3 py-1.5">
                <span className="flex items-center gap-1.5 text-xs text-gray-300"><Eye className="w-3.5 h-3.5 text-green-400" /> Visibility</span>
                <span className="text-xs font-bold text-white">{weather?.visibility_m != null ? `${(weather.visibility_m / 1000).toFixed(1)} km` : '--'}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Row 3: Webcams + AI Chat */}
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-6">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 border border-orange-500/45 h-full">
            <h3 className="text-sm font-bold text-white mb-3">Live Webcams</h3>
            {webcams.length === 0 ? (
              <p className="text-xs text-gray-400 text-center py-6">No webcam feeds reporting yet.</p>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                {webcams.map((webcam) => (
                  <WebcamCard key={webcam.id} webcam={webcam} />
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="col-span-6">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl border border-purple-500/45 overflow-hidden h-full flex flex-col">
            <div className="px-4 pt-4 pb-3 flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-purple-400" />
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <MessageSquare className="w-4 h-4" /> AI Chat
              </h3>
            </div>
            <div className="px-4 pb-4 flex-1 min-h-0">
              <ChatPanel embedded />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
