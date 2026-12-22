import React, { useCallback, useState } from 'react';
import { Camera, Play } from 'lucide-react';
import { getWebcamMeta } from '../../config/webcams';
import useRefreshingSrc from '../../hooks/useRefreshingSrc';
import WebcamModal from './WebcamModal';

/** How sure the camera check has to be before we say there is aurora on camera. */
const DETECTED = 0.4;

export const seesAurora = (webcam) => webcam.aurora_probability >= DETECTED;

function statusText(webcam, isEmbed) {
  if (isEmbed) return 'Live video';
  if (webcam.aurora_probability === null || webcam.aurora_probability === undefined) return 'No detection now';
  return `${Math.round(webcam.aurora_probability * 100)}% aurora`;
}

/**
 * One webcam; clicking it opens the full-size view in `WebcamModal`. `webcam` is a snapshot entry (or a
 * null-detection placeholder from `mergeWebcams`), so nothing is analysed here.
 *
 * `variant`: 'tile' (picture and name), 'large' (the camera that sees aurora now) or 'link' (name only, for
 * streams that have no picture to show).
 */
function WebcamCard({ webcam, variant = 'tile' }) {
  const meta = getWebcamMeta(webcam.id);
  const isEmbed = meta.type === 'embed';
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  const src = useRefreshingSrc(variant === 'link' ? null : isEmbed ? meta.still : meta.url);
  const [failedSrc, setFailedSrc] = useState(null);
  const failed = !src || failedSrc === src;
  const modal = open && <WebcamModal webcam={webcam} meta={meta} onClose={close} />;

  if (variant === 'link') {
    return (
      <>
        <button type="button" onClick={() => setOpen(true)} aria-label={`Open ${meta.name}`} className="link min-h-[44px] text-[15px]">
          {meta.name.split(',')[0]}
        </button>
        {modal}
      </>
    );
  }

  return (
    <>
      <button type="button" onClick={() => setOpen(true)} aria-label={`Open ${meta.name}`} className={`group block w-full min-w-0 text-left ${variant === 'large' ? 'col-span-2 row-span-2' : ''}`}>
        <span className="relative block aspect-[5/4] overflow-hidden rounded-md bg-ground">
          {!failed ? (
            <img
              src={src}
              alt=""
              className="h-full w-full object-cover transition-opacity group-hover:opacity-85"
              loading="lazy"
              referrerPolicy="no-referrer"
              onError={() => setFailedSrc(src)}
              onLoad={(e) => e.target.naturalWidth <= 120 && setFailedSrc(src)}
            />
          ) : (
            <span className="absolute inset-0 flex items-center justify-center text-mute">
              {isEmbed ? <Play className="h-6 w-6" /> : <Camera className="h-6 w-6" />}
            </span>
          )}
        </span>
        <span className="mt-2 block truncate text-[15px] font-semibold">{meta.name}</span>
        <span className={`block text-[13px] ${seesAurora(webcam) ? 'font-semibold text-good' : 'text-mute'}`}>{statusText(webcam, isEmbed)}</span>
      </button>
      {modal}
    </>
  );
}

export default WebcamCard;
