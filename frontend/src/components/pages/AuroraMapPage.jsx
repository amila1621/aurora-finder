import React from 'react';
import RegionalAuroraMap from '../ui/RegionalAuroraMap';

function AuroraMapPage({ tier, initialOffset, city }) {
  return (
    <div className="p-3">
      <RegionalAuroraMap tier={tier} initialOffset={initialOffset} city={city} />
    </div>
  );
}

export default AuroraMapPage;
