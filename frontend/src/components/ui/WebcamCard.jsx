import React, { useEffect, useState } from 'react';
import { Video, Camera, Zap, Play } from 'lucide-react';
import { getWebcamMeta } from '../../config/webcams';

const IMAGE_REFRESH_MS = 60000;

/**
 * Renders one webcam: `webcam` is a snapshot entry (or a null-detection placeholder from `mergeWebcams`).
 * All detection data (aurora_probability / detected_colors / confidence) already arrived computed from the
 * backend vision module — no canvas analysis here. Image cameras show their latest frame, refreshed every
 * minute; embed cameras (YouTube live) load on click so a page of cameras isn't a page of autoplaying streams.
 */
function WebcamCard({ webcam }) {
  const meta = getWebcamMeta(webcam.id);
  const isEmbed = meta.type === 'embed';
  const [imgError, setImgError] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [refreshTick, setRefreshTick] = useState(() => Date.now());

  useEffect(() => {
    if (isEmbed || !meta.url) return undefined;
    const timer = setInterval(() => {
      setRefreshTick(Date.now());
      setImgError(false);
    }, IMAGE_REFRESH_MS);
    return () => clearInterval(timer);
  }, [isEmbed, meta.url]);

  const imageSrc = meta.url ? `${meta.url}${meta.url.includes('?') ? '&' : '?'}_=${refreshTick}` : null;
  const unreachable = webcam.aurora_probability === null || webcam.aurora_probability === undefined;
  const probabilityPct = unreachable ? null : Math.round(webcam.aurora_probability * 100);
  const detected = !unreachable && probabilityPct >= 40;

  return (
    <div className="bg-black/60 rounded-xl overflow-hidden border border-orange-400/45 flex flex-col">
      <div className="bg-orange-800/40 px-3 py-2 text-xs text-orange-200 border-b border-orange-400/35 flex justify-between items-center">
        <span className="font-medium truncate">{meta.name}</span>
        {!isEmbed && detected && (
          <span className="text-[9px] bg-green-500/30 px-1.5 py-0.5 rounded border border-green-500/50 text-green-300 flex items-center gap-1 flex-shrink-0">
            <Zap className="w-2.5 h-2.5" /> ACTIVE
          </span>
        )}
      </div>

      <div className="h-40 relative bg-slate-900">
        {isEmbed ? (
          playing ? (
            <iframe
              src={`${meta.url}${meta.url.includes('?') ? '&' : '?'}autoplay=1&mute=1&modestbranding=1&rel=0`}
              title={`Live view from ${meta.name}`}
              className="w-full h-full border-0"
              allow="autoplay; encrypted-media; picture-in-picture"
              referrerPolicy="strict-origin-when-cross-origin"
              allowFullScreen
            />
          ) : (
            <button
              type="button"
              onClick={() => setPlaying(true)}
              className="absolute inset-0 w-full h-full flex items-center justify-center text-orange-200 hover:text-white hover:bg-white/5 transition-colors"
              aria-label={`Play live view from ${meta.name}`}
            >
              <span className="text-center">
                <Play className="w-8 h-8 mx-auto mb-1" />
                <span className="text-[11px]">Play live stream</span>
              </span>
            </button>
          )
        ) : imageSrc && !imgError ? (
          <img
            src={imageSrc}
            alt={`Latest sky view from ${meta.name}${meta.location ? `, ${meta.location}` : ''}`}
            className="w-full h-full object-cover"
            loading="lazy"
            referrerPolicy="no-referrer"
            onError={() => setImgError(true)}
          />
        ) : (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center text-orange-300/70">
              <Camera className="w-6 h-6 mx-auto mb-1" />
              <p className="text-[11px]">Feed unavailable</p>
            </div>
          </div>
        )}
      </div>

      <div className="p-3 space-y-2">
        {meta.location && <div className="text-[11px] text-gray-400">{meta.location}</div>}
        {meta.credit && <div className="text-[10px] text-gray-500">Feed: {meta.credit}</div>}

        {isEmbed ? (
          <div className="text-xs text-gray-400 flex items-center gap-1.5">
            <Video className="w-3.5 h-3.5" /> Live stream, not analyzed
          </div>
        ) : unreachable ? (
          <div className="text-xs text-orange-300/80 flex items-center gap-1.5">
            <Video className="w-3.5 h-3.5" /> No detection now (daylight or feed offline)
          </div>
        ) : (
          <>
            <div className="flex items-center justify-between text-xs">
              <span className="text-gray-300">Aurora probability</span>
              <span className={`font-bold ${probabilityPct >= 60 ? 'text-green-400' : probabilityPct >= 30 ? 'text-yellow-400' : 'text-gray-300'}`}>
                {probabilityPct}%
              </span>
            </div>
            <div className="w-full bg-slate-700 rounded-full h-1.5 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-700 ${probabilityPct >= 60 ? 'bg-green-400' : probabilityPct >= 30 ? 'bg-yellow-400' : 'bg-slate-500'}`}
                style={{ width: `${probabilityPct}%` }}
              />
            </div>
            {webcam.detected_colors?.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {webcam.detected_colors.map((color) => (
                  <span key={color} className="text-[10px] px-1.5 py-0.5 rounded bg-slate-700/50 text-gray-300">{color}</span>
                ))}
              </div>
            )}
            {webcam.confidence !== null && webcam.confidence !== undefined && (
              <div className="text-[10px] text-gray-400">Confidence {Math.round(webcam.confidence * 100)}%</div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default WebcamCard;
