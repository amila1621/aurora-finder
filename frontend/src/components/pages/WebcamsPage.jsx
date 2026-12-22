import React from 'react';
import SkyCameras from '../ui/SkyCameras';

function WebcamsPage({ snapshot }) {
  return (
    <div className="p-3">
      <SkyCameras snapshot={snapshot} />
    </div>
  );
}

export default WebcamsPage;
