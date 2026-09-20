import React from 'react';
import { Video } from 'lucide-react';
import WebcamCard from '../ui/WebcamCard';
import { mergeWebcams } from '../../config/webcams';

function WebcamsPage({ snapshot }) {
  const webcams = mergeWebcams(snapshot?.webcams);

  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center gap-3 mb-2">
        <Video className="w-7 h-7 text-cyan-400" />
        <h2 className="text-2xl font-bold">Live Webcams</h2>
      </div>

      {webcams.length === 0 ? (
        <div className="bg-slate-800/60 border border-slate-700/50 rounded-xl p-8 text-center">
          <Video className="w-10 h-10 text-gray-500 mx-auto mb-3" />
          <p className="text-sm text-gray-300">No webcam feeds reporting yet.</p>
          <p className="text-xs text-gray-500 mt-1">The vision module updates this list each tick.</p>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
          {webcams.map((webcam) => (
            <WebcamCard key={webcam.id} webcam={webcam} />
          ))}
        </div>
      )}
    </div>
  );
}

export default WebcamsPage;
