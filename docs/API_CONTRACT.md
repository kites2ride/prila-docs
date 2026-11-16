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
| GET | `/app/bootstrap` | optional | **Phase 1** | `?app=customer\|pilot&platform&build&lat&lng`. With lat/lng → `serviceArea: { enforced, inService, cityId, cityName, message, showOutline }` (display hint; server still enforces) else `null` |
| — | bootstrap `maps` | `{ autocompleteMinChars, autocompleteDebounceMs }` — search-screen hints from `maps` config |
| GET | `/app/zones?cityId` | none | **live** | Zone outlines `{ zones: [{ id, cityId, name, type, services, coordinates }] }` — empty unless `zones.showOutlineOnMap` |
| GET | `/app/update-policy` | none | **Phase 1** | 60s cache |
| POST | `/auth/otp/request` | none | **Phase 1** | rider / pilot; `debugCode` if `ALLOW_OTP_DEBUG` |
| POST | `/auth/otp/verify` | none | **Phase 1** | returns access + refresh |
| POST | `/auth/refresh` | refresh | **Phase 1** | rotates refresh token |
| POST | `/uploads/presign` | rider/pilot/admin | **Phase 1** | R2 presign (503 if R2 unset) |

## REST — Rides

| Method | Path | Auth | Status | Notes |
|--------|------|------|--------|-------|
| POST | `/rides/estimate` | rider | **live** | signed `quoteId` + TTL; one Google Compute Routes call (cached) → `distanceM`, `durationSec`, `route: { polyline \| null, source: 'google' \| 'haversine' }`. `fare` adds `reasons[]` (`night` \| `rush_hour` \| `high_demand` \| `traffic`, for rider labels), `priceMultiplier` (final ÷ normal, after the cap), `capped`, `normalFarePaise`, `nightMultiplier` / `rushMultiplier` / `surgeMultiplier` (applied values, 1 = not applied), `trafficExtraSec` |
| POST | `/rides` | rider | **live** | book with `quoteId`. Parcels: `payAt: 'pickup' \| 'drop'` (default `pickup`; ignored for rides) |
| GET | `/rides/:id` | rider/pilot | **live** | source of truth; includes `routePolyline` (from estimate, never recomputed), `payAt`, `paymentIssue`, `reassigned` (a pilot cancelled → searching again). Rider view adds `pilot: { name, vehicleType, vehicleNumber, rating, ratingCount, photoUrl }` (signed 1 h link to the approved KYC selfie) while a pilot is assigned — never the pilot's phone. Same `pilot` card on `GET /rides/active` |
| POST | `/rides/:id/cancel` | rider/pilot | planned | reason + fee rules |
| POST | `/pilot/rides/:id/accept` | pilot | **live** | atomic first-wins; only a pilot the ride was offered to and who has not skipped / cancelled it (`OFFER_NOT_FOR_YOU` 409) |
| POST | `/pilot/rides/:id/cancel` | pilot | **live** | `{ reasonCode: vehicle_problem \| pickup_too_far \| rider_not_reachable \| personal_emergency \| sender_refused_payment \| other, reasonText? }` (`other` needs text). Before the trip starts only (`RIDE_IN_PROGRESS` 409 after). Ride goes back to `searching` without this pilot, new search window, no rider fee, pilot `cancelCount`+1, rider gets `ride:pilot_cancelled`. `sender_refused_payment` (parcel, pay at pickup) ends the request instead |
| GET | `/pilot/rides/:id/sender-contact` | pilot | **live** | Parcel only, assigned pilot only, while active → `{ name, phone }` (real number, counted in `senderContactViews`) |
| POST | `/pilot/rides/:id/skip` | pilot | **live** | |
| POST | `/pilot/rides/offers` | pilot | **live** | poll pending batch offers |
| POST | `/pilot/online` | pilot | **live** | Requires approved KYC (`KYC_NOT_APPROVED` 403). Seeds LocationStore. Going online is zone-checked (`zones.pilotMustBeInside`) → `OUT_OF_SERVICE_AREA` (`reason: pilot_outside`). Offline ignores the sent location |
| POST | `/pilot/location` | pilot | **live** | REST alias for location intake |
| POST | `/rides/:id/arrived` | pilot | planned | |
| POST | `/pilot/rides/:id/start` | pilot | **live** | OTP hash check. Parcel paid at pickup: `cashCollected: true` required (`CASH_FIRST` 400) → `paymentStatus: paid` |
| POST | `/pilot/rides/:id/complete` | pilot | **live** | `collectedCash` (default true), `notCollectedReason: receiver_refused \| rider_refused \| other`. Cash not collected → `paymentIssue` for ops, no commission dues for the pilot |
| POST | `/pilot/kyc` | pilot | **live** | `{ name, vehicleType, vehicleNumber, documents: { docId: storageKey } }` — keys from `/uploads/presign` (folder `kyc`, stored privately under `kyc/<pilotId>/`). Required docs from `app_config_pilot.kycDocumentsByVehicle`. Allowed from `not_started` / `rejected` → `pending`. Re-applying after a rejection: send only the new files; documents not marked wrong (`rejectedDocs`) are kept from the last submission |
| GET | `/pilot/kyc` | pilot | **live** | `{ status, rejectReason, rejectedDocs, submittedAt, reviewedAt, name, vehicleType, vehicleNumber, uploadedDocs }` |

## REST — Maps (Google proxy — apps never hold the server key)

All require a rider **or** pilot token. Search text / coordinates are kept out of access logs.

| Method | Path | Notes |
|--------|------|-------|
| GET | `/maps/autocomplete?q&sessionToken&lat&lng` | Ops **landmarks first** (free; word-start match on name/aliases, priority desc, max 5). If landmark hits ≥ `maps.localMinHitsToSkipGoogle` → landmarks only, **no** Google call. Otherwise Places Autocomplete (New) results follow (Google items whose name equals a landmark are dropped). If Google is off/failing but landmarks matched → 200 with landmarks. `q` &lt; `maps.autocompleteMinChars` → `[]`. Bias: circle (`maps.biasRadiusM`) around `lat,lng`, else launch city centre; India only. → `{ suggestions: [{ source: 'landmark'\|'google', placeId: string\|null, mainText, secondaryText, lat?, lng? }] }` — landmark items carry `lat/lng` (no `/maps/place` call needed), Google items carry `placeId` |
| GET | `/maps/place?placeId&sessionToken` | Place Details (New), field mask `location,formattedAddress` (Essentials SKU). Ends the search session. Cached per placeId. → `{ placeId, lat, lng, address }`. Use the suggestion's `mainText` as the place name. |
| GET | `/maps/reverse?lat&lng` | Geocoding (reverse). Rounded to 4 dp (~11 m) and cached. Plus-code-only results skipped. → `{ lat, lng, address \| null }` |

### Rider places (rider token)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/places/mine` | `{ saved: [{ label: 'home'\|'work', name, address, lat, lng }], recents: [{ name, address, lat, lng, lastUsedAt }] }`. Recents: distinct points (4 dp) from the last 30 rides, newest first (drop before pickup), max 6, excluding saved places. Zero Google calls |
| PUT | `/places/saved/:label` | `label` = `home`\|`work`; body `{ name (1–80), address (≤200), lat, lng }` → `{ saved }` (replaces that label) |
| DELETE | `/places/saved/:label` | → `{ saved }` |

**Session tokens:** the app creates one UUID v4 when the search screen opens, sends it with every autocomplete keystroke and with the final `/maps/place`, then discards it. Opening search again = new token.

**Errors:** `MAPS_UNAVAILABLE` (503: Google down / denied / timeout / `maps.enabled=false` / key missing → app shows retry), `RATE_LIMITED` (429, per-user per-minute from config), `PLACE_NOT_FOUND` (404), `VALIDATION_ERROR` (400).

## REST — Admin

| Method | Path | Auth | Status | Notes |
|--------|------|------|--------|-------|
| POST | `/admin/login` | none | **Phase 1** | rate-limited; JWT typ=admin, 8h |
| GET | `/admin/config/:key` | admin | **Phase 1** | includes `dispatch`, `surge` |
| PATCH | `/admin/config/:key` | admin | **Phase 1** | Zod + version bump + audit |
| GET | `/admin/dispatch/live?cityId=` | admin | **live** | Live map snapshot for one city (polled every 5 s): `pilots[]` (name, vehicle number/type, status, `stale` when GPS older than `dispatch.locationTtlSec`, lat/lng, `lastSeenSec`), `rides[]` not yet finished (status, `searching`, service, pickup/drop name+lat/lng, pilot name, `ageSec`), `counts`, `staleAfterSec`, `truncated` (>1000 rides). No rider identity. `cityId` required (400 / 404). |
| GET | `/admin/dispatch/heatmap?cityId=` | admin | **live** | H3 cells (surge resolution) with demand (last `surge.windowMin`), free-pilot supply of **this city only**, multiplier, boundary `[lng,lat][]` |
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
| GET/POST/PATCH | `/admin/cities` | admin | **live** | `pricing: { nightStart, nightEnd, rushHours[{start,end,multiplier}], maxMultiplier ≤ 1.5 }` (times "HH:MM" in the city timezone). PATCH without `pricing` keeps it |
| GET/POST/PATCH | `/admin/zones` | admin | **Phase 2** | GeoJSON polygons |
| GET/PATCH | `/admin/services` | admin | **Phase 2** | |
| GET/PUT | `/admin/fares` | admin | **Phase 2** | paise |
| POST | `/admin/fares/preview` | admin | **Phase 2** | calculator |
| GET/PUT | `/admin/commission` | admin | **Phase 2** | % / fixed / subscription |

*(Additional admin routes: riders, pilots, KYC, cities/zones, services/fares, matching, push, promo, reports, analytics, locations, nudges, SOS, audit, ledger — document as implemented.)*

### Admin — Zones (geo-fencing)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/admin/zones?cityId` | `{ items: [{ id, cityId, name, enabled, type, services, district, version, areaKm2, coordinates }], enforcement: { enforce, serviceZonesExist, active } }` |
| POST | `/admin/zones` | `{ cityId, name, type: service\|blocked, services[] (empty = all), district, enabled, coordinates }`. Server validates (≥3 points, no self-crossing, 0.02–2500 km², one ring), closes + orients CCW, sets `version: 1`, audits |
| PATCH | `/admin/zones/:id` | Same body + optional `expectedVersion` → `VERSION_CONFLICT` (409) if someone saved in between. Bumps `version`, audits |
| POST | `/admin/zones/test-point` | `{ lat, lng, serviceType?, role: pickup\|drop\|pilot }` → `{ enforced, allowedNow, allowedWhenEnforced, reason, message, inService, blocked, cityName, zone, blockedBy }` — same function the server enforces with |
| GET | `/admin/zones/demand-outside?days&limit&cityId&radiusKm` | Turned-away requests per H3 cell (res 8) and kind (pickup/drop), for expansion planning. Optional `cityId` keeps cells within `radiusKm` (default 40) of the city centre. Each item has `boundary` `[lng,lat][]`. |

### Admin — Landmarks

| Method | Path | Notes |
|--------|------|-------|
| GET | `/admin/landmarks?cityId&q&page&limit` | `q` = case-insensitive substring on name/aliases. → `{ items: [{ id, cityId, name, aliases, address, lat, lng, enabled, priority, updatedAt }], page, limit, total }` |
| POST | `/admin/landmarks` | `{ cityId?, name (1–80), aliases[] (≤10, each ≤60), address (≤200), lat, lng, enabled, priority (-100..100) }` → `{ id }`; audit `landmark.create` |
| PATCH | `/admin/landmarks/:id` | same body → `{ id }`; audit `landmark.update` |

### Admin — KYC review

| Method | Path | Notes |
|--------|------|-------|
| GET | `/admin/kyc/count` | `{ pending, oldestSubmittedAt, newest }` — menu badge + desktop pop-up, polled every 30 s |
| GET | `/admin/kyc?status=pending\|approved\|rejected` | Pending oldest first |
| GET | `/admin/kyc/:pilotId` | Details + documents as 5-minute signed links (storage keys never sent) |
| POST | `/admin/kyc/:pilotId/approve` | Pending only (`KYC_NOT_PENDING` 409 if someone already reviewed). Selfie becomes the rider-facing photo. Audited, pilot notified |
| POST | `/admin/kyc/:pilotId/reject` | `{ reason (5–500 chars, required), docIds[] }`. Pilot sees the reason word for word and can re-apply. Audited, pilot notified |

### Admin — Payment not collected

| Method | Path | Notes |
|--------|------|-------|
| GET | `/admin/rides/payment-issues?state=open\|resolved` | Rides completed without cash (e.g. parcel receiver refused) |
| POST | `/admin/rides/:id/payment-issue/resolve` | `{ note }` — what ops did (e.g. "Sender paid by UPI") |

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
| `OUT_OF_SERVICE_AREA` | Outside service zones. `details.reason`: `pickup_outside` \| `pickup_blocked` \| `drop_outside` \| `drop_other_city` \| `pilot_outside`. `message` from `zones` config — apps show it as a friendly state, not an error | **live** (422) |
| `LOCATION_REQUIRED` | Pilot went online without a location while zones are enforced | **live** (400) |
| `VERSION_CONFLICT` | Zone edited by someone else since it was loaded | **live** (409) |
| `KYC_NOT_APPROVED` | Pilot tried to go online before KYC approval | **live** (403) |
| `KYC_PENDING` / `KYC_APPROVED` | KYC already under review / already approved | **live** (409) |
| `KYC_DOCS_MISSING` | Required documents not uploaded (message lists them) | **live** (400) |
| `KYC_NOT_PENDING` | Another admin already reviewed this KYC | **live** (409) |
| `OFFER_NOT_FOR_YOU` | Accepting a ride not offered to this pilot (or skipped / cancelled by them) | **live** (409) |
| `RIDE_IN_PROGRESS` | Pilot cancel after the trip started — support only | **live** (409) |
| `CASH_FIRST` | Parcel paid at pickup: start needs `cashCollected: true` | **live** (400) |

## Changelog

| Date | Change |
|------|--------|
| 2026-11-11 | Skeleton created (Phase 0) |
| 2026-11-11 | Phase 1 auth, bootstrap, config, uploads, socket namespaces |
| 2026-11-15 | Rider places (`/places/mine`, saved home/work), ops landmarks + admin CRUD, landmark-first autocomplete (`source`, `placeId` nullable, `lat/lng`), bootstrap `maps` hints |
| 2026-11-15 | Geo-fencing: zone type/services/version, enforcement on estimate/book/pilot online, bootstrap `serviceArea`, `/app/zones`, admin test-point + demand-outside |
| 2026-11-16 | Admin live map: `/admin/dispatch/live` per city (pilots + rides + counts), heatmap supply per city, demand-outside `cityId` + `boundary` |
| 2026-11-16 | KYC submit + admin review (private documents), pilot cancel → re-dispatch, parcel pay at pickup / drop, sender contact, payment issues, rider pilot card, accept only if offered, go-online needs approved KYC |
| 2026-11-16 | Fare: night hours + rush-hour bands per city, live surge on by default (counts different riders; applied before the coupon), optional live traffic, overall cap 1.5×, `fare.reasons` for rider labels |
| 2026-11-15 | Maps module: `/maps/autocomplete`, `/maps/place`, `/maps/reverse`; estimate uses Compute Routes + `route`; `/admin/maps/usage` |
