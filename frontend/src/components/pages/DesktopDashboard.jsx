import React from 'react';
import { Activity, Sparkles, MessageSquare } from 'lucide-react';
import AuroraScoreWidget from '../ui/AuroraScoreWidget';
import KpGaugeWidget from '../ui/KpGaugeWidget';
import BzWidget from '../ui/BzWidget';
import TrendChartsCard from '../ui/TrendChartsCard';
import DarkSkyWidget from '../ui/DarkSkyWidget';
import KpForecastChart from '../ui/KpForecastChart';
import SolarWindWidget from '../ui/SolarWindWidget';
import WebcamCard from '../ui/WebcamCard';
import { mergeWebcams } from '../../config/webcams';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';
import ChatPanel from '../ui/ChatPanel';
import StatTile from '../ui/StatTile';
import WindCompass from '../ui/WindCompass';
import TonightCard from '../ui/TonightCard';
import Gated from '../ui/Gated';
import { Thermometer, Droplets, Cloud, Gauge, Eye } from 'lucide-react';
import { fmt, fmtInt, kpStatus } from '../ui/format';

/**
 * Desktop: every widget renders together in one unified grid (not
 * page-switched like the mobile tabs). Fed entirely from the single
 * `useDashboardSocket()` snapshot passed down from App.js.
 *
 * `tier` gates the forward-looking widgets (Kp forecast, flares, viewing window) — the
 * live score/weather/map stay free regardless of tier.
 */
export default function DesktopDashboard({ snapshot, tier, mapInitialOffset = 0, chatLocation = null }) {
  const locked = tier !== 'premium';
  const spaceWeather = snapshot?.space_weather;
  const weather = snapshot?.weather;
  const astronomy = snapshot?.astronomy;
  const aurora = snapshot?.aurora;
  const webcams = mergeWebcams(snapshot?.webcams);
  const location = snapshot?.location;
  const kp = spaceWeather?.kp?.value;
  const status = kpStatus(kp);

  return (
    <div className="max-w-[1800px] mx-auto p-3 space-y-3">
      {/* Full width on top: headline and Kp forecast bars */}
      <TonightCard snapshot={snapshot} tier={tier} />

      {/* Row 1: Kp + Bz + Dark Sky (merged) / Aurora score / Aurora map. Below `xl` the score and
          map stack beside the tall Kp card; from `xl` the wrapper dissolves into three columns. */}
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-5 xl:col-span-4">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-3 border border-purple-500/45 h-full space-y-2">
            <KpGaugeWidget kp={kp} timeTag={spaceWeather?.kp?.time_tag} estimated={spaceWeather?.kp?.estimated} embedded compact />
            <div className="border-t border-slate-700/50 pt-2">
              <BzWidget
                bz={spaceWeather?.solar_wind?.bz}
                latest={spaceWeather?.solar_wind?.bz_latest}
                latestTime={spaceWeather?.solar_wind?.bz_time}
                windSpeedKms={spaceWeather?.solar_wind?.speed}
                embedded
              />
            </div>
            <div className="border-t border-slate-700/50 pt-2">
              <DarkSkyWidget darkSky={astronomy?.dark_sky} city={location?.city} embedded />
            </div>
          </div>
        </div>
        <div className="col-span-7 flex flex-col gap-3 xl:contents">
          <div className="xl:col-span-3">
            <AuroraScoreWidget aurora={aurora} tier={tier} />
          </div>
          <div className="flex-1 min-h-[24rem] flex flex-col xl:col-span-5">
            <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl border border-emerald-500/45 overflow-hidden flex-1 min-h-0 flex flex-col">
              <RegionalAuroraMap embedded fillHeight tier={tier} initialOffset={mapInitialOffset} />
            </div>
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

      {/* Row 2: Kp forecast + Bz/Kp trend + Solar wind/X-ray + Current weather */}
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-6 xl:col-span-3">
          <Gated locked={locked}>
            <KpForecastChart
              forecast={spaceWeather?.kp_forecast}
              magneticMidnight={astronomy?.magnetic_midnight_local}
              viewingWindow={astronomy?.optimal_viewing_window}
              location={location}
            />
          </Gated>
        </div>
        <div className="col-span-6 xl:col-span-3">
          <Gated locked={locked} label="Bz & Kp trend" description="See how Bz and Kp have moved over the last 12 hours.">
            <TrendChartsCard locked={locked} />
          </Gated>
        </div>
        <div className="col-span-6 xl:col-span-3">
          <SolarWindWidget
            solarWind={spaceWeather?.solar_wind}
            xray={spaceWeather?.xray}
            flares={spaceWeather?.flares}
          />
        </div>
        <div className="col-span-6 xl:col-span-3">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 border border-blue-500/45 h-full">
            <div className="flex items-center gap-2 mb-3">
              <Cloud className="w-5 h-5 text-blue-400" />
              <h3 className="text-sm font-bold text-white">Current Weather</h3>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <StatTile icon={Thermometer} iconColor="text-orange-400" value={fmt(weather?.temperature_c, 1, '°C')} label="Temp" sub={weather?.feels_like_c != null ? `Feels ${fmt(weather.feels_like_c, 1, '°C')}` : null} />
              <div className="bg-slate-700/50 rounded-xl p-3 flex items-center justify-center">
                <WindCompass direction={weather?.wind_direction_deg} speed={weather?.wind_speed_kmh} size={44} />
              </div>
              <StatTile icon={Droplets} iconColor="text-cyan-400" value={fmtInt(weather?.humidity_pct, '%')} label="Humidity" valueColor="text-cyan-400" />
              <StatTile icon={Cloud} iconColor="text-gray-300" value={fmtInt(weather?.cloud_cover_pct, '%')} label="Clouds" />
            </div>
            <div className="grid grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2 gap-2 mt-3 pt-3 border-t border-slate-700">
              <div className="flex items-center justify-between bg-slate-700/50 rounded-lg px-3 py-1.5">
                <span className="flex items-center gap-1.5 text-xs text-gray-300"><Gauge className="w-3.5 h-3.5 text-purple-400" /> Pressure</span>
                <span className="text-xs font-bold text-white whitespace-nowrap">{fmtInt(weather?.pressure_hpa, ' hPa')}</span>
              </div>
              <div className="flex items-center justify-between bg-slate-700/50 rounded-lg px-3 py-1.5">
                <span className="flex items-center gap-1.5 text-xs text-gray-300"><Eye className="w-3.5 h-3.5 text-green-400" /> Visibility</span>
                <span className="text-xs font-bold text-white whitespace-nowrap">{weather?.visibility_m != null ? `${(weather.visibility_m / 1000).toFixed(1)} km` : '--'}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Row 3: Webcams + AI Chat */}
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-12 lg:col-span-8">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 border border-orange-500/45 h-full">
            <h3 className="text-sm font-bold text-white mb-3">Live Webcams</h3>
            {webcams.length === 0 ? (
              <p className="text-xs text-gray-400 text-center py-6">No webcam feeds reporting yet.</p>
            ) : (
              <div className="grid grid-cols-4 gap-2 max-h-[26rem] overflow-y-auto pr-1">
                {webcams.map((webcam) => (
                  <WebcamCard key={webcam.id} webcam={webcam} />
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="col-span-12 lg:col-span-4">
          <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl border border-purple-500/45 overflow-hidden h-full flex flex-col">
            <div className="px-4 pt-4 pb-3 flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-purple-400" />
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <MessageSquare className="w-4 h-4" /> AI Chat
              </h3>
            </div>
            <div className="px-4 pb-4 flex-1 min-h-0">
              <ChatPanel embedded location={chatLocation} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
