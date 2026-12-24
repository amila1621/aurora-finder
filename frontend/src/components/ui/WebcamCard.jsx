import React, { useCallback, useState } from 'react';
import { Camera, Maximize2, Play, Zap } from 'lucide-react';
import { getWebcamMeta } from '../../config/webcams';
import useRefreshingSrc from '../../hooks/useRefreshingSrc';
import WebcamModal from './WebcamModal';

// A YouTube video id in an embed URL gives a free thumbnail. Channel live embeds (`/embed/live_stream?...`)
// have no fixed video, so they get the placeholder.
function youtubeThumbnail(embedUrl) {
  const match = /\/embed\/(?!live_stream)([\w-]{11})/.exec(embedUrl || '');
  return match ? `https://i.ytimg.com/vi/${match[1]}/hqdefault.jpg` : null;
}

/**
 * One webcam as a small thumbnail tile; clicking it opens the full-size view in `WebcamModal`. `webcam` is a
 * snapshot entry (or a null-detection placeholder from `mergeWebcams`) — detection data already arrived
 * computed from the backend vision module, so nothing is analyzed here.
 */
function WebcamCard({ webcam }) {
  const meta = getWebcamMeta(webcam.id);
  const isEmbed = meta.type === 'embed';
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  const imageSrc = useRefreshingSrc(isEmbed ? null : meta.url);
  const thumbSrc = isEmbed ? youtubeThumbnail(meta.url) : imageSrc;
  const [failedSrc, setFailedSrc] = useState(null);
  const thumbFailed = !thumbSrc || failedSrc === thumbSrc;

  const unreachable = webcam.aurora_probability === null || webcam.aurora_probability === undefined;
  const probabilityPct = unreachable ? null : Math.round(webcam.aurora_probability * 100);
  const detected = !isEmbed && !unreachable && probabilityPct >= 40;
  const status = isEmbed ? 'Live stream' : unreachable ? 'No detection now' : `${probabilityPct}% aurora`;

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label={`Open ${meta.name}`}
        className="group w-full text-left bg-black/60 rounded-lg overflow-hidden border border-orange-400/45 hover:border-orange-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-orange-300 transition-colors"
      >
        <div className="h-24 relative bg-slate-900">
          {!thumbFailed ? (
            <img
              src={thumbSrc}
              alt=""
              className="w-full h-full object-cover"
              loading="lazy"
              referrerPolicy="no-referrer"
              onError={() => setFailedSrc(thumbSrc)}
            />
          ) : (
            <div className="absolute inset-0 flex items-center justify-center text-orange-300/70">
              {isEmbed ? <Play className="w-6 h-6" /> : <Camera className="w-5 h-5" />}
            </div>
          )}

          {isEmbed && !thumbFailed && (
            <div className="absolute inset-0 flex items-center justify-center bg-black/25 text-white/90">
              <Play className="w-6 h-6" />
            </div>
          )}
          {detected && (
            <span className="absolute top-1 right-1 text-[9px] bg-green-500/40 px-1.5 py-0.5 rounded border border-green-500/60 text-green-200 flex items-center gap-1">
              <Zap className="w-2.5 h-2.5" /> ACTIVE
            </span>
          )}
          <span className="absolute bottom-1 right-1 p-1 rounded bg-black/55 text-white/80 opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100 transition-opacity">
            <Maximize2 className="w-3 h-3" />
          </span>
        </div>

        <div className="px-2 py-1.5">
          <div className="text-[11px] font-medium text-orange-200 truncate">{meta.name}</div>
          <div className="text-[10px] text-gray-400 truncate">{status}</div>
        </div>
      </button>

      {open && <WebcamModal webcam={webcam} meta={meta} onClose={close} />}
    </>
  );
}

export default WebcamCard;
