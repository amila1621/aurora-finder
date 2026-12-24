import React from 'react';
import { Moon, Cloud, Eye } from 'lucide-react';
import AstronomyWidget from '../ui/AstronomyWidget';
import DarkSkyWidget from '../ui/DarkSkyWidget';
import { cloudStatus, moonEmoji } from '../ui/format';

function CloudMoonPage({ snapshot }) {
  const weather = snapshot?.weather;
  const astronomy = snapshot?.astronomy;
  const location = snapshot?.location;
  const cloudCover = weather?.cloud_cover_pct ?? null;
  const visibility = weather?.visibility_m ?? null;
  const status = cloudStatus(cloudCover);

  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center gap-3 mb-2">
        <Moon className="w-7 h-7 text-purple-400" />
        <h2 className="text-2xl font-bold">Clouds &amp; Moon</h2>
      </div>

      <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 md:p-6 border border-purple-500/45">
        <h3 className="text-base font-semibold mb-4 text-purple-400">Sky Conditions</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="bg-slate-700/50 rounded-xl p-4 text-center">
            <Cloud className="w-8 h-8 text-gray-300 mx-auto mb-2" />
            <div className="text-3xl font-bold text-white">{cloudCover !== null ? `${Math.round(cloudCover)}%` : '--'}</div>
            <div className="text-xs text-gray-300 mt-1">Cloud Cover</div>
            <div className={`text-xs font-semibold mt-2 ${status.color}`}>{status.label}</div>
          </div>
          <div className="bg-slate-700/50 rounded-xl p-4 text-center">
            <span className="text-4xl block mb-2">{moonEmoji(astronomy?.moon?.phase_name)}</span>
            <div className="text-lg font-bold text-purple-400">{astronomy?.moon?.phase_name ?? '--'}</div>
            <div className="text-xs text-gray-300 mt-1">{astronomy?.moon?.illumination_pct ?? '--'}% illuminated</div>
          </div>
          <div className="bg-slate-700/50 rounded-xl p-4 text-center">
            <Eye className="w-8 h-8 text-green-400 mx-auto mb-2" />
            <div className="text-3xl font-bold text-white">{visibility !== null ? `${(visibility / 1000).toFixed(1)} km` : '--'}</div>
            <div className="text-xs text-gray-300 mt-1">Visibility</div>
          </div>
        </div>

        <div className="mt-4 pt-4 border-t border-slate-700 space-y-2">
          <div className="flex justify-between text-xs text-gray-300">
            <span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span>
          </div>
          <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-cyan-400 via-slate-300 to-slate-400 rounded-full transition-all duration-1000"
              style={{ width: `${Math.min(100, cloudCover ?? 0)}%` }}
            />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <AstronomyWidget astronomy={astronomy} location={location} />
        <DarkSkyWidget darkSky={astronomy?.dark_sky} city={location?.city} />
      </div>
    </div>
  );
}

export default CloudMoonPage;
