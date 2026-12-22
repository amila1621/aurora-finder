import React from 'react';
import { ChevronDown, Loader2 } from 'lucide-react';

const DEVICE_VALUE = '__device__';

/**
 * Header location control: a native <select> (so mobile gets the OS picker and keyboard /
 * screen-reader support comes free). Lists the curated Finnish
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

  return (
    <div className="relative">
      <select aria-label="Location" value={value} onChange={handleChange} disabled={locating} className="field cursor-pointer appearance-none truncate pr-8 disabled:cursor-wait">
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
      {busy ? (
        <Loader2 aria-hidden="true" className="pointer-events-none absolute right-2.5 top-3.5 h-4 w-4 animate-spin text-mute" />
      ) : (
        <ChevronDown aria-hidden="true" className="pointer-events-none absolute right-2.5 top-3.5 h-4 w-4 text-mute" />
      )}
    </div>
  );
}

export default LocationPicker;
