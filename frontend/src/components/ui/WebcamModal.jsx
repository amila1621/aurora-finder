import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Camera, X } from 'lucide-react';
import useRefreshingSrc from '../../hooks/useRefreshingSrc';

// Above Leaflet's panes and controls (up to z-index 1000).
const OVERLAY_Z = 'z-[2000]';

function Detection({ webcam }) {
  const unreachable = webcam.aurora_probability === null || webcam.aurora_probability === undefined;
  if (unreachable) {
    return (
      <p className="text-sm text-mute">
        No detection right now: the sky is still bright at this camera, or the feed is offline. Detection only runs
        after dark.
      </p>
    );
  }

  const pct = Math.round(webcam.aurora_probability * 100);
  const tone = pct >= 60 ? 'bg-good' : pct >= 30 ? 'bg-fair' : 'bg-off';
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-sm">
        <span className="text-ink/90">Aurora probability</span>
        <span className="font-bold text-ink">{pct}%</span>
      </div>
      <div className="w-full bg-ground rounded-full h-2 overflow-hidden">
        <div className={`h-full rounded-full ${tone}`} style={{ width: `${pct}%` }} />
      </div>
      <div className="flex flex-wrap items-center gap-1.5 text-sm text-mute">
        {webcam.detected_colors?.map((color) => (
          <span key={color} className="px-1.5 py-0.5 rounded bg-ground text-ink/90">
            {color}
          </span>
        ))}
        {webcam.confidence !== null && webcam.confidence !== undefined && (
          <span>Confidence {Math.round(webcam.confidence * 100)}%</span>
        )}
      </div>
    </div>
  );
}

/**
 * Full-size view of one webcam, opened from a card. Closes on Escape, a click outside the panel, or the close
 * button; locks page scroll while open and gives focus back to whatever opened it.
 */
function WebcamModal({ webcam, meta, onClose }) {
  const closeRef = useRef(null);
  const isEmbed = meta.type === 'embed';
  const imageSrc = useRefreshingSrc(isEmbed ? null : meta.url);
  const [failedSrc, setFailedSrc] = useState(null);
  const imageFailed = failedSrc === imageSrc;
  const titleId = `webcam-modal-title-${webcam.id}`;
  const detected = !isEmbed && webcam.aurora_probability >= 0.4;

  useEffect(() => {
    const opener = document.activeElement;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    closeRef.current?.focus();

    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKeyDown);

    return () => {
      document.removeEventListener('keydown', onKeyDown);
      document.body.style.overflow = previousOverflow;
      if (opener && typeof opener.focus === 'function') opener.focus();
    };
  }, [onClose]);

  return createPortal(
    <div
      className={`fixed inset-0 ${OVERLAY_Z} flex items-center justify-center bg-black/80 p-3 sm:p-6`}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="w-full max-w-5xl max-h-full overflow-y-auto bg-card rounded-[10px] border border-line "
      >
        <div className="flex items-start justify-between gap-3 px-4 py-3 border-b border-line">
          <div className="min-w-0">
            <h2 id={titleId} className="text-base font-bold text-ink flex items-center gap-2">
              <span className="truncate">{meta.name}</span>
              {detected && (
                <span className="text-sm font-semibold text-good flex-shrink-0">
                  Aurora now
                </span>
              )}
            </h2>
            {meta.location && <p className="text-sm text-mute">{meta.location}</p>}
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="p-1.5 rounded-lg text-ink/90 hover:text-ink hover:bg-white/10 flex-shrink-0"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {isEmbed ? (
          <div className="aspect-video bg-black">
            <iframe
              src={`${meta.url}${meta.url.includes('?') ? '&' : '?'}autoplay=1&mute=1&modestbranding=1&rel=0`}
              title={`Live view from ${meta.name}`}
              className="w-full h-full border-0"
              allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
              referrerPolicy="strict-origin-when-cross-origin"
              allowFullScreen
            />
          </div>
        ) : (
          <div className="bg-black flex items-center justify-center min-h-[12rem]">
            {imageSrc && !imageFailed ? (
              <img
                src={imageSrc}
                alt={`Latest sky view from ${meta.name}${meta.location ? `, ${meta.location}` : ''}`}
                className="w-full max-h-[70vh] object-contain"
                referrerPolicy="no-referrer"
                onError={() => setFailedSrc(imageSrc)}
              />
            ) : (
              <div className="text-center text-mute py-10">
                <Camera className="w-8 h-8 mx-auto mb-2" />
                <p className="text-sm">Feed unavailable</p>
              </div>
            )}
          </div>
        )}

        <div className="px-4 py-3 space-y-3">
          {!isEmbed && <Detection webcam={webcam} />}
          <p className="text-sm text-mute">
            {isEmbed ? 'Live stream, not analyzed.' : 'Refreshes every minute.'}
            {meta.credit ? ` Feed: ${meta.credit}.` : ''}
          </p>
        </div>
      </div>
    </div>,
    document.body
  );
}

export default WebcamModal;
