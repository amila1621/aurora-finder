// Static display metadata for aurora webcams. The backend snapshot's
// `webcams[]` array only carries computed detection data (id, aurora
// probability, detected colors, confidence) — it has no notion of a display
// name or stream URL. This config maps a webcam `id` to that presentation
// metadata. Unknown ids (new webcams the vision module starts tracking that
// this file hasn't been updated for yet) fall back to a generic label so the
// UI never breaks on an unmapped id.

const WEBCAM_CONFIG = {
  'muonio-allsky': {
    name: 'Muonio All-Sky Camera',
    location: 'Muonio, Finland',
    url: null,
    type: 'image',
  },
  'rovaniemi-skyline': {
    name: 'Rovaniemi Skyline',
    location: 'Rovaniemi, Finland',
    url: null,
    type: 'image',
  },
  'nyrola-observatory': {
    name: 'Nyrölä Observatory',
    location: 'Nyrölä, Finland',
    url: null,
    type: 'image',
  },
  'kilpisjarvi-north': {
    name: 'Kilpisjärvi North View',
    location: 'Kilpisjärvi, Finland',
    url: null,
    type: 'image',
  },
};

export function getWebcamMeta(id) {
  return (
    WEBCAM_CONFIG[id] || {
      name: id
        .split(/[-_]/)
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
        .join(' '),
      location: '',
      url: null,
      type: 'image',
    }
  );
}

export default WEBCAM_CONFIG;
