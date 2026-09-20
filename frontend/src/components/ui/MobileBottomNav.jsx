import { useState } from 'react';
import { Home, Sparkles, CloudSun, Brain, MoreHorizontal, Satellite, History, CloudMoon, Video, Map, X, Lock } from 'lucide-react';

const mainTabs = [
  { id: 'home', label: 'Home', icon: Home },
  { id: 'map', label: 'Map', icon: Map },
  { id: 'aurora', label: 'Aurora', icon: Sparkles },
  { id: 'weather', label: 'Weather', icon: CloudSun },
  { id: 'ai', label: 'AI', icon: Brain },
];

const moreTabs = [
  { id: 'webcams', label: 'Webcams', icon: Video },
  { id: 'clouds', label: 'Clouds', icon: CloudMoon },
  { id: 'satellite', label: 'Satellite', icon: Satellite },
  { id: 'historical', label: 'History', icon: History, premium: true },
];

// Tabs that lock behind a pass — still navigable (visible-but-locked, not hidden); the
// destination page itself shows the actual locked/upsell UI.
export default function MobileBottomNav({ currentPage, onNavigate, tier }) {
  const [moreOpen, setMoreOpen] = useState(false);
  const isPremiumTier = tier === 'premium';

  const isActive = (id) => currentPage === id;
  const isMoreActive = moreTabs.some((t) => t.id === currentPage);

  return (
    <>
      {moreOpen && (
        <div className="fixed inset-0 z-40 md:hidden" onClick={() => setMoreOpen(false)} />
      )}

      <div
        className={`fixed bottom-20 left-2 right-2 z-50 md:hidden transition-all duration-300 ease-out motion-reduce:transition-none ${
          moreOpen ? 'translate-y-0 opacity-100 pointer-events-auto' : 'translate-y-4 opacity-0 pointer-events-none'
        }`}
      >
        <div className="bg-slate-900/95 backdrop-blur-xl border border-purple-500/35 rounded-2xl p-3 shadow-2xl shadow-purple-900/40">
          <div className="flex items-center justify-between mb-2 px-1">
            <span className="text-xs font-semibold text-gray-300 uppercase tracking-wider">More</span>
            <button onClick={() => setMoreOpen(false)} className="p-1 rounded-lg hover:bg-slate-800 transition-colors" aria-label="Close more menu">
              <X className="w-4 h-4 text-gray-300" />
            </button>
          </div>
          <div className="flex justify-around">
            {moreTabs.map((tab) => {
              const Icon = tab.icon;
              const active = isActive(tab.id);
              const showLock = tab.premium && !isPremiumTier;
              return (
                <button
                  key={tab.id}
                  onClick={() => {
                    onNavigate(tab.id);
                    setMoreOpen(false);
                  }}
                  className={`relative flex flex-col items-center gap-1 px-4 py-2 rounded-xl transition-all duration-200 min-h-[44px] ${
                    active ? 'bg-purple-600/30 text-purple-400' : 'text-gray-400 hover:text-gray-300 hover:bg-slate-800/70'
                  }`}
                  aria-current={active ? 'page' : undefined}
                >
                  {showLock && (
                    <Lock className="w-2.5 h-2.5 text-purple-300 absolute top-1 right-2" aria-label="Requires a pass" />
                  )}
                  <Icon className="w-5 h-5" />
                  <span className="text-[10px] font-medium">{tab.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      <nav className="fixed bottom-0 left-0 right-0 z-50 md:hidden bg-slate-950/80 backdrop-blur-xl border-t border-purple-500/25" aria-label="Primary navigation">
        <div className="flex items-center justify-around px-2 py-2">
          {mainTabs.map((tab) => {
            const Icon = tab.icon;
            const active = isActive(tab.id);
            return (
              <button
                key={tab.id}
                onClick={() => {
                  onNavigate(tab.id);
                  setMoreOpen(false);
                }}
                className={`flex flex-col items-center gap-0.5 px-2 py-1.5 rounded-xl transition-all duration-200 relative min-h-[44px] min-w-[44px] ${
                  active ? 'text-purple-400' : 'text-gray-400 hover:text-gray-300'
                }`}
                aria-current={active ? 'page' : undefined}
              >
                {active && <div className="absolute inset-0 rounded-xl bg-purple-500/10 blur-sm" />}
                <Icon className={`w-5 h-5 relative z-10 transition-transform duration-200 ${active ? 'scale-110' : ''}`} strokeWidth={active ? 2.5 : 2} />
                <span className={`text-[10px] font-semibold relative z-10 ${active ? 'text-purple-400' : ''}`}>{tab.label}</span>
                {active && <div className="absolute -top-0.5 left-1/2 -translate-x-1/2 w-1 h-1 rounded-full bg-purple-400 shadow-lg shadow-purple-400/50" />}
              </button>
            );
          })}

          <button
            onClick={() => setMoreOpen(!moreOpen)}
            className={`flex flex-col items-center gap-0.5 px-2 py-1.5 rounded-xl transition-all duration-200 min-h-[44px] min-w-[44px] ${
              isMoreActive || moreOpen ? 'text-purple-400' : 'text-gray-400 hover:text-gray-300'
            }`}
            aria-expanded={moreOpen}
            aria-label="More navigation options"
          >
            <div className={`relative transition-transform duration-300 motion-reduce:transition-none ${moreOpen ? 'rotate-45' : ''}`}>
              <MoreHorizontal className="w-5 h-5" />
            </div>
            <span className={`text-[10px] font-semibold ${isMoreActive ? 'text-purple-400' : ''}`}>More</span>
            {isMoreActive && <div className="absolute -top-0.5 left-1/2 -translate-x-1/2 w-1 h-1 rounded-full bg-purple-400 shadow-lg shadow-purple-400/50" />}
          </button>
        </div>
      </nav>
    </>
  );
}
