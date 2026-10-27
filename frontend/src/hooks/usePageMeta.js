import { useEffect } from 'react';

export const SITE_URL = 'https://aurorafinder.live';

// Tags in public/index.html that each content page overrides. The previous values are put back on
// unmount, so navigating back to the dashboard restores its own title/description/canonical.
const META_TAGS = [
  ['name', 'description', 'description'],
  ['property', 'og:title', 'title'],
  ['property', 'og:description', 'description'],
  ['property', 'og:url', 'url'],
  ['property', 'og:type', 'ogType'],
  ['name', 'twitter:title', 'title'],
  ['name', 'twitter:description', 'description'],
];

const JSON_LD_ID = 'page-json-ld';

function upsert(selector, create) {
  let el = document.head.querySelector(selector);
  const existed = Boolean(el);
  if (!el) {
    el = create();
    document.head.appendChild(el);
  }
  return [el, existed];
}

/**
 * Per-route <title>, description, canonical, Open Graph/Twitter tags and an optional JSON-LD block.
 * `path` is the route (e.g. "/northern-lights"); `jsonLd` is a plain object (use `@graph` for several).
 */
function usePageMeta({ title, description, path, jsonLd, ogType = 'article' }) {
  useEffect(() => {
    const url = `${SITE_URL}${path}`;
    const values = { title, description, url, ogType };
    const restore = [];

    const previousTitle = document.title;
    document.title = title;
    restore.push(() => {
      document.title = previousTitle;
    });

    META_TAGS.forEach(([attr, key, field]) => {
      const [el, existed] = upsert(`meta[${attr}="${key}"]`, () => {
        const meta = document.createElement('meta');
        meta.setAttribute(attr, key);
        return meta;
      });
      const previous = el.getAttribute('content');
      el.setAttribute('content', values[field]);
      restore.push(() => (existed ? el.setAttribute('content', previous) : el.remove()));
    });

    const [canonical, canonicalExisted] = upsert('link[rel="canonical"]', () => {
      const link = document.createElement('link');
      link.setAttribute('rel', 'canonical');
      return link;
    });
    const previousHref = canonical.getAttribute('href');
    canonical.setAttribute('href', url);
    restore.push(() => (canonicalExisted ? canonical.setAttribute('href', previousHref) : canonical.remove()));

    if (jsonLd) {
      const script = document.createElement('script');
      script.type = 'application/ld+json';
      script.id = JSON_LD_ID;
      script.textContent = JSON.stringify(jsonLd);
      document.head.appendChild(script);
      restore.push(() => script.remove());
    }

    return () => restore.reverse().forEach((fn) => fn());
    // jsonLd is a module-level constant on every page that uses this hook.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [title, description, path, ogType]);
}

export default usePageMeta;
