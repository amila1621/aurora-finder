import React from 'react';
import { Lock } from 'lucide-react';
import { Card } from './Card';
import KpGaugeWidget from './KpGaugeWidget';
import DarkSkyWidget from './DarkSkyWidget';
import { placeName } from '../../utils/conditions';

function SolarActivityCard({ snapshot, locked = false, onOpenHistory }) {
  const kp = snapshot?.space_weather?.kp;
  return (
    <Card title="Solar activity (Kp)" className="justify-between">
      <KpGaugeWidget kp={kp?.value} timeTag={kp?.time_tag} estimated={kp?.estimated} />
      {onOpenHistory && (
        <button type="button" onClick={onOpenHistory} className="link inline-flex min-h-[44px] items-center gap-1.5 self-center text-[15px]">
          {locked && <Lock className="h-3.5 w-3.5" aria-label="Requires a pass" />}
          See the last 24 hours
        </button>
      )}
      <div className="border-t border-line pt-4">
        <DarkSkyWidget darkSky={snapshot?.astronomy?.dark_sky} place={placeName(snapshot?.location)} />
      </div>
    </Card>
  );
}

export default SolarActivityCard;
