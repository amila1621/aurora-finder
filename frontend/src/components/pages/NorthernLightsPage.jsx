import React from 'react';
import { Link } from 'react-router-dom';
import { Sparkles } from 'lucide-react';
import usePageMeta, { SITE_URL } from '../../hooks/usePageMeta';
import { ContentPage, ContentSection, SubHeading, Faq, faqJsonLd, breadcrumbJsonLd } from '../ui/ContentPage';

const PATH = '/northern-lights';
const TITLE = 'Northern Lights: Aurora Borealis Myths, Legends & Science | Aurora Finder';
const DESCRIPTION =
  'The northern lights explained: Finnish fox-fire and Sámi legends of the aurora borealis, the science of solar wind and the Kp index, and when to see the aurora in Lapland.';

const FAQ = [
  {
    q: 'What causes the northern lights?',
    a: 'The northern lights are caused by charged particles from the Sun — the solar wind — being steered by Earth’s magnetic field into the upper atmosphere near the poles. There they collide with oxygen and nitrogen 100–300 km up, and those gases release the energy as light.',
  },
  {
    q: 'Why is the aurora mostly green?',
    a: 'Green is the glow of oxygen atoms at roughly 100–150 km altitude, at a wavelength of 557.7 nm, which our eyes are especially sensitive to. Red comes from oxygen higher up (above about 200 km) and blue or purple edges come from nitrogen lower down.',
  },
  {
    q: 'When is the best time to see the northern lights in Finland?',
    a: 'In Finnish Lapland the aurora season runs from about late August to early April, when nights are dark enough. Activity often peaks around the September and March equinoxes, and the best hours are usually between 21:00 and 02:00 local time, on a clear night away from city lights.',
  },
  {
    q: 'What Kp index do I need to see the aurora in Rovaniemi?',
    a: 'Rovaniemi sits on the Arctic Circle, close to the auroral oval, so even a modest Kp of 2–3 can bring northern lights overhead or on the northern horizon. Clear skies and darkness usually matter more than a high Kp this far north.',
  },
  {
    q: 'What does “revontulet” mean?',
    a: 'Revontulet is the Finnish word for the northern lights. It means “fox fires”, from the folk tale of an arctic fox whose tail sweeps snow and sparks into the sky as it runs across the fells.',
  },
  {
    q: 'Can you hear the northern lights?',
    a: 'Sámi tradition and many observers describe crackling or clapping sounds during strong auroras. Scientists long dismissed this, but recordings made in Finland have suggested some sounds may form much lower in the atmosphere during intense geomagnetic activity. It is rare and still debated.',
  },
];

const JSON_LD = {
  '@context': 'https://schema.org',
  '@graph': [
    {
      '@type': 'Article',
      headline: 'Northern Lights: the stories and the science of the aurora borealis',
      description: DESCRIPTION,
      url: `${SITE_URL}${PATH}`,
      mainEntityOfPage: `${SITE_URL}${PATH}`,
      image: `${SITE_URL}/logo512.png`,
      inLanguage: 'en',
      about: [
        { '@type': 'Thing', name: 'Aurora borealis', sameAs: 'https://en.wikipedia.org/wiki/Aurora' },
        { '@type': 'Place', name: 'Lapland, Finland' },
      ],
      keywords: 'aurora, northern lights, aurora borealis, revontulet, Sámi aurora legends, Kp index, Lapland, Rovaniemi',
      author: { '@type': 'Organization', name: 'Aurora Finder', url: `${SITE_URL}/` },
      publisher: { '@type': 'Organization', name: 'Aurora Finder', logo: { '@type': 'ImageObject', url: `${SITE_URL}/logo512.png` } },
    },
    breadcrumbJsonLd(SITE_URL, 'Northern Lights', PATH),
    faqJsonLd(FAQ),
  ],
};

const COLOURS = [
  { swatch: 'bg-emerald-400', name: 'Green', detail: 'Oxygen, ~100–150 km. The classic aurora colour.' },
  { swatch: 'bg-rose-500', name: 'Red', detail: 'Oxygen above ~200 km. Crowns strong storms.' },
  { swatch: 'bg-violet-400', name: 'Pink & violet', detail: 'Nitrogen, low fringes during fast-moving displays.' },
  { swatch: 'bg-sky-400', name: 'Blue', detail: 'Ionised nitrogen, often in sunlit upper curtains.' },
];

function NorthernLightsPage() {
  usePageMeta({ title: TITLE, description: DESCRIPTION, path: PATH, jsonLd: JSON_LD });

  return (
    <ContentPage
      icon={Sparkles}
      eyebrow="Aurora borealis · Stories & science"
      breadcrumb="Northern Lights"
      title="Northern Lights: the stories and the science of the aurora"
      intro="Long before anyone measured the solar wind, people under the Arctic sky gave the aurora a name, a voice and a temper. Here is the aurora borealis twice over: as legend, and as physics."
    >
      <nav aria-label="On this page" className="flex flex-wrap justify-center gap-2 text-xs">
        {[
          ['#legends', 'Legends'],
          ['#science', 'Science'],
          ['#colours', 'Colours'],
          ['#seeing', 'When to see it'],
          ['#faq', 'FAQ'],
        ].map(([href, label]) => (
          <a key={href} href={href} className="rounded-full border border-slate-700 px-3 py-1 text-gray-300 hover:border-purple-400 hover:text-white">
            {label}
          </a>
        ))}
      </nav>

      <ContentSection id="legends" kicker="Part one" title="Aurora legends from the far North">
        <p>
          Every culture that lives beneath the auroral oval has a story for the northern lights. Some are
          playful, some are warnings, and they reveal how people made sense of a sky that moves.
        </p>

        <SubHeading>Finland: revontulet, the fox fires</SubHeading>
        <p>
          The Finnish word for the aurora is <strong>revontulet</strong>, “fox fires”. In the old tale an
          arctic fox races across the snowy fells of Lapland, and its tail brushes the drifts so hard that
          sparks and snow fly up into the night and hang there, burning green. Some tellers say the fox
          is running for its life, others that it simply runs for joy. Either way, every time you see an
          arc rippling over a frozen lake near Rovaniemi, the fox has just passed by.
        </p>

        <SubHeading>Sámi: guovssahas, the lights you do not tease</SubHeading>
        <p>
          For the Sámi, the Indigenous people of northern Finland, Norway, Sweden and Russia’s Kola
          Peninsula, the aurora (<strong>guovssahas</strong> in North Sámi) was not decoration. In many
          Sámi traditions the lights were treated with caution and respect. Children were told not to
          wave, whistle, sing or <em>yoik</em> at them, because the lights could notice you, come down and
          take you away. Some traditions linked the aurora with the souls of the dead. People covered
          their heads and stayed quiet indoors on bright nights. It is a different way of looking at
          the sky: the northern lights as something that watches back.
        </p>

        <SubHeading>Norse and Scandinavian traditions</SubHeading>
        <p>
          One of the oldest written Norse descriptions of the aurora is in the Norwegian{' '}
          <em>Konungs skuggsjá</em> (“The King’s Mirror”, around 1250). Its author guessed that the
          lights might be fire around the ice-ringed edge of the world, or sunlight reflected from below
          the horizon. Later popular retellings linked the lights to the Bifröst bridge or to the
          shining armour of the Valkyries. Those tellings are more modern romance than recorded myth,
          but they are a lovely image all the same.
        </p>

        <SubHeading>Inuit, Scottish and other stories</SubHeading>
        <p>
          In several Inuit traditions across Greenland, Canada and Alaska, the aurora is the spirits of
          the dead playing a ball game across the sky. In Scotland the northern lights are{' '}
          <strong>na fir chlis</strong>, the “Merry Dancers”. And the scientific name itself is a myth:{' '}
          <strong>aurora borealis</strong>, usually credited to Galileo in 1619, joins Aurora, the Roman
          goddess of the dawn, with Boreas, the Greek god of the north wind.
        </p>
      </ContentSection>

      <ContentSection id="science" kicker="Part two" title="The science of the aurora borealis">
        <p>
          The real story begins about 150 million kilometres away. The Sun constantly sheds a stream of
          charged particles, the <strong>solar wind</strong>, travelling at 300–800 km per second. Bursts
          of it, such as coronal mass ejections and high-speed streams from coronal holes, reach Earth in
          anything from a day to four days.
        </p>

        <SubHeading>Earth’s magnetic shield and the auroral oval</SubHeading>
        <p>
          Earth’s magnetic field, the <strong>magnetosphere</strong>, deflects most of that wind. When
          the magnetic field carried by the solar wind points southward (a negative <strong>Bz</strong>),
          it can connect with Earth’s field and pour energy in. Particles are funnelled along field
          lines towards the poles, into a ring around each magnetic pole called the{' '}
          <strong>auroral oval</strong>. Finnish Lapland, Rovaniemi included, lies right beneath its
          southern edge, which is why the northern lights are seen so often here.
        </p>

        <SubHeading>From particles to light</SubHeading>
        <p>
          Electrons racing down those field lines collide with oxygen and nitrogen in the upper
          atmosphere, between roughly 100 and 300 km up. The collisions excite the gas, and as it relaxes
          it gives off light at precise colours, the same principle as a neon sign. The aurora australis
          over Antarctica is the same process, mirrored in the southern hemisphere.
        </p>

        <SubHeading>Measuring it: the Kp index and the solar cycle</SubHeading>
        <p>
          Scientists track geomagnetic activity with the <strong>Kp index</strong>, a 0–9 scale updated
          every three hours. Kp 0–2 is quiet, 4 is active and 5 or more is a geomagnetic storm, when the
          aurora can push far south. Over about 11 years the Sun swings between solar minimum and solar
          maximum. Solar Cycle 25 peaked around 2024–2025, and the years just after a maximum are still
          known for powerful storms.
        </p>
        <p>
          The study of the aurora has a strong Nordic history. In the 1740s Anders Celsius and Olof
          Hiorter in Uppsala noticed that compass needles twitched during aurora displays. Around 1900
          the Norwegian physicist Kristian Birkeland recreated the aurora in his lab with a magnetised
          sphere, his “terrella”. The great Carrington Event of 1859 painted auroras as far south as the
          Caribbean.
        </p>
      </ContentSection>

      <ContentSection id="colours" title="What the colours of the northern lights mean">
        <ul className="grid sm:grid-cols-2 gap-3">
          {COLOURS.map(({ swatch, name, detail }) => (
            <li key={name} className="flex gap-3 rounded-xl bg-slate-950/60 p-3">
              <span className={`mt-1 h-3 w-3 flex-none rounded-full ${swatch}`} aria-hidden="true" />
              <span>
                <strong className="text-gray-100">{name}</strong>
                <span className="block text-gray-400 text-sm">{detail}</span>
              </span>
            </li>
          ))}
        </ul>
        <p className="text-sm text-gray-400">
          Cameras often show stronger colours than your eyes do: our night vision is poor at colour, so a
          faint aurora can look grey-white until it brightens.
        </p>
      </ContentSection>

      <ContentSection id="seeing" title="When and where to see the northern lights in Finland">
        <ul className="list-disc pl-5 space-y-2">
          <li>
            <strong className="text-gray-100">Season:</strong> late August to early April, whenever the
            sky is properly dark. The midnight sun hides the aurora in summer.
          </li>
          <li>
            <strong className="text-gray-100">Time of night:</strong> often 21:00–02:00, around magnetic
            midnight, though strong displays can start at dusk.
          </li>
          <li>
            <strong className="text-gray-100">Clear skies first:</strong> clouds are the most common
            reason for a missed aurora. A modest Kp under a clear sky beats a storm under cloud.
          </li>
          <li>
            <strong className="text-gray-100">Get away from light:</strong> a short drive out of
            Rovaniemi, to a lake shore or a fell top with an open northern horizon, makes a big difference.
          </li>
          <li>
            <strong className="text-gray-100">Be patient:</strong> the aurora comes in waves. A quiet
            arc can explode into dancing curtains within minutes, then fade again.
          </li>
        </ul>
        <p>
          That is what Aurora Finder does for you, live. The{' '}
          <Link to="/" className="text-purple-300 hover:text-purple-200 underline">
            aurora forecast dashboard
          </Link>{' '}
          combines the Kp index, solar wind, cloud cover and darkness into one score for Rovaniemi and
          towns across Lapland.{' '}
          <Link to="/how-it-works" className="text-purple-300 hover:text-purple-200 underline">
            See how our aurora forecast works
          </Link>
          .
        </p>
      </ContentSection>

      <ContentSection id="faq" title="Northern lights FAQ">
        <Faq items={FAQ} />
      </ContentSection>
    </ContentPage>
  );
}

export default NorthernLightsPage;
