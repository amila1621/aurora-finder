import React from 'react';
import { Card, PassLink, Row, Rows } from './Card';
import { fmt, fmtInt, formatDayTime } from './format';

// The readings come from the L1 point, about 1.5M km upstream, so this wind has not reached Earth yet.
const L1_DISTANCE_KM = 1_500_000;

function arrivalNote(speed) {
  if (!(speed > 0)) return null;
  const minutes = Math.round(L1_DISTANCE_KM / speed / 60);
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return `Reaches Earth in about ${[hours && `${hours} h`, rest && `${rest} min`].filter(Boolean).join(' ')}`;
}

const TREND = { rising: 'Rising', falling: 'Falling', stable: 'Steady' };

/** `snapshot.space_weather.solar_wind`, `.xray` and `.flares`. Flare alerts are premium, and
 * `forecastLoaded` is false until the first premium snapshot arrives, when an empty list means nothing yet. */
function SolarWindWidget({ solarWind, xray, flares = [], locked = false, forecastLoaded = true }) {
  return (
    <Card title="Solar wind">
      <Rows>
        <Row label="Speed" note={arrivalNote(solarWind?.speed)}>{fmtInt(solarWind?.speed, ' km/s')}</Row>
        <Row label="Density">{fmt(solarWind?.density, 1, ' p/cm³')}</Row>
        <Row label="Total field (Bt)" note="10-min average">{fmt(solarWind?.bt, 1, ' nT')}</Row>
        <Row label="X-ray level" note={TREND[xray?.trend]}>{xray?.xray_class ? `Class ${xray.xray_class}` : '--'}</Row>
        {locked ? (
          <div className="flex flex-wrap items-center justify-between gap-x-3">
            <dt className="text-[15px]">Solar flare alerts</dt>
            <dd><PassLink /></dd>
          </div>
        ) : flares.length === 0 ? (
          <Row label="Solar flares">{forecastLoaded ? 'None recently' : '--'}</Row>
        ) : (
          flares.map((flare, i) => (
            <Row key={`${flare.flare_class}-${i}`} label={`Solar flare ${flare.flare_class}`} note="Estimated arrival">
              {formatDayTime(flare.estimated_arrival)}
            </Row>
          ))
        )}
      </Rows>
    </Card>
  );
}

export default SolarWindWidget;
