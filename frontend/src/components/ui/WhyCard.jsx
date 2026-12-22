import React from 'react';
import { Card, PassLink, Row, Rows } from './Card';
import { bzTone, bzWord, cloudTone, cloudWord, kpTone, kpWord, verdict } from '../../utils/conditions';
import { fmt, fmtInt } from './format';

function darkness(astronomy) {
  if (!astronomy) return { value: '--', tone: 'none' };
  if (astronomy.is_astronomical_night) return { value: 'Fully dark', tone: 'good' };
  return astronomy.twilight_type === 'Daylight' ? { value: 'Daylight', tone: 'poor' } : { value: 'Twilight', tone: 'fair' };
}

function sunNote(elevation) {
  if (elevation === null || elevation === undefined) return null;
  return `Sun is ${Math.abs(Math.round(elevation))}° ${elevation < 0 ? 'below' : 'above'} the horizon`;
}

/**
 * What is behind the headline, one row per condition, then how the score was reached.
 * The AI adjustment is live for pass holders all night, and for free viewers only in the best viewing hours
 * (see dashboard/service.py::build_free_snapshot_dict), so a free viewer without it is offered the pass.
 * Other locations never get it (`isDefaultPlace`), so nothing is offered there.
 */
function WhyCard({ snapshot, tier, isDefaultPlace = true }) {
  const { aurora, astronomy, weather } = snapshot ?? {};
  const kp = snapshot?.space_weather?.kp?.value;
  const bz = snapshot?.space_weather?.solar_wind?.bz;
  const cloud = weather?.cloud_cover_pct;
  const sky = astronomy?.dark_sky;
  const dark = darkness(astronomy);
  const adjustment = aurora?.ai_adjustment ?? 0;

  return (
    <Card title={verdict(snapshot).reasonTitle}>
      <Rows>
        <Row label="Cloud" note={cloudWord(cloud)} tone={cloudTone(cloud)}>{fmtInt(cloud, '%')}</Row>
        <Row label="Solar activity" note={kpWord(kp)} tone={kpTone(kp)}>Kp {fmt(kp, 1)}</Row>
        <Row label="Magnetic field" note={bzWord(bz)} tone={bzTone(bz)}>{fmt(bz, 1, ' nT')}</Row>
        {sky && (
          <Row
            label="City lights"
            note={sky.is_visible ? `${sky.required_bortle} or darker is enough now` : `Needs ${sky.required_bortle} or darker now`}
            tone={sky.is_visible ? 'good' : 'poor'}
          >
            {sky.local_bortle} of 9
          </Row>
        )}
        <Row label="Darkness" note={sunNote(astronomy?.sun_elevation_deg)} tone={dark.tone}>{dark.value}</Row>
      </Rows>

      {aurora && (
        <div className="mt-auto border-t border-line pt-3.5 text-sm leading-normal text-mute">
          {aurora.ai_available ? (
            <p>
              The measurements give {aurora.base_score}.{' '}
              {adjustment === 0 ? 'The AI check agrees.' : `The AI check ${adjustment > 0 ? 'added' : 'took off'} ${Math.abs(adjustment)}.`}{' '}
              {aurora.ai_rationale}
            </p>
          ) : (
            <p>This score comes from the measurements alone.</p>
          )}
          {!aurora.ai_available && isDefaultPlace && tier !== 'premium' && <PassLink>Get the AI check all night</PassLink>}
          {aurora.confidence != null && <p className="mt-1">Confidence in the readings: {aurora.confidence}%</p>}
        </div>
      )}
    </Card>
  );
}

export default WhyCard;
