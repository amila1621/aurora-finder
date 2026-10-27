import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import NorthernLightsPage from './NorthernLightsPage';
import HowItWorksPage from './HowItWorksPage';

function renderPage(Page) {
  return render(
    <MemoryRouter>
      <Page />
    </MemoryRouter>
  );
}

beforeEach(() => {
  document.head.innerHTML =
    '<title>Aurora Finder</title>' +
    '<meta name="description" content="dashboard description">' +
    '<link rel="canonical" href="https://aurorafinder.live/">';
});

test.each([
  [NorthernLightsPage, '/northern-lights', /northern lights/i],
  [HowItWorksPage, '/how-it-works', /aurora forecast/i],
])('%p sets its own SEO meta and JSON-LD', (Page, path, keyword) => {
  renderPage(Page);

  expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1);
  expect(document.title).toMatch(keyword);
  expect(document.querySelector('meta[name="description"]').content).toMatch(keyword);
  expect(document.querySelector('link[rel="canonical"]').href).toBe(`https://aurorafinder.live${path}`);
  expect(document.querySelector('meta[property="og:url"]').content).toBe(`https://aurorafinder.live${path}`);

  const graph = JSON.parse(document.getElementById('page-json-ld').textContent)['@graph'];
  const types = graph.map((node) => node['@type']);
  expect(types).toEqual(expect.arrayContaining(['Article', 'BreadcrumbList', 'FAQPage']));
});

test('FAQ structured data matches the questions shown on the page', () => {
  renderPage(NorthernLightsPage);
  const faq = JSON.parse(document.getElementById('page-json-ld').textContent)['@graph'].find(
    (node) => node['@type'] === 'FAQPage'
  );
  faq.mainEntity.forEach(({ name }) => expect(screen.getByText(name)).toBeInTheDocument());
});

test('leaving the page restores the dashboard meta', () => {
  const { unmount } = renderPage(HowItWorksPage);
  unmount();

  expect(document.title).toBe('Aurora Finder');
  expect(document.querySelector('meta[name="description"]').content).toBe('dashboard description');
  expect(document.querySelector('link[rel="canonical"]').getAttribute('href')).toBe('https://aurorafinder.live/');
  expect(document.querySelector('meta[property="og:url"]')).toBeNull();
  expect(document.getElementById('page-json-ld')).toBeNull();
});
