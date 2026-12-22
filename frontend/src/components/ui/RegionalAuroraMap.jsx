import React, { useEffect, useRef, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, Tooltip, LayersControl, LayerGroup, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import './RegionalAuroraMap.css';
import { useRegionalAurora } from '../../hooks/useRegionalAurora';
import { useRegionalAuroraForecast } from '../../hooks/useRegionalAuroraForecast';
import { WEBCAM_PINS } from '../../config/webcamPins';
import { TONE_HEX, TONE_TEXT, scoreTone, scoreWord } from '../../utils/conditions';
import { formatClockTime } from './format';
import { Card, Row, Rows } from './Card';
import ForecastTimeSlots from './ForecastTimeSlots';
import PremiumUpsellPopup from './PremiumUpsellPopup';
import ShareMapButton from './ShareMapButton';

// Every town on the map, Kemi to Utsjoki.
const LAPLAND = [[65.64, 20.6], [69.93, 29.2]];
const TILE_URL = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
const TILE_ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const VALID_OFFSETS = [0, 3, 6, 9, 12, 15, 18, 21, 24];

// A place that isn't dark yet always scores 0 (site_score.py's `is_dark` gate). It gets its own neutral dot, so
// that daylight doesn't read as bad conditions.
const NOT_DARK_COLOR = '#aeb7c2';
const GROUND = '#11161d';

const townName = (point) => point.city.split(',')[0];
const isDark = (point) => point.is_dark !== false;

export function mapTitle(points, when) {
  const dark = points.filter(isDark);
  if (points.length === 0) return 'Aurora map';
  if (dark.length === 0) return `Too light across Lapland ${when}`;
  const best = dark.reduce((a, b) => (b.score > a.score ? b : a));
  return best.score >= 45 ? `${townName(best)} looks best ${when}` : `Nowhere in Lapland is good ${when}`;
}

/**
 * Leaflet only notices window resizes, but this card also changes size with the cards beside it, and it starts
 * at zero size in whichever layout (phone or desktop) is hidden. So: show all of Lapland once there is a size.
 */
function FitToCard() {
  const map = useMap();
  const fitted = useRef(false);
  useEffect(() => {
    const observer = new ResizeObserver(() => {
      map.invalidateSize();
      if (fitted.current || !map.getSize().x) return;
      map.fitBounds(LAPLAND, { animate: false });
      fitted.current = true;
    });
    observer.observe(map.getContainer());
    return () => observer.disconnect();
  }, [map]);
  return null;
}

function TownPopup({ point }) {
  return (
    <Popup>
      <div className="text-sm">
        <strong>{townName(point)}</strong>
        <div>{isDark(point) ? `Map score ${point.score}, ${scoreWord(point.score)}` : 'Not dark enough yet'}</div>
        <div>Aurora chance overhead: {point.aurora_probability != null ? `${point.aurora_probability}%` : '--'}</div>
        <div>Cloud: {point.cloud_cover_pct != null ? `${point.cloud_cover_pct}%` : '--'}</div>
        <div>Light pollution: {point.light_pollution != null ? `${Math.round(point.light_pollution * 100)}%` : 'unknown'}</div>
      </div>
    </Popup>
  );
}

function PremiumLayers({ points }) {
  return (
    <LayersControl position="topright">
      <LayersControl.Overlay name="Cloud cover">
        <LayerGroup>
          {points
            .filter((p) => p.cloud_cover_pct != null)
            .map((p) => (
              <CircleMarker
                key={p.city}
                center={[p.lat, p.lon]}
                radius={18}
                pathOptions={{ stroke: false, fillColor: '#f0f1ec', fillOpacity: (p.cloud_cover_pct / 100) * 0.5 }}
              />
            ))}
        </LayerGroup>
      </LayersControl.Overlay>
      <LayersControl.Overlay name="Webcams">
        <LayerGroup>
          {WEBCAM_PINS.map((w) => (
            <CircleMarker
              key={w.id}
              center={[w.lat, w.lon]}
              radius={6}
              pathOptions={{ color: '#f0f1ec', weight: 2, fillColor: GROUND, fillOpacity: 1 }}
            >
              <Popup>Webcam: {w.name}</Popup>
            </CircleMarker>
          ))}
        </LayerGroup>
      </LayersControl.Overlay>
    </LayersControl>
  );
}

/**
 * Towns across Lapland as dots coloured by map score, with the five best listed beside them.
 *
 * `lockDrag` turns off one-finger panning, for a map inside a page that scrolls (zoom and dot taps still work).
 * `tier` gates the later time slots and the extra layers; the map of right now is always free.
 * `city` marks the place the rest of the page is about.
 */
function RegionalAuroraMap({ lockDrag = false, tier = 'free', initialOffset = 0, city }) {
  const { points, bestSpot, loading, error } = useRegionalAurora();
  const isPremium = tier === 'premium';
  const { snapshots } = useRegionalAuroraForecast(isPremium);
  const [selectedOffset, setSelectedOffset] = useState(VALID_OFFSETS.includes(initialOffset) ? initialOffset : 0);
  const [showUpsell, setShowUpsell] = useState(false);

  // No forecast (free, still loading, or that slot is missing) means the map shows now, and says so.
  const forecast = isPremium && selectedOffset ? snapshots.find((s) => s.hours_ahead === selectedOffset) : null;
  const shown = forecast ? forecast.points : points;
  const generatedAt = snapshots[0]?.generated_at ?? new Date().toISOString();
  const when = forecast ? `at ${formatClockTime(new Date(generatedAt).getTime() + selectedOffset * 3600_000)}` : 'right now';
  const top = shown.filter(isDark).sort((a, b) => b.score - a.score).slice(0, 5);

  const handleSlotSelect = (offset) => {
    if (!isPremium && offset !== 0) setShowUpsell(true);
    else setSelectedOffset(offset);
  };

  const shareUrl = `${window.location.origin}/?view=map${forecast ? `&offset=${selectedOffset}` : ''}`;
  const shareTitle = bestSpot
    ? `Aurora Finder: ${townName(bestSpot)} scores ${bestSpot.score} of 100 for aurora right now`
    : 'Aurora Finder: live aurora map for Lapland';

  return (
    <Card className="relative isolate">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold leading-tight">{mapTitle(shown, when)}</h2>
          <p className="mt-1 text-sm text-mute">Each dot is a town, coloured by its map score: cloud, city lights and how near the aurora is.</p>
        </div>
        <ShareMapButton url={shareUrl} title={shareTitle} />
      </div>

      {points.length === 0 ? (
        <p className="flex h-96 items-center justify-center text-sm text-mute">{loading ? 'Loading the map...' : error || 'No map data right now.'}</p>
      ) : (
        <div className="grid flex-1 gap-5 md:grid-cols-[minmax(0,1fr)_minmax(200px,28%)]">
          <div className="flex min-w-0 flex-col gap-3">
            <MapContainer
              bounds={LAPLAND}
              scrollWheelZoom={false}
              dragging={!lockDrag}
              className="aurora-map isolate min-h-[24rem] md:min-h-[33rem] w-full flex-1 rounded-md"
            >
              <FitToCard />
              <TileLayer attribution={TILE_ATTRIBUTION} url={TILE_URL} maxZoom={19} />
              {isPremium && <PremiumLayers points={shown} />}
              {shown.map((point) => {
                const current = point.city === city;
                return (
                  <CircleMarker
                    key={point.city}
                    center={[point.lat, point.lon]}
                    radius={current ? 11 : 8}
                    pathOptions={{
                      color: current ? '#f0f1ec' : GROUND,
                      weight: current ? 3 : 1.5,
                      fillColor: isDark(point) ? TONE_HEX[scoreTone(point.score)] : NOT_DARK_COLOR,
                      fillOpacity: 1,
                    }}
                  >
                    {current && (
                      <Tooltip permanent direction="right" offset={[10, 0]} className="place-label">
                        {townName(point)}
                      </Tooltip>
                    )}
                    <TownPopup point={point} />
                  </CircleMarker>
                );
              })}
            </MapContainer>
            <ForecastTimeSlots offsets={VALID_OFFSETS} generatedAt={generatedAt} value={forecast ? selectedOffset : 0} onSelect={handleSlotSelect} locked={!isPremium} />
          </div>

          <div>
            <h3 className="mb-4 text-[15px] font-bold">Highest map scores {when}</h3>
            {top.length > 0 ? (
              <Rows>
                {top.map((p) => (
                  <Row key={p.city} label={townName(p)} note={p.cloud_cover_pct != null ? `${p.cloud_cover_pct}% cloud` : null}>
                    <span className={TONE_TEXT[scoreTone(p.score)]}>{p.score}</span>
                  </Row>
                ))}
              </Rows>
            ) : (
              <p className="text-sm text-mute">Scores appear once it is dark. Grey dots are towns that are still too light.</p>
            )}
          </div>
        </div>
      )}

      {showUpsell && (
        <PremiumUpsellPopup
          title="See the map for later tonight"
          description="A pass shows the map up to 24 hours ahead, with cloud and webcam layers."
          onClose={() => setShowUpsell(false)}
        />
      )}
    </Card>
  );
}

export default RegionalAuroraMap;
