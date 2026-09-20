import { WEBCAMS, getWebcamMeta, mergeWebcams } from './webcams';
import { WEBCAM_PINS } from './webcamPins';

describe('mergeWebcams', () => {
  it('lists every configured webcam even when the snapshot has none', () => {
    const merged = mergeWebcams(undefined);
    expect(merged.map((w) => w.id)).toEqual(WEBCAMS.map((w) => w.id));
    expect(merged.every((w) => w.aurora_probability === null)).toBe(true);
  });

  it('merges detection data by id and keeps config order', () => {
    const observed = { id: 'kiruna-allsky', aurora_probability: 0.5, detected_colors: ['Green'], confidence: 0.8 };
    const merged = mergeWebcams([observed]);
    expect(merged.find((w) => w.id === 'kiruna-allsky')).toBe(observed);
    expect(merged.map((w) => w.id)).toEqual(WEBCAMS.map((w) => w.id));
  });

  it('appends ids the config does not know about', () => {
    const merged = mergeWebcams([{ id: 'new-cam', aurora_probability: 0.1, detected_colors: [], confidence: 0.7 }]);
    expect(merged[merged.length - 1].id).toBe('new-cam');
    expect(getWebcamMeta('new-cam').name).toBe('New Cam');
  });
});

describe('webcam config', () => {
  it('has unique ids and a url for every camera', () => {
    const ids = WEBCAMS.map((w) => w.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(WEBCAMS.every((w) => w.url && ['image', 'embed'].includes(w.type))).toBe(true);
  });

  it('pins every camera that has coordinates', () => {
    expect(WEBCAM_PINS).toHaveLength(WEBCAMS.filter((w) => w.lat != null && w.lon != null).length);
  });
});
