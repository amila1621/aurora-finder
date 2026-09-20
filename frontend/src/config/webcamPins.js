// Map pins for the regional map's webcam layer, derived from the webcam config so the two can't drift.
import { WEBCAMS } from './webcams';

export const WEBCAM_PINS = WEBCAMS.filter((w) => w.lat != null && w.lon != null).map((w) => ({
  id: w.id,
  name: w.name,
  lat: w.lat,
  lon: w.lon,
}));

export default WEBCAM_PINS;
