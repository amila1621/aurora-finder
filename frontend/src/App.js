import React, { useEffect, useState } from 'react';
import { Routes, Route, useSearchParams } from 'react-router-dom';
import { Activity } from 'lucide-react';

import { useAuth } from './context/AuthContext';
import { useDashboardSocket } from './hooks/useDashboardSocket';
import { locationQuery, useLocationSelection } from './hooks/useLocationSelection';
import { useLocationSnapshot } from './hooks/useLocationSnapshot';
import { usePlaces } from './hooks/usePlaces';

import HomePage from './components/pages/HomePage';
import AuroraPage from './components/pages/AuroraPage';
import WeatherPage from './components/pages/WeatherPage';
import CloudMoonPage from './components/pages/CloudMoonPage';
import SatellitePage from './components/pages/SatellitePage';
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

function renderPage(currentPage, snapshot, tier, mapInitialOffset, chatLocation) {
  switch (currentPage) {
    case 'home':
      return <HomePage snapshot={snapshot} tier={tier} mapInitialOffset={mapInitialOffset} />;
    case 'aurora':
      return <AuroraPage snapshot={snapshot} tier={tier} />;
    case 'weather':
      return <WeatherPage snapshot={snapshot} />;
    case 'clouds':
      return <CloudMoonPage snapshot={snapshot} />;
    case 'satellite':
      return <SatellitePage />;
    case 'historical':
      return <HistoricalPage tier={tier} />;
    case 'webcams':
      return <WebcamsPage snapshot={snapshot} />;
    case 'map':
      return <AuroraMapPage tier={tier} initialOffset={mapInitialOffset} />;
    case 'ai':
      return <AIAssistantPage chatLocation={chatLocation} />;
    default:
      return <HomePage snapshot={snapshot} tier={tier} mapInitialOffset={mapInitialOffset} />;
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
  const { data: defaultSnapshot, connected, usingFallback, lastUpdated } = useDashboardSocket(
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

  return (
    <div className="bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 text-white flex flex-col min-h-screen">
      <header className="bg-slate-900/75 backdrop-blur-md border-b border-purple-500/35 flex-shrink-0 relative z-[9999]">
        {/* Phones: the controls row below is too tight for a wordmark, so branding gets its own row. */}
        <div className="sm:hidden flex items-center gap-2 px-3 pt-2">
          <img src={`${process.env.PUBLIC_URL}/logo192.png`} alt="" className="w-7 h-7 rounded-lg" />
          <span className="text-base font-bold bg-gradient-to-r from-green-400 to-purple-400 bg-clip-text text-transparent whitespace-nowrap">
            Aurora Finder
          </span>
          <span className="ml-auto text-[11px] text-gray-400 whitespace-nowrap">Live aurora forecast</span>
        </div>

        <div className="flex items-center gap-3 px-3 py-2">
          <div className="hidden sm:flex items-center gap-2 flex-shrink-0">
            <Activity className="w-5 h-5 text-green-400" />
            <span className="text-sm font-bold bg-gradient-to-r from-green-400 to-purple-400 bg-clip-text text-transparent whitespace-nowrap">
              Aurora Finder
            </span>
          </div>

          <div className="flex-1 min-w-0 max-w-[220px] sm:max-w-xs">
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

          <ConnectionStatus connected={connected} usingFallback={usingFallback} lastUpdated={lastUpdated} />

          <div className="flex items-center gap-3 flex-shrink-0 ml-auto">
            <TierBadge tier={accountTier} />
            <AuthButton />
          </div>
        </div>
      </header>

      {preview.active && <PreviewBanner secondsLeft={preview.secondsLeft} />}
      <UpcomingPassNotice />

      {locationMessage && (
        <p role="status" className="bg-amber-500/15 border-b border-amber-500/35 text-amber-200 text-xs px-3 py-1.5">
          {locationMessage}
        </p>
      )}

      <main className={`flex-1 overflow-auto pb-20 md:pb-1 transition-opacity ${locationLoading ? 'opacity-50' : ''}`}>
        <div className="hidden md:block">
          <DesktopDashboard snapshot={snapshot} tier={tier} mapInitialOffset={mapInitialOffset} chatLocation={chatLocation} />
        </div>
        <div className="md:hidden">
          {renderPage(currentPage, snapshot, tier, mapInitialOffset, chatLocation)}
        </div>
        <Footer />
      </main>

      <MobileBottomNav currentPage={currentPage} onNavigate={setCurrentPage} tier={tier} />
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
