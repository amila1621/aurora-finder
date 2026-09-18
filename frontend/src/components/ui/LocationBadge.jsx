import React from 'react';
import { MapPin } from 'lucide-react';

/**
 * Display-only location chip — `snapshot.location` currently is a single
 * fixed default from the backend (multi-location is future scope), so this
 * is just presentation, no fetch/selection logic.
 */
function LocationBadge({ location, compact = false }) {
  return (
    <div className={`flex items-center gap-1.5 bg-slate-800/60 rounded-lg border border-purple-400/45 ${compact ? 'px-2.5 py-1.5' : 'px-3 py-2'}`}>
      <MapPin className="w-3.5 h-3.5 text-purple-400 flex-shrink-0" />
      <span className={`text-white font-medium truncate ${compact ? 'text-xs' : 'text-sm'}`}>
        {location?.city || 'Locating...'}
      </span>
    </div>
  );
}

export default LocationBadge;
