import React from 'react';
import { Loader2, Activity } from 'lucide-react';

/** Full-screen loading state shown until the first DashboardSnapshot arrives. */
function LoadingScreen({ message = 'Connecting to Aurora Finder...' }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 flex items-center justify-center">
      <div className="text-center space-y-4">
        <div className="flex items-center justify-center gap-2">
          <Activity className="w-8 h-8 text-green-400" />
          <Loader2 className="w-8 h-8 text-purple-400 animate-spin" />
        </div>
        <p className="text-slate-400 text-sm">{message}</p>
      </div>
    </div>
  );
}

export default LoadingScreen;
