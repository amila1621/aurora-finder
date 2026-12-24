import React from 'react';
import { Satellite, Globe, Camera, Map } from 'lucide-react';

/** Placeholder — least data-dense page, matches the old project's stub. */
function SatellitePage() {
  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center gap-3 mb-2">
        <Satellite className="w-7 h-7 text-orange-400" />
        <h2 className="text-2xl font-bold">Satellite Imagery</h2>
      </div>

      <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 md:p-6 border border-orange-500/45">
        <h3 className="text-base font-semibold mb-4 text-orange-400">Earth Observation</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="bg-slate-700/50 rounded-xl p-4 text-center">
            <Globe className="w-10 h-10 text-blue-400 mx-auto mb-3" />
            <div className="text-sm font-semibold text-gray-300">Infrared</div>
            <div className="text-xs text-gray-400 mt-1">Coming soon</div>
          </div>
          <div className="bg-slate-700/50 rounded-xl p-4 text-center">
            <Camera className="w-10 h-10 text-green-400 mx-auto mb-3" />
            <div className="text-sm font-semibold text-gray-300">Visible Light</div>
            <div className="text-xs text-gray-400 mt-1">Coming soon</div>
          </div>
          <div className="bg-slate-700/50 rounded-xl p-4 text-center">
            <Map className="w-10 h-10 text-purple-400 mx-auto mb-3" />
            <div className="text-sm font-semibold text-gray-300">Water Vapor</div>
            <div className="text-xs text-gray-400 mt-1">Coming soon</div>
          </div>
        </div>
      </div>

      <div className="bg-gradient-to-r from-orange-500/20 to-yellow-500/20 backdrop-blur-sm border border-orange-500/45 rounded-xl p-6 md:p-8 text-center">
        <Satellite className="w-12 h-12 mx-auto mb-4 text-orange-400" />
        <p className="text-orange-200 text-lg">Live NASA / NOAA satellite imagery integration coming in a future update.</p>
      </div>
    </div>
  );
}

export default SatellitePage;
