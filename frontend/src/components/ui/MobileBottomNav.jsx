import { Home, Map, CloudSun, Video, MessageSquare } from 'lucide-react';

const TABS = [
  { id: 'home', label: 'Tonight', icon: Home },
  { id: 'map', label: 'Map', icon: Map },
  { id: 'weather', label: 'Weather', icon: CloudSun },
  { id: 'webcams', label: 'Cameras', icon: Video },
  { id: 'ai', label: 'Ask', icon: MessageSquare },
];

export default function MobileBottomNav({ currentPage, onNavigate }) {
  return (
    <nav className="fixed inset-x-0 bottom-0 z-50 flex border-t border-line bg-card pb-[env(safe-area-inset-bottom)] md:hidden" aria-label="Primary navigation">
      {TABS.map(({ id, label, icon: Icon }) => {
        const active = currentPage === id;
        return (
          <button
            key={id}
            type="button"
            onClick={() => onNavigate(id)}
            aria-current={active ? 'page' : undefined}
            className={`flex min-h-[56px] min-w-0 flex-1 flex-col items-center justify-center gap-1 text-[13px] ${active ? 'font-bold text-ink' : 'text-mute'}`}
          >
            <Icon className="h-5 w-5" strokeWidth={active ? 2.5 : 2} aria-hidden="true" />
            {label}
          </button>
        );
      })}
    </nav>
  );
}
