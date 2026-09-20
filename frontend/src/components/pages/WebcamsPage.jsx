import React from 'react';
import { Video } from 'lucide-react';
import WebcamCard from '../ui/WebcamCard';
import { mergeWebcams } from '../../config/webcams';

function WebcamsPage({ snapshot }) {
  const webcams = mergeWebcams(snapshot?.webcams);

  return (
    <div className="p-3">
      <div className="flex items-center gap-2 px-1 pt-1 pb-3">
        <Video className="w-5 h-5 text-cyan-400" />
        <h2 className="text-lg font-bold text-white">Live Webcams</h2>
      </div>

      {webcams.length === 0 ? (
        <div className="bg-slate-800/60 border border-slate-700/50 rounded-xl p-8 text-center">
          <Video className="w-10 h-10 text-gray-500 mx-auto mb-3" />
          <p className="text-sm text-gray-300">No webcam feeds reporting yet.</p>
          <p className="text-xs text-gray-500 mt-1">The vision module updates this list each tick.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {webcams.map((webcam) => (
            <WebcamCard key={webcam.id} webcam={webcam} />
          ))}
        </div>
      )}
    </div>
  );
}

export default WebcamsPage;
