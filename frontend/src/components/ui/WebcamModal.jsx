import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Camera, X, Zap } from 'lucide-react';
import useRefreshingSrc from '../../hooks/useRefreshingSrc';

// Above Leaflet's panes and controls (up to z-index 1000).
const OVERLAY_Z = 'z-[2000]';

function Detection({ webcam }) {
  const unreachable = webcam.aurora_probability === null || webcam.aurora_probability === undefined;
  if (unreachable) {
    return (
      <p className="text-xs text-orange-300/80">
        No detection right now: the sky is still bright at this camera, or the feed is offline. Detection only runs
        after dark.
      </p>
    );
  }

  const pct = Math.round(webcam.aurora_probability * 100);
  const tone = pct >= 60 ? 'bg-green-400' : pct >= 30 ? 'bg-yellow-400' : 'bg-slate-500';
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-sm">
        <span className="text-gray-300">Aurora probability</span>
        <span className="font-bold text-white">{pct}%</span>
      </div>
      <div className="w-full bg-slate-700 rounded-full h-2 overflow-hidden">
        <div className={`h-full rounded-full ${tone}`} style={{ width: `${pct}%` }} />
      </div>
      <div className="flex flex-wrap items-center gap-1.5 text-xs text-gray-400">
        {webcam.detected_colors?.map((color) => (
          <span key={color} className="px-1.5 py-0.5 rounded bg-slate-700/60 text-gray-200">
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
        className="w-full max-w-5xl max-h-full overflow-y-auto bg-slate-900 rounded-xl border border-orange-400/45 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-3 px-4 py-3 border-b border-orange-400/35">
          <div className="min-w-0">
            <h2 id={titleId} className="text-base font-bold text-white flex items-center gap-2">
              <span className="truncate">{meta.name}</span>
              {detected && (
                <span className="text-[10px] bg-green-500/30 px-1.5 py-0.5 rounded border border-green-500/50 text-green-300 flex items-center gap-1 flex-shrink-0">
                  <Zap className="w-3 h-3" /> ACTIVE
                </span>
              )}
            </h2>
            {meta.location && <p className="text-xs text-gray-400">{meta.location}</p>}
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="p-1.5 rounded-lg text-gray-300 hover:text-white hover:bg-white/10 flex-shrink-0"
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
              <div className="text-center text-orange-300/70 py-10">
                <Camera className="w-8 h-8 mx-auto mb-2" />
                <p className="text-sm">Feed unavailable</p>
              </div>
            )}
          </div>
        )}

        <div className="px-4 py-3 space-y-3">
          {!isEmbed && <Detection webcam={webcam} />}
          <p className="text-[11px] text-gray-500">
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
