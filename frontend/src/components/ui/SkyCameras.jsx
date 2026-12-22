import React from 'react';
import { Card } from './Card';
import WebcamCard, { seesAurora } from './WebcamCard';
import { getWebcamMeta, mergeWebcams } from '../../config/webcams';

/**
 * All cameras. When one of the analysed all-sky cameras sees aurora, it moves to the top with a large picture.
 * Streams without a trustworthy still are listed by name.
 */
function SkyCameras({ snapshot }) {
  const webcams = mergeWebcams(snapshot?.webcams);
  const featured = webcams
    .filter(seesAurora)
    .sort((a, b) => b.aurora_probability - a.aurora_probability)[0];
  const isVideoOnly = ({ id }) => {
    const meta = getWebcamMeta(id);
    return meta.type === 'embed' && !meta.still;
  };
  const videoOnly = webcams.filter(isVideoOnly);
  const pictures = webcams.filter((w) => w !== featured && !isVideoOnly(w));

  return (
    <Card title={featured ? 'Aurora on camera now' : 'The sky right now'}>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {featured && <WebcamCard key={featured.id} webcam={featured} variant="large" />}
        {pictures.map((webcam) => (
          <WebcamCard key={webcam.id} webcam={webcam} />
        ))}
      </div>
      <div className="mt-auto flex flex-wrap items-center gap-x-5 border-t border-line pt-1.5">
        <span className="text-sm text-mute">Video only:</span>
        {videoOnly.map((webcam) => (
          <WebcamCard key={webcam.id} webcam={webcam} variant="link" />
        ))}
      </div>
    </Card>
  );
}

export default SkyCameras;
