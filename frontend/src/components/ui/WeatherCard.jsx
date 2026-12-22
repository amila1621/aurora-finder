import React from 'react';
import { Navigation2 } from 'lucide-react';
import { Card, Row, Rows } from './Card';
import MoonIcon from './MoonIcon';
import { cloudTone, cloudWord, placeName } from '../../utils/conditions';
import { fmtInt, formatClockTime, windDirectionLabel } from './format';

/** Current weather as plain rows. `full` adds cloud, for pages that don't already show it elsewhere. */
function WeatherCard({ snapshot, full = false }) {
  const w = snapshot?.weather;
  const moon = snapshot?.astronomy?.moon;
  const place = placeName(snapshot?.location);
  const hasWind = w?.wind_direction_deg !== null && w?.wind_direction_deg !== undefined;

  return (
    <Card title={place ? `Weather in ${place}` : 'Weather'}>
      <Rows>
        <Row label="Temperature" note={w?.feels_like_c != null ? `Feels like ${fmtInt(w.feels_like_c, '°C')}` : null}>
          {fmtInt(w?.temperature_c, '°C')}
        </Row>
        {full && (
          <Row label="Cloud" note={cloudWord(w?.cloud_cover_pct)} tone={cloudTone(w?.cloud_cover_pct)}>
            {fmtInt(w?.cloud_cover_pct, '%')}
          </Row>
        )}
        <Row label="Wind" note={hasWind ? `From ${windDirectionLabel(w.wind_direction_deg)}` : null}>
          <span className="inline-flex items-center gap-1.5">
            {hasWind && (
              // Points where the wind blows to.
              <Navigation2 className="h-4 w-4" fill="currentColor" aria-hidden="true" style={{ transform: `rotate(${w.wind_direction_deg + 180}deg)` }} />
            )}
            {fmtInt(w?.wind_speed_kmh, ' km/h')}
          </span>
        </Row>
        {moon && (
          <Row label="Moon" note={moon.phase_name}>
            <span className="inline-flex items-center gap-1.5">
              <MoonIcon phase={moon.phase} /> {fmtInt(moon.illumination_pct, '% lit')}
            </span>
          </Row>
        )}
        {snapshot?.astronomy?.magnetic_midnight_local && (
          <Row label="Magnetic midnight" note="When the aurora is often strongest">
            {formatClockTime(snapshot.astronomy.magnetic_midnight_local)}
          </Row>
        )}
        <Row label="Visibility">{w?.visibility_m != null ? `${fmtInt(w.visibility_m / 1000)} km` : '--'}</Row>
        <Row label="Humidity and pressure">{fmtInt(w?.humidity_pct, '%')}, {fmtInt(w?.pressure_hpa, ' hPa')}</Row>
      </Rows>
    </Card>
  );
}

export default WeatherCard;
