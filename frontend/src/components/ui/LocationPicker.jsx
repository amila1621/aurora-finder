import React from 'react';
import { ChevronDown, LocateFixed, Loader2, MapPin } from 'lucide-react';

const DEVICE_VALUE = '__device__';

/**
 * Header location control: a native <select> (so mobile gets the OS picker and keyboard /
 * screen-reader support comes free) styled like the old location chip. Lists the curated Finnish
 * places plus "Use my location". Purely presentational — the parent owns the selection.
 *
 * `currentCity` is the label of whatever the dashboard is showing right now; `defaultPlaceId` is
 * the place the backend tick serves (selecting it returns to the WebSocket feed).
 */
function LocationPicker({
  places,
  selection,
  defaultPlaceId,
  currentCity,
  loading,
  locating,
  onSelectDefault,
  onSelectPlace,
  onSelectDevice,
}) {
  let value = '';
  if (selection.kind === 'device') value = DEVICE_VALUE;
  else if (selection.kind === 'place') value = selection.id;
  else if (defaultPlaceId) value = defaultPlaceId;

  const handleChange = (event) => {
    const next = event.target.value;
    if (next === DEVICE_VALUE) onSelectDevice();
    else if (next === defaultPlaceId) onSelectDefault();
    else if (next) onSelectPlace(next);
  };

  const busy = loading || locating;
  const Icon = busy ? Loader2 : selection.kind === 'device' ? LocateFixed : MapPin;

  return (
    <div className="relative flex items-center bg-slate-800/60 rounded-lg border border-purple-400/45 focus-within:ring-2 focus-within:ring-purple-400/60">
      <Icon
        aria-hidden="true"
        className={`absolute left-2.5 w-3.5 h-3.5 text-purple-400 pointer-events-none ${busy ? 'animate-spin' : ''}`}
      />
      <select
        aria-label="Location"
        value={value}
        onChange={handleChange}
        disabled={locating}
        className="w-full appearance-none bg-transparent text-white text-xs font-medium truncate pl-8 pr-7 py-1.5 rounded-lg focus:outline-none cursor-pointer disabled:cursor-wait [&>option]:bg-slate-900 [&>option]:text-white"
      >
        {value === '' && <option value="">{currentCity || 'Locating...'}</option>}
        {value === DEVICE_VALUE && <option value={DEVICE_VALUE}>Your location</option>}
        <option value={DEVICE_VALUE}>{locating ? 'Locating…' : 'Use my location'}</option>
        {places.length > 0 && (
          <optgroup label="Finland">
            {places.map((place) => (
              <option key={place.id} value={place.id}>
                {place.name}
                {place.id === defaultPlaceId ? ' (default)' : ''}
              </option>
            ))}
          </optgroup>
        )}
      </select>
      <ChevronDown aria-hidden="true" className="absolute right-2 w-3.5 h-3.5 text-gray-400 pointer-events-none" />
    </div>
  );
}

export default LocationPicker;
