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
  and the real one to `TierBadge`.
- `App.js`: desktop (`md+`) renders `DesktopDashboard` (all sections at once); mobile renders one page at a
  time via `MobileBottomNav` state. A shared map link is `?view=map&offset=N`; `App.js` passes the offset to
  both layouts.
- `ui/TonightCard.jsx` tops both layouts. Its headline (`utils/conditions.js`) is fixed rules on free data; the bars and their
  title (`utils/kpForecast.js`) are the paid forecast, so nothing from them may reach free viewers. Before dark the headline is `snapshot.tonight.outlook` instead (free; its
  numbers and the best hours are paid).
- `CreatePasswordPage` has two entry points: Stripe's `?session_id=` (polls `session-status`) and an
  admin-issued `#token=` link (fragment, read once at first render and then scrubbed from the address bar).
- Styling is Tailwind. `REACT_APP_API_URL`/`REACT_APP_WS_URL` are browser-facing, so they use `localhost`
  even inside Docker — the browser runs on the host, not the Docker network.
