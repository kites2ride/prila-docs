# Prila API Contract

> Skeleton — filled in Phase 1+ as endpoints and socket events are implemented.
> Keep in sync with Flutter models and admin clients when contracts change.

## Conventions

- Base path: `/api/v1`
- Envelope: `{ ok: true, data }` | `{ ok: false, error: { code, message } }`
- Auth: `Authorization: Bearer <jwt>` with `typ`: `access` | `pilot` | `admin`
- Money: integer **paise**. Distances: **meters**. Durations: **seconds**. Times: **UTC** (display IST).
- Pagination: `page`, `limit` (capped), `total`

## REST — Public / App

| Method | Path | Auth | Status | Notes |
|--------|------|------|--------|-------|
| GET | `/health` | none | **Phase 1** | `{ status, db, uptimeSec }` |
| GET | `/app/bootstrap` | optional | **Phase 1** | `?app=customer\|pilot&platform&build&lat&lng` |
| GET | `/app/update-policy` | none | **Phase 1** | 60s cache |
| POST | `/auth/otp/request` | none | **Phase 1** | rider / pilot; `debugCode` if `ALLOW_OTP_DEBUG` |
| POST | `/auth/otp/verify` | none | **Phase 1** | returns access + refresh |
| POST | `/auth/refresh` | refresh | **Phase 1** | rotates refresh token |
| POST | `/uploads/presign` | rider/pilot/admin | **Phase 1** | R2 presign (503 if R2 unset) |

## REST — Rides

| Method | Path | Auth | Status | Notes |
|--------|------|------|--------|-------|
| POST | `/rides/estimate` | rider | **live** | signed `quoteId` + TTL; one Google Compute Routes call (cached) → `distanceM`, `durationSec`, `route: { polyline \| null, source: 'google' \| 'haversine' }` |
| POST | `/rides` | rider | planned | book with `quoteId` |
| GET | `/rides/:id` | rider/pilot | planned | source of truth; includes `routePolyline` (from estimate, never recomputed) |
| POST | `/rides/:id/cancel` | rider/pilot | planned | reason + fee rules |
| POST | `/pilot/rides/:id/accept` | pilot | **live** | atomic first-wins |
| POST | `/pilot/rides/:id/skip` | pilot | **live** | |
| POST | `/pilot/rides/offers` | pilot | **live** | poll pending batch offers |
| POST | `/pilot/online` | pilot | **live** | seeds LocationStore |
| POST | `/pilot/location` | pilot | **live** | REST alias for location intake |
| POST | `/rides/:id/arrived` | pilot | planned | |
| POST | `/rides/:id/start` | pilot | planned | OTP hash check |
| POST | `/rides/:id/complete` | pilot | planned | |

## REST — Maps (Google proxy — apps never hold the server key)

All require a rider **or** pilot token. Search text / coordinates are kept out of access logs.

| Method | Path | Notes |
|--------|------|-------|
| GET | `/maps/autocomplete?q&sessionToken&lat&lng` | Places Autocomplete (New). `q` &lt; `maps.autocompleteMinChars` → `{ suggestions: [] }` with **no** Google call. Bias: circle (`maps.biasRadiusM`) around `lat,lng`, else launch city centre; restricted to India. → `{ suggestions: [{ placeId, mainText, secondaryText }] }` |
| GET | `/maps/place?placeId&sessionToken` | Place Details (New), field mask `location,formattedAddress` (Essentials SKU). Ends the search session. Cached per placeId. → `{ placeId, lat, lng, address }`. Use the suggestion's `mainText` as the place name. |
| GET | `/maps/reverse?lat&lng` | Geocoding (reverse). Rounded to 4 dp (~11 m) and cached. Plus-code-only results skipped. → `{ lat, lng, address \| null }` |

**Session tokens:** the app creates one UUID v4 when the search screen opens, sends it with every autocomplete keystroke and with the final `/maps/place`, then discards it. Opening search again = new token.

**Errors:** `MAPS_UNAVAILABLE` (503: Google down / denied / timeout / `maps.enabled=false` / key missing → app shows retry), `RATE_LIMITED` (429, per-user per-minute from config), `PLACE_NOT_FOUND` (404), `VALIDATION_ERROR` (400).

## REST — Admin

| Method | Path | Auth | Status | Notes |
|--------|------|------|--------|-------|
| POST | `/admin/login` | none | **Phase 1** | rate-limited; JWT typ=admin, 8h |
| GET | `/admin/config/:key` | admin | **Phase 1** | includes `dispatch`, `surge` |
| PATCH | `/admin/config/:key` | admin | **Phase 1** | Zod + version bump + audit |
| GET | `/admin/dispatch/live` | admin | **live** | online pilots from LocationStore |
| GET | `/admin/dispatch/heatmap?cityId=` | admin | **live** | H3 cells + boundary polygons |
| GET | `/admin/dispatch/metrics` | admin | **live** | online / searching counts |
| GET | `/admin/rides/:id/dispatch-log` | admin | **live** | cells, offers, timing |
| GET | `/pilot/wallet` | pilot | **live** | balance + dues |
| GET | `/pilot/earnings?range=` | pilot | **live** | today\|week\|month |
| GET | `/pilot/ledger` | pilot | **live** | paginated ledger |
| GET | `/pilot/reviews` | pilot | **live** | avg + list |
| GET | `/pilot/quality` | pilot | **live** | cancel rate + config |
| GET/POST | `/pilot/payouts` | pilot | **live** | list / request |
| GET | `/admin/pilots` | admin | **live** | list + wallet summary |
| GET | `/admin/pilots/:id/wallet` | admin | **live** | |
| GET | `/admin/pilots/:id/reviews` | admin | **live** | |
| POST | `/admin/pilots/:id/suspend` | admin | **live** | |
| POST | `/admin/pilots/:id/unsuspend` | admin | **live** | |
| POST | `/admin/pilots/:id/dues/settle` | admin | **live** | |
| GET | `/admin/payouts` | admin | **live** | |
| POST | `/admin/payouts/:id/process` | admin | **live** | approve\|pay\|reject |
| POST | `/analytics/events` | rider/pilot | **live** | Phase 6 |
| POST | `/devices/push-token` | rider/pilot | **live** | FCM token |
| POST | `/devices/permissions` | rider/pilot | **live** | location/notification |
| GET | `/notifications` | rider/pilot | **live** | inbox |
| POST | `/reports` | rider/pilot | **live** | |
| POST | `/sos` | rider | **live** | |
| POST | `/rides/:id/share` | rider | **live** | signed token |
| GET | `/share/rides/:token` | none | **live** | public coarse status |
| POST | `/admin/push/send` | admin | **live** | topic or userId |
| GET | `/admin/reports` | admin | **live** | |
| GET | `/admin/sos` | admin | **live** | |
| GET | `/admin/nudges` | admin | **live** | |
| GET | `/admin/analytics/events` | admin | **live** | |
| GET | `/admin/permissions/stats` | admin | **live** | |
| GET | `/admin/overview` | admin | **Phase 2** | `from`/`to` IST day bounds |
| GET | `/admin/audit` | admin | **Phase 2** | paginated |
| GET/POST/PATCH | `/admin/cities` | admin | **Phase 2** | |
| GET/POST/PATCH | `/admin/zones` | admin | **Phase 2** | GeoJSON polygons |
| GET/PATCH | `/admin/services` | admin | **Phase 2** | |
| GET/PUT | `/admin/fares` | admin | **Phase 2** | paise |
| POST | `/admin/fares/preview` | admin | **Phase 2** | calculator |
| GET/PUT | `/admin/commission` | admin | **Phase 2** | % / fixed / subscription |

*(Additional admin routes: riders, pilots, KYC, cities/zones, services/fares, matching, push, promo, reports, analytics, locations, nudges, SOS, audit, ledger — document as implemented.)*

### Admin — Maps cost

| Method | Path | Notes |
|--------|------|-------|
| GET | `/admin/maps/usage` | Billable Google calls vs cache hits vs skips since start/reset (per instance) + field masks in use |
| POST | `/admin/maps/usage/reset` | Reset counters (e.g. before measuring one test ride) |

## Socket.io

| Namespace | Room | Event | Direction | Status | Notes |
|-----------|------|-------|-----------|--------|-------|
| `/rider` | `ride:<id>` | `join_ride` | client→server | **Phase 1** | JWT typ=access on handshake |
| `/pilot` | `pilot:<id>` | auto-join | — | **Phase 1** | JWT typ=pilot; room `pilot:<id>` |
| `/pilot` | — | `pilot:location` / `location:ack` | bidirectional | **live** | Zod + LocationStore; reject mock/stale/accuracy |
| `/pilot` | `pilot:<id>` | `ride:offer` | server→pilot | **live** | batch; `expiresAt` server clock |
| `/pilot` | `pilot:<id>` | `ride:offer_taken` / `ride:offer_cancelled` | server→pilot | **live** | clear card / “taken” |
| `/rider` | `rider:<id>` | `dispatch:searching` / `dispatch:matching` / `ride:assigned` / `ride:no_pilot_found` | server→rider | **live** | finding-pilot UX |

## Error codes

| Code | Meaning | Status |
|------|---------|--------|
| `UNAUTHORIZED` | Missing/invalid token | planned |
| `FORBIDDEN` | Wrong typ / role | planned |
| `VALIDATION_ERROR` | Zod failure | planned |
| `QUOTE_EXPIRED` | Estimate TTL exceeded | planned |
| `RIDE_STATE_INVALID` | Illegal transition | planned |
| `NO_PILOT_FOUND` | Matching exhausted | planned |
| `MAINTENANCE` | Maintenance mode | planned |
| `MAPS_UNAVAILABLE` | Google Maps call failed / disabled — retry | **live** (503) |
| `RATE_LIMITED` | Per-user maps limit hit | **live** (429) |
| `PLACE_NOT_FOUND` | Unknown / stale placeId | **live** (404) |

## Changelog

| Date | Change |
|------|--------|
| 2026-11-11 | Skeleton created (Phase 0) |
| 2026-11-11 | Phase 1 auth, bootstrap, config, uploads, socket namespaces |
| 2026-11-15 | Maps module: `/maps/autocomplete`, `/maps/place`, `/maps/reverse`; estimate uses Compute Routes + `route`; `/admin/maps/usage` |
