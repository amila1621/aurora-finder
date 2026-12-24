import React, { useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, LayersControl, LayerGroup } from 'react-leaflet';
import { MapPin, Loader2, AlertCircle, Star, Sun } from 'lucide-react';
import 'leaflet/dist/leaflet.css';
import './RegionalAuroraMap.css';
import { useRegionalAurora } from '../../hooks/useRegionalAurora';
import { useRegionalAuroraForecast } from '../../hooks/useRegionalAuroraForecast';
import { WEBCAM_PINS } from '../../config/webcamPins';
import { scoreStatus } from './format';
import ForecastTimeSlots from './ForecastTimeSlots';
import PremiumUpsellPopup from './PremiumUpsellPopup';
import ShareMapButton from './ShareMapButton';

const CENTER = [67.5, 24];
const DEFAULT_ZOOM = 5;

// Standard OpenStreetMap tiles, inverted to dark via CSS (see
// RegionalAuroraMap.css's `.leaflet-tile` filter) to match the dashboard's
// dark slate/purple theme. Free dark-tile providers (e.g. CartoDB) require
// an API key now, so a CSS filter on the normal free/keyless tiles is the
// more robust choice for a self-hosted app with no map API key configured.
const TILE_URL = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
const TILE_ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

// Leaflet markers need a real CSS color, not a Tailwind class — kept in sync
// with format.js's scoreStatus() thresholds/labels, using the same shades
// the rest of the app already uses for those statuses.
function scoreHexColor(score) {
  if (score === null || score === undefined) return '#94a3b8'; // slate-400
  if (score >= 70) return '#34d399'; // emerald-400
  if (score >= 45) return '#facc15'; // yellow-400
  if (score >= 20) return '#fb923c'; // orange-400
  return '#94a3b8'; // slate-400
}

// Distinct from every score color on purpose — a not-dark-enough point's score is always 0
// (see backend site_score.py's `is_dark` gate), but rendering it the same dim gray as a
// genuinely "very low, but still dark and technically viewable" point would hide *why* it's 0.
// Blue reads as "sky", not "bad conditions". Note this covers real daylight AND the twilight
// band above astronomical night's -18deg sun-elevation cutoff — right around dusk/dawn, most
// of a night's locations can legitimately still be above that line, not just at noon.
const TOO_BRIGHT_COLOR = '#38bdf8'; // sky-400

// Brand purple outline on every marker, regardless of score, ties the map's
// markers to the rest of the dashboard's purple-bordered card look.
const MARKER_STROKE = '#c084fc'; // purple-400

const VALID_OFFSETS = [0, 3, 6, 9, 12, 15, 18, 21, 24];

/**
 * Live site-comparison score per discovered Finnish town, plotted on a
 * Leaflet map. Embed inside the desktop dashboard, or render standalone.
 *
 * `lockDrag` turns off one-finger/mouse panning (zoom buttons, pinch and marker taps still work), for
 * placing the map inside a page that scrolls — otherwise a touch that lands on the map can't scroll it.
 *
 * `tier` gates the forecast time-slots + overlay layers (cloud cover, webcams) — the
 * current-moment map itself (`points`, from `useRegionalAurora`) stays free and unconditional
 * regardless of tier; premium only adds on top of it, never replaces the free render path.
 *
 * `fillHeight`: stretches the map to fill its parent's height instead of a fixed 24rem —
 * only safe when the parent chain actually resolves to a definite height (e.g.
 * DesktopDashboard's `h-full` card, where the row can be taller than the map's natural
 * content). Other callers (mobile HomePage, AuroraMapPage) have no such height context, so
 * this defaults off to keep their fixed-height behavior unchanged.
 */
function RegionalAuroraMap({ embedded = false, lockDrag = false, tier = 'free', initialOffset = 0, fillHeight = false }) {
  const { points, bestSpot, loading, error } = useRegionalAurora();
  const isPremium = tier === 'premium';
  const { snapshots } = useRegionalAuroraForecast(isPremium);
  const [selectedOffset, setSelectedOffset] = useState(
    VALID_OFFSETS.includes(initialOffset) ? initialOffset : 0
  );
  const [showUpsell, setShowUpsell] = useState(false);

  const activeSnapshot = isPremium ? snapshots.find((s) => s.hours_ahead === selectedOffset) : null;
  // Always falls back to the free "now" points — free users, loading states, and any offset
  // that hasn't arrived yet all render exactly what the map renders today.
  const displayPoints = activeSnapshot ? activeSnapshot.points : points;
  // Time-slot labels are pure client-side time math, so they're always real even for free
  // users who never fetch forecast data at all — falls back to the current moment.
  const slotsGeneratedAt = activeSnapshot?.generated_at ?? snapshots[0]?.generated_at ?? new Date().toISOString();

  const handleSlotSelect = (offset) => {
    if (!isPremium && offset !== 0) {
      setShowUpsell(true);
      return;
    }
    setSelectedOffset(offset);
  };

  const shareUrl = `${window.location.origin}/?view=map${
    isPremium && selectedOffset ? `&offset=${selectedOffset}` : ''
  }`;
  const shareTitle = bestSpot
    ? `Aurora Finder: ${bestSpot.city} scoring ${bestSpot.score}/100 for aurora right now`
    : 'Aurora Finder — live aurora map for Lapland';

  const mapSectionClass = fillHeight ? 'flex-1 min-h-0' : 'h-96';

  const content = (
    <div className={fillHeight ? 'relative h-full flex flex-col' : 'relative'}>
      <div className="flex items-center justify-between gap-2 px-4 pt-1 pb-1">
        {bestSpot ? (
          <p className="flex items-center gap-1.5 text-xs text-gray-300">
            <Star className="w-3.5 h-3.5 text-yellow-400 flex-shrink-0" />
            Best right now: <span className="font-semibold text-white">{bestSpot.city}</span> — score {bestSpot.score}
          </p>
        ) : (
          <span />
        )}
        <ShareMapButton url={shareUrl} title={shareTitle} />
      </div>

      {loading && points.length === 0 && (
        <div className={`${mapSectionClass} flex flex-col items-center justify-center gap-3 text-gray-300`}>
          <Loader2 className="w-8 h-8 animate-spin text-emerald-400" />
          <span className="text-sm">Loading regional aurora map...</span>
        </div>
      )}

      {!loading && error && points.length === 0 && (
        <div className={`${mapSectionClass} flex flex-col items-center justify-center gap-3 text-gray-300`}>
          <AlertCircle className="w-8 h-8 text-red-400" />
          <span className="text-sm">{error}</span>
        </div>
      )}

      {points.length > 0 && (
        <MapContainer
          center={CENTER}
          zoom={DEFAULT_ZOOM}
          scrollWheelZoom={false}
          dragging={!lockDrag}
          className={`aurora-map ${mapSectionClass}`}
          style={fillHeight ? { width: '100%' } : { height: '24rem', width: '100%' }}
        >
          {isPremium ? (
            <LayersControl position="topright">
              <LayersControl.BaseLayer checked name="Aurora map">
                <TileLayer attribution={TILE_ATTRIBUTION} url={TILE_URL} maxZoom={19} />
              </LayersControl.BaseLayer>
              <LayersControl.Overlay name="Cloud cover">
                <LayerGroup>
                  {displayPoints
                    .filter((p) => p.cloud_cover_pct != null)
                    .map((p) => (
                      <CircleMarker
                        key={`${p.city}-cloud`}
                        center={[p.lat, p.lon]}
                        radius={6}
                        pathOptions={{
                          color: 'transparent',
                          fillColor: '#94a3b8',
                          fillOpacity: p.cloud_cover_pct / 100,
                        }}
                      >
                        <Popup>
                          <div className="text-sm text-slate-100">
                            {p.city}: {p.cloud_cover_pct}% cloud cover
                          </div>
                        </Popup>
                      </CircleMarker>
                    ))}
                </LayerGroup>
              </LayersControl.Overlay>
              <LayersControl.Overlay name="Webcams">
                <LayerGroup>
                  {WEBCAM_PINS.map((w) => (
                    <CircleMarker
                      key={w.id}
                      center={[w.lat, w.lon]}
                      radius={8}
                      pathOptions={{ color: '#60a5fa', weight: 2, fillColor: '#3b82f6', fillOpacity: 0.9 }}
                    >
                      <Popup>
                        <div className="text-sm text-slate-100">{w.name}</div>
                      </Popup>
                    </CircleMarker>
                  ))}
                </LayerGroup>
              </LayersControl.Overlay>
            </LayersControl>
          ) : (
            // Free path: exactly the single unconditional tile layer, unchanged from before
            // this feature existed. No layers-control box, no toggles.
            <TileLayer attribution={TILE_ATTRIBUTION} url={TILE_URL} maxZoom={19} />
          )}
          {/* Deliberately no "Kp layer" toggle — Kp is one scalar for the whole region, not
              spatially varying, so there is nothing to toggle spatially; already surfaced
              elsewhere (KpGaugeWidget, KpForecastChart). Cloud cover + webcam pins are the
              two real spatial overlays. */}
          {displayPoints.map((point) => {
            const tooBright = point.is_dark === false;
            const status = scoreStatus(point.score);
            return (
              <CircleMarker
                key={point.city}
                center={[point.lat, point.lon]}
                radius={12}
                pathOptions={{
                  color: MARKER_STROKE,
                  weight: 2,
                  fillColor: tooBright ? TOO_BRIGHT_COLOR : scoreHexColor(point.score),
                  fillOpacity: 0.85,
                }}
              >
                <Popup>
                  <div className="text-sm text-slate-100">
                    <div className="font-bold text-white">{point.city}</div>
                    {tooBright ? (
                      <div className="flex items-center gap-1 text-sky-300">
                        <Sun className="w-3.5 h-3.5" /> Sky not dark enough to see aurora yet
                      </div>
                    ) : (
                      <div>
                        Score: {point.score} ({status.label})
                      </div>
                    )}
                    <div className="mt-1 space-y-0.5 text-xs text-slate-300">
                      <div>Aurora probability: {point.aurora_probability != null ? `${point.aurora_probability}%` : '--'}</div>
                      <div>Cloud cover: {point.cloud_cover_pct != null ? `${point.cloud_cover_pct}%` : '--'}</div>
                      <div>Light pollution: {point.light_pollution != null ? `${Math.round(point.light_pollution * 100)}%` : 'unknown'}</div>
                    </div>
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      )}

      {points.length > 0 && (
        <ForecastTimeSlots
          offsets={VALID_OFFSETS}
          generatedAt={slotsGeneratedAt}
          value={selectedOffset}
          onSelect={handleSlotSelect}
        />
      )}

      {showUpsell && (
        <PremiumUpsellPopup
          title="Aurora forecast is a premium feature"
          description="See the forecast up to 24h ahead, plus cloud cover & webcam layers on the map."
          onClose={() => setShowUpsell(false)}
        />
      )}
    </div>
  );

  if (embedded) return content;

  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center gap-3 mb-2">
        <MapPin className="w-7 h-7 text-emerald-400" />
        <h2 className="text-2xl font-bold">Aurora Map</h2>
        <span className="text-xs text-gray-400">Live scores across Lapland</span>
      </div>

      <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl border border-emerald-500/45 overflow-hidden">
        {content}
      </div>
    </div>
  );
}

export default RegionalAuroraMap;
