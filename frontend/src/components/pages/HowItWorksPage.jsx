import React from 'react';
import { Link } from 'react-router-dom';
import { Satellite, Sun, CloudSun, Camera, Moon, Map as MapIcon, Brain, Gauge } from 'lucide-react';
import usePageMeta, { SITE_URL } from '../../hooks/usePageMeta';
import { ContentPage, ContentSection, SubHeading, Faq, faqJsonLd, breadcrumbJsonLd } from '../ui/ContentPage';

const PATH = '/how-it-works';
const TITLE = 'How Our Aurora Forecast Works: Data & Northern Lights Score | Aurora Finder';
const DESCRIPTION =
  'How Aurora Finder builds its live aurora forecast for Rovaniemi and Lapland: NOAA solar wind and Kp index, FMI weather, all-sky cameras and a transparent northern lights score.';

const SOURCES = [
  {
    icon: Sun,
    name: 'NOAA Space Weather Prediction Center',
    what: 'Observed and forecast Kp index, real-time solar wind speed, density and Bz from the DSCOVR/ACE spacecraft at the L1 point, GOES X-ray flare data, and the OVATION aurora oval model.',
  },
  {
    icon: CloudSun,
    name: 'Finnish Meteorological Institute (FMI)',
    what: 'Ground weather observations for Rovaniemi: cloud cover, temperature, wind and visibility, from FMI’s open data service.',
  },
  {
    icon: CloudSun,
    name: 'Open-Meteo',
    what: 'Cloud-cover forecasts for tonight’s viewing window across Lapland, current weather for any other place you pick, and a backup when FMI data is missing.',
  },
  {
    icon: Camera,
    name: 'All-sky cameras and live webcams',
    what: 'All-sky cameras from Sodankylä Geophysical Observatory, the Swedish Institute of Space Physics in Kiruna and UiT’s Skibotn station, plus live webcams in Rovaniemi, Levi, Kilpisjärvi and Utsjoki.',
  },
  {
    icon: MapIcon,
    name: 'Satellite light-pollution data',
    what: 'VIIRS night-time light measurements, used to rate how dark the sky is at each place on the map (a Bortle-style dark-sky rating).',
  },
  {
    icon: Moon,
    name: 'Astronomy, calculated in-house',
    what: 'Sun elevation and darkness, moon phase and moonrise, and magnetic midnight, which together set tonight’s best viewing window.',
  },
];

const SCORE_PARTS = [
  { label: 'Geomagnetic activity (Kp index)', points: 50, width: 'w-1/2', colour: 'bg-emerald-400' },
  { label: 'Solar wind (Bz, speed, density)', points: 30, width: 'w-[30%]', colour: 'bg-purple-400' },
  { label: 'Clear sky (cloud cover)', points: 20, width: 'w-1/5', colour: 'bg-sky-400' },
];

const FAQ = [
  {
    q: 'How often is the aurora forecast updated?',
    a: 'Aurora Finder refreshes its data roughly every 50 seconds and pushes the update straight to your browser, so the dashboard always shows the latest solar wind, Kp index and cloud cover without reloading.',
  },
  {
    q: 'How accurate is the northern lights forecast?',
    a: 'Nobody can promise an aurora. Solar wind is measured about an hour upstream of Earth, so short-term changes are hard to predict. Our score tells you how good conditions are right now and tonight. Clear skies plus a strong score is your best chance, and the live cameras show whether it is actually happening.',
  },
  {
    q: 'Is the aurora forecast only for Rovaniemi?',
    a: 'Rovaniemi is the default, but you can pick other towns across Finnish Lapland, or use your own location, for a local score. The regional map compares viewing conditions for places across Finland at once.',
  },
  {
    q: 'Does Aurora Finder use AI?',
    a: 'Only in a small, bounded way. The aurora score is a fixed formula. An AI model (Claude, by Anthropic) may nudge it by at most 10 points when it spots something the formula misses, and the forecast works without it. There is also an optional AI assistant you can ask about tonight’s conditions.',
  },
  {
    q: 'Is Aurora Finder free?',
    a: 'Yes. The live aurora score, Kp index, weather and regional map are free for everyone. Short day, 3-day and week passes unlock extras such as the regional map forecast for later tonight, history charts and unlimited AI chat.',
  },
];

const JSON_LD = {
  '@context': 'https://schema.org',
  '@graph': [
    {
      '@type': 'WebApplication',
      name: 'Aurora Finder',
      url: `${SITE_URL}/`,
      applicationCategory: 'WeatherApplication',
      operatingSystem: 'Any (web browser)',
      description:
        'Real-time aurora borealis forecast for Rovaniemi and Finnish Lapland combining NOAA space weather, FMI weather, all-sky cameras and a transparent northern lights score.',
      offers: { '@type': 'Offer', price: '0', priceCurrency: 'EUR' },
      areaServed: { '@type': 'Place', name: 'Lapland, Finland' },
    },
    {
      '@type': 'Article',
      headline: 'How the Aurora Finder northern lights forecast works',
      description: DESCRIPTION,
      url: `${SITE_URL}${PATH}`,
      mainEntityOfPage: `${SITE_URL}${PATH}`,
      image: `${SITE_URL}/logo512.png`,
      inLanguage: 'en',
      keywords: 'aurora forecast, northern lights forecast, aurora score, Kp index, solar wind, Rovaniemi, Lapland',
      author: { '@type': 'Organization', name: 'Aurora Finder', url: `${SITE_URL}/` },
      publisher: { '@type': 'Organization', name: 'Aurora Finder', logo: { '@type': 'ImageObject', url: `${SITE_URL}/logo512.png` } },
    },
    breadcrumbJsonLd(SITE_URL, 'How it works', PATH),
    faqJsonLd(FAQ),
  ],
};

function HowItWorksPage() {
  usePageMeta({ title: TITLE, description: DESCRIPTION, path: PATH, jsonLd: JSON_LD });

  return (
    <ContentPage
      icon={Satellite}
      eyebrow="Aurora forecast · Under the hood"
      breadcrumb="How it works"
      title="How our aurora forecast works"
      intro="Aurora Finder turns raw space-weather and weather data into one plain question: are the northern lights worth stepping outside for, right now, above Rovaniemi and Lapland?"
    >
      <ContentSection id="what" title="What Aurora Finder does">
        <p>
          Seeing the aurora borealis depends on three things lining up: the Sun has to send enough
          energy, Earth’s magnetic field has to let it in, and the sky above you has to be dark and
          clear. Most aurora apps show you one of those. We combine all three into a single{' '}
          <strong>aurora score from 0 to 100</strong>, updated about every 50 seconds and pushed live to
          your screen.
        </p>
        <p>
          Around that score sits everything an aurora hunter checks before heading out: the Kp index and
          its forecast, solar wind charts, cloud cover, moonlight, tonight’s darkest hours, a regional
          map of the best viewing spots in Finland, and live cameras pointed at the sky.
        </p>
      </ContentSection>

      <ContentSection id="data" title="The data behind the northern lights forecast">
        <p>
          We use public, scientific data from the organisations that actually watch the Sun and the Arctic
          sky. Aurora Finder is independent and not affiliated with any of them.
        </p>
        <ul className="grid gap-3 sm:grid-cols-2">
          {SOURCES.map(({ icon: Icon, name, what }) => (
            <li key={name} className="rounded-xl bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-2 font-semibold text-gray-100">
                <Icon className="w-4 h-4 text-purple-300" aria-hidden="true" />
                {name}
              </p>
              <p className="text-sm text-gray-400">{what}</p>
            </li>
          ))}
        </ul>
      </ContentSection>

      <ContentSection id="score" title="How the aurora score is calculated">
        <p>
          The score is a fixed, transparent formula, so the same conditions always give the same number.
          It weighs three ingredients:
        </p>
        <ul className="space-y-3">
          {SCORE_PARTS.map(({ label, points, width, colour }) => (
            <li key={label} className="space-y-1">
              <p className="flex justify-between text-sm">
                <span className="text-gray-200">{label}</span>
                <span className="text-gray-400">up to {points} points</span>
              </p>
              <div className="h-2 rounded-full bg-slate-800">
                <div className={`h-2 rounded-full ${width} ${colour}`} />
              </div>
            </li>
          ))}
        </ul>

        <SubHeading>Why the solar wind weighs so much</SubHeading>
        <p>
          The Kp index is the classic aurora measure, but it is a three-hour average, so it lags behind
          what is happening. The solar wind’s magnetic direction, <strong>Bz</strong>, changes by the
          minute. When it turns strongly southward, the aurora can flare up long before Kp catches up. We
          give Bz the largest share of the solar-wind points for exactly that reason.
        </p>

        <SubHeading>Where AI fits in, and where it doesn’t</SubHeading>
        <p className="flex gap-3">
          <Brain className="w-5 h-5 flex-none text-purple-300 mt-0.5" aria-hidden="true" />
          <span>
            An AI model (Claude, by Anthropic) reviews the combined conditions every few minutes and may
            nudge the score by <strong>at most 10 points</strong> either way, for example when the trend
            is clearly building. The formula always comes first. If the AI is slow or unavailable, the
            adjustment is simply zero and the forecast carries on.
          </span>
        </p>
      </ContentSection>

      <ContentSection id="map" title="The regional aurora map">
        <p className="flex gap-3">
          <Gauge className="w-5 h-5 flex-none text-emerald-300 mt-0.5" aria-hidden="true" />
          <span>
            Rovaniemi is not always the best spot. The regional map scores towns and viewing points across
            Finland by combining three things: NOAA’s OVATION model of where the auroral oval is, the
            cloud-cover forecast for tonight’s viewing window, and satellite-measured light pollution.
            It shows you where to drive for the best northern lights, not just whether they are active.
          </span>
        </p>
      </ContentSection>

      <ContentSection id="cameras" title="Live sky cameras, checked automatically">
        <p>
          A forecast is a probability. A camera is proof. Aurora Finder shows research-grade all-sky
          cameras and live webcams from Lapland and northern Scandinavia. It also analyses their frames
          for the colour signatures of the aurora (green oxygen light especially), so you can see when the
          northern lights are actually showing up nearby.
        </p>
      </ContentSection>

      <ContentSection id="privacy" title="Your location and your data">
        <p>
          The forecast works without an account. If you choose “use my location”, we use it only to build
          that one local forecast and do not keep a history of where you looked. Read the details in our{' '}
          <Link to="/privacy" className="text-purple-300 hover:text-purple-200 underline">
            privacy policy
          </Link>
          .
        </p>
      </ContentSection>

      <ContentSection id="faq" title="Aurora forecast FAQ">
        <Faq items={FAQ} />
        <p className="pt-2">
          New to the aurora? Read{' '}
          <Link to="/northern-lights" className="text-purple-300 hover:text-purple-200 underline">
            the stories and science of the northern lights
          </Link>
          , or{' '}
          <Link to="/" className="text-purple-300 hover:text-purple-200 underline">
            open the live aurora dashboard
          </Link>
          . Planning a trip? See{' '}
          <Link to="/pricing" className="text-purple-300 hover:text-purple-200 underline">
            aurora passes
          </Link>
          .
        </p>
      </ContentSection>
    </ContentPage>
  );
}

export default HowItWorksPage;
