# Frontend

- `hooks/useDashboardSocket.js` owns the WebSocket to `/ws/dashboard`, the primary live-data source. Pages
  and widgets receive the snapshot as props — nothing fetches on its own except `hooks/useHistory.js`
  (`/api/history/range`) and the regional-map hooks (`useRegionalAurora.js`, `useRegionalAuroraForecast.js`).
- Location: the header `LocationPicker` (a native `<select>`: curated Finnish places + "Use my location") drives
  `hooks/useLocationSelection.js`. The default place keeps using the WebSocket; any other selection is polled from
  `/api/dashboard/at` every 50s by `hooks/useLocationSnapshot.js`, and `App.js` swaps that snapshot in, so pages
  and widgets are location-unaware. A chosen place is remembered in `localStorage`; a device location never is
  (one click per visit, so the browser prompt always follows a click). The chat is sent the location being shown
  (`chatLocation`, only once that snapshot has loaded); history and the regional map stay on the default location.
- `context/AuthContext.js` holds the token and `tier`; `App.js` passes `tier` down as a prop. The core
  dashboard is public — only individual premium widgets are gated (`<Gated>`). `hooks/usePremiumPreview.js` unlocks
  them for free viewers for the first 50s of a page load (at most once per ~10 min per browser — the server refuses a
  refresh's ticket): `App.js` passes the preview-aware `tier` to pages/widgets
  and the real one to `TierBadge` and to the chat (`metered`), because the preview doesn't lift the chat limit.
- `App.js`: `TonightHero` is rendered once above both layouts; desktop (`md+`) then renders `DesktopDashboard` (all
  cards at once) and mobile one page at a time via `MobileBottomNav` state. `historical` replaces both layouts and is
  opened from the Kp card. A shared map link is `?view=map&offset=N`; `App.js` passes the offset to
  both layouts.
- `CreatePasswordPage` has two entry points: Stripe's `?session_id=` (polls `session-status`) and an
  admin-issued `#token=` link (fragment, read once at first render and then scrubbed from the address bar).
- `utils/conditions.js` turns a snapshot into the headline, the words and the good/fair/poor tones, and
  `utils/kpForecast.js` does the same for the forecast. Fixed rules, no AI, so they always work. Anything derived from
  `kp_forecast` or the viewing window is premium and must not reach a free viewer's headline or titles.
- Look: colours are the tokens in `tailwind.config.js`. Green, amber and red mean viewing conditions only; buttons and
  links are off-white. Cards use `ui/Card.jsx`; `.btn`, `.btn-quiet`, `.field` and `.link` are in `index.css`. The font is
  self-hosted; avoid `tabular-nums` with it (it widens the punctuation).
- Pass prices and the free question count shown to viewers live in `config/passes.js`.
- Only `src/` is mounted into the dev container: after changing `tailwind.config.js` or `public/`, run
  `docker compose up -d --build frontend`.
- Styling is Tailwind. `REACT_APP_API_URL`/`REACT_APP_WS_URL` are browser-facing, so they use `localhost`
  even inside Docker — the browser runs on the host, not the Docker network.
