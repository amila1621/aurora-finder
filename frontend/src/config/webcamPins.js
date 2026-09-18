// Static mirror of the real-town coordinates in backend/app/modules/vision/webcam_config.py —
// used only by the regional map's webcam-pins layer. A static file rather than a fetched
// endpoint because these coordinates are permanent (real towns don't move); same reasoning as
// this project's existing `webcams.js` static mirror of webcam display metadata.
//
// Keyed to the backend's real ids (`lapland`, `rovaniemi`, `muonio-allsky`, `abisko-allsky`)
// — note these do NOT match `webcams.js`'s ids (`rovaniemi-skyline`, `nyrola-observatory`,
// `kilpisjarvi-north`), a pre-existing drift between that file and the backend config that
// this file doesn't attempt to fix, just avoids compounding.
//
// `lapland` is intentionally omitted: it's a generic regional label, not a specific town, so
// there's no single point to pin.
export const WEBCAM_PINS = [
  { id: 'rovaniemi', name: 'Rovaniemi, Finland', lat: 66.5, lon: 25.7 },
  { id: 'muonio-allsky', name: 'Muonio (All-Sky)', lat: 67.96, lon: 23.68 },
  { id: 'abisko-allsky', name: 'Abisko (All-Sky)', lat: 68.35, lon: 18.79 },
];

export default WEBCAM_PINS;
