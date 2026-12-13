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
| POST | `/auth/otp/verify` | none | **Phase 1** | returns access + refresh; customer also gets `isNewUser` (show profile setup) |
| GET | `/rider/me` | rider | Live | `id, createdAt, name, gender, dob (YYYY-MM-DD), dobLocked, profileComplete, isStudentEligible` |
| PATCH | `/rider/profile` | rider | Live | `{name?, gender?, dob?}`. 400 `UNDERAGE` below `minSignupAge`; 400 `DOB_LOCKED` once saved ("Date of birth can only be updated via Support.") |
| GET | `/admin/riders` | admin | Live | search + paginate riders (phone/name) |
| PATCH | `/admin/riders/:id/dob` | admin | Live | `{dob, reason}` DOB correction, audited |
| PATCH | `/admin/pilots/:id/gender` | admin | Live | admin-verified pilot gender (also sets Shakti opt-in for female). `POST /admin/kyc/:id/approve` accepts `{gender}` too. Pilots can never set it |
| PATCH | `/pilot/shakthi-preferences` | pilot | Live | `{shakthiOnlyMode?, shakthiAllowDaytimeParcels?}`; KYC-approved women pilots only (403 otherwise) |
| GET | `/admin/safety-alerts` | admin | Live | `?status=open\|resolved` Shakthi alerts (`SHAKTHI_PILOT_MISMATCH` high, `SHAKTHI_RIDER_FLAGGED`) with pilot selfie + rider info |
| POST | `/admin/pilots/:id/unpause` · `/shakthi-suspend` | admin | Live | clear `safetyPaused` · suspend (`{reason?}`); resolves the alert, audit-logged |
| POST | `/admin/riders/:id/shakthi/clear-flag` · `/block` | admin | Live | clear strikes/flag · set `shakthiBlocked` |
| GET | `/pilots/nearby` | rider | Live | now also returns `shaktiPilotsNearbyCount` (idle, fresh, KYC-approved female Shakti pilots) |
| POST | `/auth/refresh` | refresh | **Phase 1** | rotates refresh token |
| POST | `/uploads/presign` | rider/pilot/admin | **Phase 1** | R2 presign (503 if R2 unset) |

## REST — Rides

| Method | Path | Auth | Status | Notes |
|--------|------|------|--------|-------|
| POST | `/rides/estimate` | rider | **live** | signed `quoteId` + TTL; one Google Compute Routes call (cached) → `distanceM`, `durationSec`, `route: { polyline \| null, source: 'google' \| 'haversine' }`. `fare` adds `reasons[]` (`night` \| `rush_hour` \| `high_demand` \| `traffic`, for rider labels), `priceMultiplier` (final ÷ normal, after the cap), `capped`, `normalFarePaise`, `nightMultiplier` / `rushMultiplier` / `surgeMultiplier` (applied values, 1 = not applied), `trafficExtraSec` |
| POST | `/rides` | rider | **live** | book with `quoteId`. Parcels: `payAt: 'pickup' \| 'drop'` (default `pickup`; ignored for rides) |
| GET | `/rides/:id` | rider/pilot | **live** | source of truth; includes `routePolyline` (from estimate, never recomputed), `payAt`, `paymentIssue`, `reassigned` (a pilot cancelled → searching again). Rider view adds `pilot: { name, vehicleType, vehicleNumber, rating, ratingCount, photoUrl }` (signed 1 h link to the approved KYC selfie) while a pilot is assigned — never the pilot's phone. Same `pilot` card on `GET /rides/active` |
| POST | `/rides/:id/cancel` | rider | **live** | `{ reasonCode, reasonText?, rematch? }`. `reasonCode`: pilot-fault `CAPTAIN_ASKED_TO_CANCEL` \| `CAPTAIN_ASKED_EXTRA_MONEY` \| `CAPTAIN_UNREACHABLE` \| `CAPTAIN_NOT_MOVING` \| `LONG_WAIT_TIME` (always free), or rider-side `WRONG_LOCATION` \| `PLAN_CHANGED` \| `BOOKED_BY_MISTAKE` \| `OTHER`. Fee (`cancellationFeePaise`, 0 = free): free while `searching`, for pilot-fault reasons, and ≤ 120 s after the pilot was assigned; otherwise the fare rule's `cancellationFeePaise` (default 0). A pilot-fault reason also blocks that pilot for this rider for 30 min (`rider_driver_blocks`, excluded from both dispatch paths) and bumps the pilot's `cancellationFlags`. `rematch: true` (pilot-fault reasons only, pilot assigned): same ride goes back to `searching` without that pilot and the ride is returned; otherwise the ride ends `cancelled_by_rider`. `RIDE_IN_PROGRESS` 409 once the trip started; retry on an already-cancelled ride is a no-op. Ride payload adds `cancelFeePaise` (fee if cancelled now for a rider-side reason). Admin cancel: `POST /admin/rides/:id/cancel` |
| POST | `/rides/:id/boost` | rider | **live** | `{ boostPaise }` = the TOTAL extra the rider wants on top of the fare (paise, not an increment: a retry or double tap never charges twice; same value again = no-op). Only while the ride is `searching` or `no_pilot_found`; must be a multiple of `dispatch.boostStepPaise`, above any current boost, and at most `dispatch.boostMaxPaise` (`BOOST_INVALID` 400; `BOOST_DISABLED` 400 when the cap is 0; `RIDE_STATE_INVALID` 409). Adds to `fareTotalPaise` / `fare.totalPaise` and sets `boostPaise` + `fare.boostPaise`; a `no_pilot_found` ride goes back to `searching` with a fresh `searchExpiresAt`. The extra goes to the pilot in full (settlement takes commission on the fare without it). Step and cap are sent to the app in bootstrap `matchingHints.boostStepPaise` / `boostMaxPaise` |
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
| GET | `/places/mine` | `{ saved: [{ label: 'home'\|'work', name, address, lat, lng }], recents: [{ name, address, lat, lng, lastUsedAt }] }`. Recents: most-recently-used **destinations** only (ride `drop`), from the last 30 rides, newest first, max 6. 0/0 coordinates are skipped; drops within 50 m of a newer one collapse to the newest, and a repeated real title keeps only its newest. Placeholder/empty names are returned as saved (the app labels them). Saved places are not excluded. Zero Google calls. `POST /rides/estimate`: a missing/placeholder `drop.name` is replaced server-side by a reverse-geocoded place name |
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
| GET | `/rider/wallet` | rider | planned | Wallet + Account screens. `{ creditsPaise, promos: [{ code, title, description }], referral: { code, rewardPaise }, rider: { name, rating } }`. Requested only when the `wallet` flag is on; any failure shows empty states (₹0.00, no promos). Money is display-only in the app |
| POST | `/rider/referral/apply` | rider | planned | `{ code }` — an invite code from a friend. Only offered when the `referrals` flag is on. Server validates (one per rider, not your own code); invalid → 4xx and the app says "That code didn't work" |
| — | promo codes | rider | **live** | no new endpoint: the rider saves a code in Wallet (needs the `coupons` flag), the booking screen pre-fills it and `POST /rides/estimate { couponCode }` validates it and returns `discountPaise` |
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
| GET | `/config/services` | public | **live** | `{ services: [{ serviceKey, displayName, isVisible, isComingSoon, comingSoonMessage, sortOrder }] }` sorted by `sortOrder`. Customer app polls on start / Home load / pull-to-refresh / resume |
| GET | `/admin/service-visibility` | admin | **live** | All 4 service configs |
| PATCH | `/admin/service-visibility/:serviceKey` | admin | **live** | `{ isVisible?, isComingSoon?, comingSoonMessage? }`. `isVisible:false` clears Coming Soon; Coming Soon on a hidden service → 409. Audit `service.update` |
| POST | `/admin/service-visibility/enable-all` | admin | **live** | All services Live. Audit `service.enable_all` |
| POST | `/notifications/token` | rider/pilot | **live** | `{ token, platform, appVersion?, notificationsEnabled }`. Upserts `device_tokens`; a token moves to the new user if another account signs in on the same phone |
| DELETE | `/notifications/token` | rider/pilot | **live** | `{ token }`. Call on logout |
| GET | `/notifications` | rider/pilot | **live** | `?page&limit&category=ride\|chat\|offer\|earnings\|kyc\|safety\|account` → `{ items[{id,title,body,category,type,imageUrl,isRead,data,createdAt}], unreadCount }` |
| PATCH | `/notifications/:id/read`, `/notifications/read-all` | rider/pilot | **live** | |
| PATCH | `/notifications/preferences` | rider/pilot | **live** | `{ promoOptIn }`: campaigns skip opted-out users |
| POST | `/admin/notifications/audience-count` | admin | **live** | `{ audience, targetPhone?, areaFilter? }` → `{ users, devices, cappedUsers, matchedUsers, quietHours }` — exact filtered count shown before sending or scheduling (excludes users already capped) |
| POST | `/admin/notifications/broadcast` | admin | **live** | `{ audience, targetPhone?, title≤65, body≤200, imageUrl?, deepLinkRoute, saveToInbox, areaFilter?, scheduledAt? }`. `areaFilter` = `{ cityId }` **or** `{ centerLat, centerLng, radiusKm }` (never both; not with `single_phone`). Riders are placed by last ride pickup / last fare search, pilots by live position; unplaceable users are skipped. Without `scheduledAt` → sends now, returns campaign stats + `cappedUsers`. With `scheduledAt` (ISO, ≥ 1 min ahead) → `{ id, status:'scheduled', scheduledAt, heldForQuietHours }`; a cron (odd minutes, IST) sends it when due. **Guardrails (bulk audiences):** send-now is 409 `QUIET_HOURS` between 22:00–08:00 IST; a scheduled campaign inside quiet hours is held until 08:00 IST; max 1 broadcast/nudge per user per 24 h (`notification_send_logs`). `single_phone` is exempt. Audit `notification.broadcast` / `notification.schedule` |
| PATCH | `/admin/notifications/campaigns/:id/cancel` | admin | **live** | Cancels a `scheduled` campaign → `{ id, status:'cancelled' }`. 409 `CAMPAIGN_NOT_CANCELLABLE` if already sending/sent/cancelled; 404 unknown. Audit `notification.cancel` |
| GET | `/admin/notifications/campaigns` | admin | **live** | paginated history |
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

## Student ID verification

Student coupons need an admin-approved ID that has not expired (server clock). DOB no longer grants eligibility; `MIN_SIGNUP_AGE` still gates the account.

- `POST /uploads/presign` with `folder: "student"` (rider token, JPEG/PNG/WebP) returns a private key under `student/<riderId>/`.
- `POST /rider/student-verification` (rider) `{ collegeName (3-120), frontKey, backKey }`. 409 `STUDENT_ID_PENDING` while under review, 409 `STUDENT_ID_APPROVED` while valid. Allowed again after rejection or expiry.
- `GET /rider/me` adds `studentStatus` (`none|pending|approved|rejected|expired`), `studentCollegeName`, `studentRejectionReason`, `studentVerifiedUntil`; `isStudentEligible` is approved AND unexpired.
- `GET /admin/kyc/students?status=pending|approved|rejected|all&page&limit` returns rows with 5-minute signed `studentIdFrontUrl` / `studentIdBackUrl`, plus `pending` total. `GET /admin/kyc/students/count` feeds the tab badge.
- `PATCH /admin/kyc/students/:riderId/review` `{ action: approve|reject, rejectionReason? }`. Approve sets valid-until to now + 365 days. Both push to the rider (`STUDENT_ID_APPROVED` / `STUDENT_ID_REJECTED`) and write an audit log.

## Pilot onboarding (sign-up checklist)

Progress is saved on the server after every step (`draft` → `submitted` → `approved` / `rejected`), so closing the app never loses uploads. All routes need a pilot token.

- `GET /pilot/onboarding/cities` enabled cities `{ slug, name, services }`.
- `PUT /pilot/onboarding/profile` `{ language: en|te, citySlug, vehicleType, name, dob (18+), gender, referralCode? }`. `gender` is only what the pilot declares; the admin-verified `gender` that drives Shakti is set at approval.
- `PUT /pilot/kyc/documents/:docId` `{ key, backKey?, meta? }` saves one document (`key`s come from `POST /uploads/presign` with `folder: "kyc"`; the app compresses to 1280 px JPEG first). `meta` is validated per document (DL number + expiry, RC plate/model/year, insurance and permit expiry, Aadhaar last 4 digits, PAN last 4 characters). Unknown keys are dropped; a full Aadhaar number is refused. `DELETE` removes one.
- `POST /pilot/kyc/submit` `{ acceptedRules: true }` requires the profile and every required document. 409 `KYC_PENDING` / `KYC_APPROVED` when locked.
- `GET /pilot/kyc` returns `onboarding`, `profile`, `canSubmit`, `payoutSet` and `documents[]` with `{ id, label, required, sides, camera, hint, fields[], state, rejectReason, meta }`. `state` is `pending | uploaded | in_review | approved | action_needed`.
- Documents per vehicle: selfie, DL, RC, vehicle photo, insurance, Aadhaar (PAN optional); auto and logistics also need the commercial permit. Admin config `kycDocumentsByVehicle` can change which are required, but only from these ids.
- `GET|PUT|DELETE /pilot/payout` optional, any time. Bank: `{ method: "bank", holderName, accountNumber, confirmAccountNumber, ifsc }`; UPI: `{ method: "upi", upiId }`. The full account number is AES-256-GCM encrypted (`PAYOUT_ENC_KEY`) and never returned; responses carry `accountLast4` only.
- Admin: `GET /admin/kyc/:pilotId` adds `declaredGender`, `dob`, `age`, `payout` (masked) and per-document `backUrl` + `fields[]`. `POST /admin/kyc/:pilotId/reject` accepts `docs: [{ docId, reason }]` for a per-document reason. Approve needs every required document on file.

## Admin login

`ADMIN_LOGINS` values are scrypt hashes in production (`npm run hash-password -- "<password>"`); plaintext is rejected at startup when `NODE_ENV=production`.

## Admin place search (Service areas)

Server-side Google lookups (server key; the browser never holds it). Admin JWT required. Results cached 1 h, 60 searches/min per admin. Biased to the first enabled city, else Telangana.

- `GET /api/v1/admin/maps/places?q=<text>` → `{ items: [{ name, formattedAddress, lat, lng }] }` (top 5 in India). Places Text Search first; falls back to the Geocoding API when Places (New) is not enabled for the key. Google refusals return `502 MAPS_UPSTREAM` with Google's status in the message and are logged with the upstream message.
- `GET /api/v1/admin/maps/geocode?q=<town>` → `{ lat, lng, formattedAddress, name }`; `404 PLACE_NOT_FOUND` when nothing town-level matches (country/state-only answers are rejected).
- `POST /api/v1/admin/cities`: `center` is now optional. Omitted on create, the server geocodes `<name>` (400 `VALIDATION_ERROR` if not found). Omitted on edit, the current centre is kept. The response now includes `center: { lat, lng }`.

### Prila Shakthi (estimate / book / cancel)
- `POST /rides/estimate` accepts `shakthiRequested` (bike, auto). 403 `SHAKTHI_UNAVAILABLE` (city off), `SHAKTHI_INELIGIBLE` (not a woman rider), `SHAKTHI_BLOCKED`. Response adds `shakthiRequested` and, for eligible riders, `shakthiAvailability: {bike, auto}`. Bootstrap `city.shakthiEnabled`.
- Rider cancel reason `PILOT_IDENTITY_MISMATCH` (Shakthi ride, Captain assigned, trip not started): fee 0. Pilot cancel reason `MALE_PASSENGER_ON_SHAKTHI`: no penalty.
- `POST /pilot/online` fails with 403 `SAFETY_PAUSED` while the pilot is paused. Pilot KYC status carries `shakthi {eligible, onlyMode, allowDaytimeParcels, safetyPaused}` and `genderLocked`.

## Coupons

Customer (all `COUPONS_DISABLED` 403 when `couponsEnabled=false`):
- `GET /api/v1/coupons/available?citySlug=&serviceType=&paymentMethod=&farePaise=` → `{ items[] }` (public, live, unexhausted, not used up by this rider, audience-eligible). Each item: `code, title, description, discountType, discountValue, maxDiscountPaise, minFarePaise, expiresAt, daysOfWeek (0=Sun, IST), serviceTypes, citySlugs, paymentMethods, requiresShakthi, audience, remainingUserUses, remainingTodayUses, applicable` (+ `discountPaise` when `farePaise` is sent). `remaining*Uses` is the rider's uses left (`null` = no such limit).
- `POST /api/v1/coupons/validate` `{ code, citySlug|cityId, serviceType, farePaise, paymentMethod, shakthiRequested? }` → `{ code, title, discountPaise, originalFarePaise, finalFarePaise }`. Rejections: `COUPON_INVALID | NOT_STARTED | EXPIRED | EXHAUSTED | MIN_FARE | NOT_APPLICABLE | NOT_TODAY | SHAKTHI_ONLY | AUDIENCE | USER_LIMIT | DAILY_LIMIT` (prefixed `COUPON_`). `available` items also carry `daysOfWeek`, `requiresShakthi`, `audience`; coupons that do not apply today (IST) or to this rider are left out.
- `POST /api/v1/rides` accepts optional `couponCode` (re-validated and reserved server-side). Ride responses include `couponCode, originalFarePaise, discountPaise, finalFarePaise`.

Admin (audited): `GET/POST /admin/coupons`, `PATCH /admin/coupons/:id`, `PATCH /admin/coupons/:id/toggle`, `POST /admin/coupons/:id/reactivate`, `GET /admin/coupons/:id/redemptions`. There is no delete route: coupons (and the two defaults) are permanent.
- List returns `{ items[], stats }`. Each item has the computed `status` (`active | scheduled | paused | expired | exhausted`), `isSystemDefault`, `presetKey`, `daysOfWeek`, `requiresShakthi`, `maxUsesPerUser` (null = unlimited), `maxUsesPerUserPerDay`, `redeemedCount`, `discountBurnPaise`. `stats = { activeCoupons, totalRedemptions, totalDiscountPaise, expiredOrInactive }` (renamed from `expiredOrExhausted`).
- `PATCH /:id/toggle` only **pauses**. Switching on returns 400 `COUPON_REACTIVATE_REQUIRED`. `PATCH /:id` cannot set `isActive`, and a PATCH only changes the fields it names.
- `POST /:id/reactivate` `{ confirmText, expiresAt?, maxTotalUses? }`: `confirmText` must be `CONFIRM` (trimmed, case-insensitive) else 400 `CONFIRM_REQUIRED`. Expired custom coupon needs a future `expiresAt` (`COUPON_NEW_EXPIRY_REQUIRED` / `COUPON_EXPIRY_PAST`); exhausted needs `maxTotalUses` above `usedCount`, or `null` for unlimited (`COUPON_NEW_LIMIT_REQUIRED` / `COUPON_NEW_LIMIT_INVALID`). An already-live coupon returns 409 `COUPON_ALREADY_ACTIVE`. Audited as `coupon.reactivate`.
- Default coupons (`isSystemDefault`): `PATCH` may change limits only; `discountType`, `discountValue`, `daysOfWeek`, `requiresShakthi`, `audience` return 400 `COUPON_DEFAULT_LOCKED`.
