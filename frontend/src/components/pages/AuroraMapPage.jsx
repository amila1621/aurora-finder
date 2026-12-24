import React from 'react';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';

function AuroraMapPage({ tier, initialOffset }) {
  return <RegionalAuroraMap tier={tier} initialOffset={initialOffset} />;
}

export default AuroraMapPage;
