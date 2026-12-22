// Display metadata for every webcam. The backend snapshot's `webcams[]` only carries detection data for the
// "image" cameras it analyzes (id, aurora probability, colors, confidence) — it knows nothing about names,
// stream URLs or the display-only YouTube embeds. This file is the frontend's mirror of
// backend/app/modules/vision/webcam_config.py: keep the ids, coordinates and URLs in sync with it.
//
// type 'image' — `url` is a direct, periodically refreshed JPEG/PNG (also what the backend analyzes).
// type 'embed' — `url` is a YouTube live embed; shown click-to-play so a page of cameras isn't nine streams.
// `still` (embeds only) is YouTube's own frame of the stream. Set it only after checking that it keeps changing:
// Kilpisjärvi's is stuck on a photo from September 2025, so that camera is listed without a picture.
//
// Ordered by usefulness for the default location: Rovaniemi first, then north to south-east.

export const WEBCAMS = [
  {
    id: 'rovaniemi-apukka',
    name: 'Rovaniemi',
    location: 'Apukka Resort, Rovaniemi',
    credit: 'Apukka Resort',
    type: 'embed',
    url: 'https://www.youtube.com/embed/live_stream?channel=UC41lTeDc5XoWjVVfyZW7shA',
    lat: 66.58,
    lon: 26.01,
  },
  {
    id: 'levi-north',
    name: 'Levi, north view',
    location: 'Levi, Kittilä',
    credit: 'Starlapland',
    type: 'embed',
    url: 'https://www.youtube.com/embed/rKfecmmzzw0',
    still: 'https://i.ytimg.com/vi/rKfecmmzzw0/maxresdefault_live.jpg',
    lat: 67.82,
    lon: 24.86,
  },
  {
    id: 'sodankyla-allsky',
    name: 'Sodankylä all-sky',
    location: 'Sodankylä',
    credit: 'Sodankylä Geophysical Observatory',
    type: 'image',
    url: 'https://www.sgo.fi/Data/RealTime/Kuvat/UCL.jpg',
    lat: 67.37,
    lon: 26.63,
  },
  {
    id: 'kilpisjarvi-north',
    name: 'Kilpisjärvi, north view',
    location: 'Kilpisjärvi, Enontekiö',
    credit: 'Starlapland',
    type: 'embed',
    url: 'https://www.youtube.com/embed/ccTVAhJU5lg',
    lat: 69.05,
    lon: 20.8,
  },
  {
    id: 'utsjoki',
    name: 'Utsjoki',
    location: 'Utsjoki',
    credit: 'Aurora Holidays',
    type: 'embed',
    url: 'https://www.youtube.com/embed/live_stream?channel=UC7sG1cQ5TFIJarNQa2SSfGw',
    lat: 69.94,
    lon: 27.21,
  },
  {
    id: 'skibotn-allsky',
    name: 'Skibotn all-sky',
    location: 'Skibotn, Norway (near Kilpisjärvi)',
    credit: 'UiT The Arctic University of Norway',
    type: 'image',
    url: 'https://fox.phys.uit.no/ASC/Latest_ASC01.png',
    lat: 69.35,
    lon: 20.36,
  },
  {
    id: 'kiruna-allsky',
    name: 'Kiruna all-sky',
    location: 'Kiruna, Sweden (near Kolari and Pello)',
    credit: 'Swedish Institute of Space Physics',
    type: 'image',
    url: 'https://www.irf.se/alis/allsky/krn/latest_medium.jpeg',
    lat: 67.84,
    lon: 20.41,
  },
];

/** The camera behind the headline photo. */
export const HERO_CAMERA = {
  still: WEBCAMS.find((w) => w.id === 'levi-north').still,
  caption: 'Levi, looking north. Camera: Starlapland',
};

const BY_ID = Object.fromEntries(WEBCAMS.map((w) => [w.id, w]));

export function getWebcamMeta(id) {
  return (
    BY_ID[id] || {
      id,
      name: id
        .split(/[-_]/)
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
        .join(' '),
      location: '',
      credit: '',
      type: 'image',
      url: null,
    }
  );
}

/**
 * Every configured webcam, in config order, with the snapshot's detection data merged in by id. Cameras the
 * backend didn't report (the display-only embeds, or an image feed that is skipped in daylight) get null
 * detection fields, which the card renders as "no detection". Ids the backend reports that this file doesn't
 * know are appended, so a new backend camera still shows up with a generic label.
 */
export function mergeWebcams(snapshotWebcams) {
  const observed = new Map((snapshotWebcams ?? []).map((w) => [w.id, w]));
  const configured = WEBCAMS.map(
    (w) => observed.get(w.id) ?? { id: w.id, aurora_probability: null, detected_colors: [], confidence: null }
  );
  const extras = (snapshotWebcams ?? []).filter((w) => !BY_ID[w.id]);
  return [...configured, ...extras];
}

export default WEBCAMS;
