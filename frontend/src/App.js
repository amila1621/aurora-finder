import React, { useState } from 'react';
import { Routes, Route, useSearchParams } from 'react-router-dom';
import { Activity } from 'lucide-react';

import { useAuth } from './context/AuthContext';
import { useDashboardSocket } from './hooks/useDashboardSocket';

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

import LocationBadge from './components/ui/LocationBadge';
import KpBadge from './components/ui/KpBadge';
import ConnectionStatus from './components/ui/ConnectionStatus';
import MobileBottomNav from './components/ui/MobileBottomNav';
import LoadingScreen from './components/ui/LoadingScreen';
import TierBadge from './components/ui/TierBadge';
import AuthButton from './components/ui/AuthButton';

const VALID_MAP_OFFSETS = [0, 3, 6, 9, 12, 15, 18, 21, 24];

function renderPage(currentPage, snapshot, tier, mapInitialOffset) {
  switch (currentPage) {
    case 'home':
      return <HomePage snapshot={snapshot} tier={tier} />;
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
      return <AIAssistantPage snapshot={snapshot} tier={tier} />;
    default:
      return <HomePage snapshot={snapshot} />;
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
  const { token, tier } = useAuth();
  // Single call to the one hook every page/widget consumes — no component
  // fetches anything itself.
  const { data: snapshot, connected, usingFallback, lastUpdated } = useDashboardSocket(token);

  if (!snapshot) {
    return <LoadingScreen />;
  }

  const kp = snapshot.space_weather?.kp?.value;

  return (
    <div className="bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 text-white flex flex-col min-h-screen">
      <header className="bg-slate-900/75 backdrop-blur-md border-b border-purple-500/35 flex-shrink-0 relative z-[9999]">
        <div className="flex items-center gap-3 px-3 py-2">
          <div className="flex items-center gap-2 flex-shrink-0">
            <Activity className="w-5 h-5 text-green-400" />
            <span className="text-sm font-bold bg-gradient-to-r from-green-400 to-purple-400 bg-clip-text text-transparent whitespace-nowrap hidden sm:block">
              Aurora Finder
            </span>
          </div>

          <div className="flex-1 min-w-0 max-w-[220px] sm:max-w-xs">
            <LocationBadge location={snapshot.location} compact />
          </div>

          <ConnectionStatus connected={connected} usingFallback={usingFallback} lastUpdated={lastUpdated} />

          <KpBadge kp={kp} />

          <div className="flex items-center gap-3 flex-shrink-0 ml-auto">
            <TierBadge tier={tier} />
            <AuthButton />
          </div>
        </div>
      </header>

      <main className="flex-1 overflow-auto pb-20 md:pb-1">
        <div className="hidden md:block">
          <DesktopDashboard snapshot={snapshot} tier={tier} mapInitialOffset={mapInitialOffset} />
        </div>
        <div className="md:hidden">
          {renderPage(currentPage, snapshot, tier, mapInitialOffset)}
        </div>
      </main>

      <MobileBottomNav currentPage={currentPage} onNavigate={setCurrentPage} tier={tier} />
    </div>
  );
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/pricing" element={<PricingPage />} />
      <Route path="/create-password" element={<CreatePasswordPage />} />
      <Route path="*" element={<Dashboard />} />
    </Routes>
  );
}

export default App;
