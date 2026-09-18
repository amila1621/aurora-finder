# licensing (superseded — see `auth`/`billing`)

Deliberately empty. The free/paid gate described below was superseded by the `app/modules/auth/`
(accounts, JWT, entitlements) + `app/modules/billing/` (Stripe checkout/webhook) modules —
accounts+entitlements fits a multi-device web dashboard far better than the device-bound
license-key model sketched here, since a visitor may reasonably use the dashboard from a phone
and a laptop on the same pass. This package is kept empty rather than deleted purely as a
pointer; no other module imports it.

Original plan (not implemented — kept for reference only):

- `license_keys` / `key_usage_log` tables (own Alembic migration)
- Raw key generation (`ARC-XXXX-XXXX-XXXX`-style) + SHA-256 hash storage, never the raw key
- Device-fingerprint binding (SHA-256 of a client fingerprint), one device per key
- `activate` / `validate` / `status` endpoints, tier-based expiry
- Stripe checkout + webhook, `payment_status == 'paid'` verified server-side before releasing a key
- A `PUBLIC_MODE`-style settings flag to bypass the gate entirely
- Its own settings block in `app/core/config.py` (Stripe keys, admin secret) — server-side only

No other v1 module imports or depends on this one, so adding it later requires no refactor of
`dashboard`, `aurora`, `history`, etc. — just mounting a new router in `app/main.py` and wrapping
the frontend dashboard with a gate component, the same way `ArcticDashboard`'s `AuthGate` does.
