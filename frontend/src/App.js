import React, { useEffect, useState } from 'react';
import { Routes, Route, useSearchParams } from 'react-router-dom';

import { useAuth } from './context/AuthContext';
import { useDashboardSocket } from './hooks/useDashboardSocket';
import { locationQuery, useLocationSelection } from './hooks/useLocationSelection';
import { useLocationSnapshot } from './hooks/useLocationSnapshot';
import { usePlaces } from './hooks/usePlaces';

import HomePage from './components/pages/HomePage';
import WeatherPage from './components/pages/WeatherPage';
import HistoricalPage from './components/pages/HistoricalPage';
import WebcamsPage from './components/pages/WebcamsPage';
import AIAssistantPage from './components/pages/AIAssistantPage';
import AuroraMapPage from './components/pages/AuroraMapPage';
import DesktopDashboard from './components/pages/DesktopDashboard';
import LoginPage from './components/pages/LoginPage';
import PricingPage from './components/pages/PricingPage';
import CreatePasswordPage from './components/pages/CreatePasswordPage';
import PrivacyPage from './components/pages/PrivacyPage';
import TermsPage from './components/pages/TermsPage';
import ContactPage from './components/pages/ContactPage';
import NorthernLightsPage from './components/pages/NorthernLightsPage';
import HowItWorksPage from './components/pages/HowItWorksPage';

import TonightHero from './components/ui/TonightHero';
import LocationPicker from './components/ui/LocationPicker';
import ConnectionStatus from './components/ui/ConnectionStatus';
import MobileBottomNav from './components/ui/MobileBottomNav';
import LoadingScreen from './components/ui/LoadingScreen';
import TierBadge from './components/ui/TierBadge';
import AuthButton from './components/ui/AuthButton';
import Footer from './components/ui/Footer';
import ConsentBanner from './components/ui/ConsentBanner';
import PreviewBanner from './components/ui/PreviewBanner';
import UpcomingPassNotice from './components/ui/UpcomingPassNotice';
import usePremiumPreview from './hooks/usePremiumPreview';

const VALID_MAP_OFFSETS = [0, 3, 6, 9, 12, 15, 18, 21, 24];

// Phones show one page at a time (MobileBottomNav); 'historical' is the one page tablets and desktops use too.
function renderPage(currentPage, { snapshot, tier, metered, mapInitialOffset, chatLocation, onOpenHistory }) {
  switch (currentPage) {
    case 'weather':
      return <WeatherPage snapshot={snapshot} tier={tier} />;
    case 'webcams':
      return <WebcamsPage snapshot={snapshot} />;
    case 'map':
      return <AuroraMapPage tier={tier} initialOffset={mapInitialOffset} city={snapshot.location?.city} />;
    case 'ai':
      return <AIAssistantPage chatLocation={chatLocation} metered={metered} />;
    default:
      return (
        <HomePage
          snapshot={snapshot}
          tier={tier}
          mapInitialOffset={mapInitialOffset}
          isDefaultPlace={chatLocation === null}
          onOpenHistory={onOpenHistory}
        />
      );
  }
}

// The dashboard itself is always public — no login required, per the free-forever
// core-dashboard decision. Only individual premium widgets lock (see <Gated>).
function Dashboard() {
  const [searchParams] = useSearchParams();
  // A shared map link (`?view=map&offset=N`, see ShareMapButton) pre-selects the mobile map
  // tab and seeds its forecast offset. Read once on mount — the values only ever matter for
  // the initial render of a freshly-opened shared link, not for ongoing navigation.
  const [currentPage, setCurrentPage] = useState(() => (searchParams.get('view') === 'map' ? 'map' : 'home'));
  // Plain derived value, not state — RegionalAuroraMap only ever reads it once (its own
  // useState seeds from this prop on mount), so recomputing it each render is harmless.
  const parsedOffset = Number(searchParams.get('offset'));
  const mapInitialOffset = VALID_MAP_OFFSETS.includes(parsedOffset) ? parsedOffset : 0;
  const { token, tier: accountTier, initializing } = useAuth();
  // Free viewers see everything unlocked for the first 50s of a page load, then the premium widgets
  // lock. `tier` below is what the widgets render for; the header badge keeps the account's real tier.
  const preview = usePremiumPreview(accountTier, initializing);
  const tier = preview.active ? 'premium' : accountTier;
  // Single call to the one hook every page/widget consumes — no component
  // fetches anything itself.
  const { data: defaultSnapshot, connected, usingFallback } = useDashboardSocket(
    token,
    accountTier,
    preview.ticket
  );

  // The tick's location (Rovaniemi) arrives over the socket. Any other location is fetched from
  // /api/dashboard/at; until that first response lands, keep showing what we have, dimmed.
  const places = usePlaces();
  const { selection, locating, error: geoError, selectDefault, selectPlace, selectDevice } = useLocationSelection();
  const { data: locationSnapshot, loading: locationLoading, error: locationError } = useLocationSnapshot(selection, token, preview.ticket);
  const snapshot = locationSnapshot || defaultSnapshot;
  // Only send a location to the chat when the dashboard is really showing it — if that lookup failed
  // and Rovaniemi is on screen, the chat should talk about Rovaniemi too.
  const chatLocation = locationSnapshot ? locationQuery(selection) : null;
  const defaultPlaceId = places.find((p) => p.city === defaultSnapshot?.location?.city)?.id;

  // A remembered place the backend no longer knows about — fall back rather than error forever.
  const unknownPlace = locationError?.status === 404 && selection.kind === 'place';
  useEffect(() => {
    if (unknownPlace) selectDefault();
  }, [unknownPlace, selectDefault]);

  if (!snapshot) {
    return <LoadingScreen />;
  }

  const locationMessage =
    geoError ||
    (locationError && !locationSnapshot
      ? `Couldn't load conditions for that location, so you're seeing ${defaultSnapshot?.location?.city || 'the default location'}.`
      : locationError
        ? "Couldn't refresh this location just now — showing the last update."
        : null);

  const openPage = (page) => {
    setCurrentPage(page);
    window.scrollTo(0, 0);
  };
  const pageProps = {
    snapshot,
    tier,
    // The preview doesn't lift the chat limit, so this follows the account and not `tier`.
    metered: accountTier !== 'premium',
    mapInitialOffset,
    chatLocation,
    onOpenHistory: () => openPage('historical'),
  };

  return (
    <div className="flex min-h-screen flex-col bg-ground text-ink">
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center gap-x-3 gap-y-1 px-3 py-2.5 md:gap-x-5 md:px-8">
          <span className="whitespace-nowrap text-[17px] font-extrabold sm:text-xl">Aurora Finder</span>
          <div className="ml-auto min-w-0 max-w-[180px] flex-1 sm:ml-0 sm:max-w-[220px]">
            <LocationPicker
              places={places}
              selection={selection}
              defaultPlaceId={defaultPlaceId}
              currentCity={snapshot.location?.city}
              loading={locationLoading}
              locating={locating}
              onSelectDefault={selectDefault}
              onSelectPlace={selectPlace}
              onSelectDevice={selectDevice}
            />
          </div>
          <div className="order-last sm:order-none">
            <ConnectionStatus connected={connected} usingFallback={usingFallback} updatedAt={snapshot.generated_at} />
          </div>
          <div className="flex items-center gap-4 sm:ml-auto">
            <TierBadge tier={accountTier} />
            <AuthButton />
          </div>
        </div>
      </header>

      {preview.active && <PreviewBanner secondsLeft={preview.secondsLeft} />}
      <UpcomingPassNotice />

      {locationMessage && (
        <p role="status" className="border-b border-line bg-card px-4 py-2 text-sm">
          {locationMessage}
        </p>
      )}

      <main className={`flex-1 pb-20 transition-opacity md:pb-0 ${locationLoading ? 'opacity-50' : ''}`}>
        {currentPage === 'historical' ? (
          <HistoricalPage tier={tier} onBack={() => openPage('home')} />
        ) : (
          <>
            {/* Rendered once for both layouts, so the photo isn't downloaded twice. */}
            <div className={currentPage === 'home' ? '' : 'hidden md:block'}>
              <TonightHero snapshot={snapshot} tier={tier} />
            </div>
            <div className="hidden md:block">
              <DesktopDashboard {...pageProps} />
            </div>
            <div className="md:hidden">{renderPage(currentPage, pageProps)}</div>
          </>
        )}
        <Footer />
      </main>

      <MobileBottomNav currentPage={currentPage} onNavigate={openPage} />
    </div>
  );
}

function App() {
  return (
    <>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/pricing" element={<PricingPage />} />
        <Route path="/create-password" element={<CreatePasswordPage />} />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="/terms" element={<TermsPage />} />
        <Route path="/contact" element={<ContactPage />} />
        <Route path="/northern-lights" element={<NorthernLightsPage />} />
        <Route path="/how-it-works" element={<HowItWorksPage />} />
        <Route path="*" element={<Dashboard />} />
      </Routes>
      <ConsentBanner />
    </>
  );
}

export default App;
