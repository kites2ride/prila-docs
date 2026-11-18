# Prila Config Keys

Admin/backend-controlled configuration. Every key: Zod schema, versioned document, ~60s in-memory cache, admin editor, `AdminAuditLog` on change.

**Bootstrap:** `GET /api/v1/app/bootstrap?app=customer|pilot&platform&build` returns the relevant subset for the client.

Apps keep last-good copy and fail open to safe defaults (except maintenance + required update).

## Singletons (one document per key)

| Key | Shape (summary) | Default (proposal) | Readers | Notes |
|-----|-----------------|--------------------|---------|-------|
| `app_config_customer` | feature flags, home layout, languages, location interval hints, cancel/rating lists refs | flags mostly `false`; home tiles Bike/Auto/Parcel·Logistics; langs `en,te` | customer app, admin | Never put money here |
| `app_config_pilot` | feature flags, KYC doc list by vehicle type, location update interval/distance, languages | KYC: DL, RC, ID, selfie, bank/UPI; location interval from matching-related ops | pilot app, admin | Background location only while online |
| `app_update` | per app × platform: `{ minBuild, latestBuild, storeUrl }` | `0` disables rule | both apps (also public update-policy), admin | build &lt; min → required; &lt; latest → optional once/run |
| `home_promo` | per app (`customer`/`pilot`): `enabled`, `title` (≤60), `body` (≤140), `cta` (≤24), `imageUrl` (https only), `deepLink` (`prila://…` or https), `frequency`, `audience` (`all`/`new`/`city` + `cityIds`), `startsAt`/`endsAt` (ISO, edited in IST), `campaignId` (required when frequency=once). Bootstrap hides the promo outside the window / for non-matching cities | empty / disabled | customer (and pilot if used), admin | Not during required update, active ride, onboarding |
| `matching` | search radius m, batch size, accept timeout s, retries, max search time s, quote TTL s | e.g. radius 3000, batch 5, accept 15s, max search 120s, quote TTL 120s | legacy `$geoNear` when dispatch off; quote TTL always | Keep for rollback + quote TTL |
| `dispatch` | enabled, h3Resolution, maxRingK, minCandidates, maxPickupDistanceM, offerTimeoutSec, batchSize, researchDelaySec, maxSearchSec, locationTtlSec, sweep/persist intervals, maxAccuracyM | enabled true; res 8; ring 3; min 5; 3000m; **15s**; batch 5; research 5s; max 120s; ttl 30s | backend dispatch hot path; admin | **Tune with real data**; `enabled:false` → `$geoNear` |
| `surge` | enabled, h3Resolution, windowMin, table[], maxMultiplier | enabled **true**; res 7; window 10m; table <1.5→1×, 1.5→1.2×, 2.5→1.4×, 4→1.5×; max 1.5 | estimate (snapshot into quote, before coupon, inside the city cap); admin heatmap | Demand = different riders asking in the window (refreshes count once). Existing databases keep their stored value: turn it on in admin → Surge |
| `pilot_quality` | minRatingToGoOnline, maxCancelRate7d, minTripsForCancelRate, autoSuspendEnabled | 3.0 / 0.5 / 5 / false | pilot go-online gate; admin editor | Suspension is admin action in v1 |
| `support` | support phone, WhatsApp, SOS numbers, terms URL, privacy URL | TBD with owner | both apps, admin | |
| `maintenance` | `{ enabled, message, allowAdmin }` | `enabled: false` | bootstrap both apps, admin | Blocks app UX when enabled |
| `zones` | geo-fencing rules — see section below | enforce on, drop inside on, pilots inside on | estimate/book/pilot online/bootstrap; admin "Zone rules" | Zones themselves are the `zones` collection |
| `maps` | Google cost controls — see section below | cheapest safe settings | backend maps module + estimate; admin "Maps (cost)" | `enabled:false` = zero Google calls |

## Feature flags (inside app configs)

| Flag | Default | Who | Purpose |
|------|---------|-----|---------|
| `wallet` | off | customer, pilot | Wallet screens |
| `parcel` | off until city enables | customer | Parcel service tile |
| `online_payments` | off until ~day 15 | customer | UPI online; cash always available |
| `upi` | off until ~day 15 | customer | Alias/flag for UPI path |
| `coupons` | off | customer | FIRST100 / RIDE5 / code entry at estimate |
| `student_coupon` | off | customer | STUDENT1 — requires `studentVerified` |
| `prila_shakti` | off | customer | Female rider can request female-only matching |
| `prila_shakti_strict` | on (when Shakti on) | matching | Hard filter female pilots only (vs soft preference later) |
| `collect_cancel_dues_on_next_ride` | off | customer | Ola-style cancel dues — deferred |
| `referrals` | off | customer | |
| `scheduled_rides` | off | customer | |
| `chat` | off | both | In-ride chat |

## Collections (not singletons, still admin-controlled)

| Collection | Fields (summary) | Readers | Notes |
|------------|------------------|---------|-------|
| `cities` | name, slug, timezone, enabled, services[] | bootstrap (city resolve), admin | |
| `zones` | cityId, GeoJSON polygon, enabled | serviceability, admin map editor | |
| `services` | type `bike` \| `auto` \| `parcel` \| `logistics`, name, iconUrl, order, enabled, capacity, maxWeightKg? | bootstrap home tiles, admin | Parcel ≤5 kg; Logistics >5 kg |
| `fare_rules` | per city × service: base, perKm, perMin, minFare, night, surge, waiting, cancelFee, platformFee | estimate only on server | Snapshot version onto ride |
| `cities.pricing` | per city: nightStart, nightEnd ("HH:MM", city timezone, may cross midnight; same = off), rushHours[{start,end,multiplier 1–1.5}] (max 6), maxMultiplier (1–1.5) | 22:00–06:00; no rush bands; cap 1.5 | estimate (night uses the fare rule's nightMultiplier) | Admin → Cities → Pricing times. Cap limits night × rush × demand × traffic vs the normal fare |
| `commission_rules` | per city (optional per service): mode `percentage` \| `fixed` \| `subscription`, value/paise, subscriptionPeriod? | ledger + admin | All three modes supported; clear labels |
| `cancellation_reasons` | code, label, actor (rider/pilot), active | apps, admin | |
| `rating_tags` | code, label, for (rider/pilot), active | apps, admin | |
| `nudge_rules` | trigger, audience, delay, message, deep link, enabled, cooldown | cron worker, admin | Daily cap from config |

## Bootstrap payload (conceptual)

```ts
{
  version: number,
  maintenance: { enabled: boolean, message?: string },
  update: { minBuild: number, latestBuild: number, storeUrl: string, mode: 'none'|'optional'|'required' },
  flags: Record<string, boolean>,
  city?: { id, slug, name, services: ServiceTile[] },
  home?: { tilesOrder, promoSection, recentPlacesEnabled },
  matchingHints?: { acceptTimeoutSec, searchRadarCopy? }, // display only
  support: { phone, whatsapp, sos, termsUrl, privacyUrl },
  languages: string[], // e.g. ['en','te']
  topics: { city?: string, segments: string[] },
  kycDocuments?: KycDocReq[], // pilot
  copy?: { promos?, notifications? }
}
```

## `zones` (geo-fencing)

| Field | Default | Meaning |
|-------|---------|---------|
| `enforce` | `true` | Master switch. Also inactive while **no enabled service zone exists** (fresh install stays open until ops draw the first zone) |
| `requireDropInside` | `true` | Drop must be inside a service zone of the **same city** as the pickup (cross-zone trips within a city are fine) |
| `pilotMustBeInside` | `true` | Pilots go online only inside a service zone that allows their vehicle type |
| `showOutlineOnMap` | `false` | Apps may draw zone outlines from `GET /app/zones` |
| `outOfAreaMessage` / `dropOutOfAreaMessage` / `blockedMessage` / `pilotOutOfAreaMessage` | friendly English copy | Shown verbatim by the apps |

**Zone document:** `{ cityId, name, type: service|blocked, services[] (empty = all), district, enabled, version, areaKm2, polygon (GeoJSON, 2dsphere) }`. Blocked zones stop **pickups** only and override service zones. Disabling a city closes its zones.

## `maps` (Google Maps Platform cost controls)

| Field | Default | Why |
|-------|---------|-----|
| `enabled` | `true` | Kill switch. Off → autocomplete/place/reverse `MAPS_UNAVAILABLE`; estimate uses straight-line fallback |
| `autocompleteMinChars` | `3` | Shorter queries answered locally (free) |
| `autocompleteRateLimitPerMin` | `30` | Per user |
| `placeRateLimitPerMin` / `reverseRateLimitPerMin` | `20` / `20` | Per user |
| `autocompleteDebounceMs` | `400` | Client hint (sent in bootstrap `maps`) |
| `localMinHitsToSkipGoogle` | `3` | Landmarks are searched first; this many local hits → Google is not called (0 = always also ask Google) |
| `languageCode` / `regionCode` | `en` / `IN` | English place names; results restricted to India |
| `biasRadiusM` | `20000` | Bias circle around user (or launch city centre); Google max 50 km |
| `timeoutMs` | `4000` | Then `MAPS_UNAVAILABLE` / route fallback |
| `routeTrafficAware` | `false` | `true` = live traffic in the fare (extra jam minutes × per-minute rate, inside the city cap; rider sees "Heavy traffic" when it adds ≥ 3 min). Pricier Compute Routes SKU; also requests `staticDuration` |
| `routeTravelModeByService` | bike/parcel `TWO_WHEELER`, auto/logistics `DRIVE` | Cache shares routes across services with the same mode |
| `routeCacheTtlSec` | `900` | Same pickup/drop (~11 m) → no new call on refresh |
| `routeFallbackRoadFactor` | `1` | Straight-line × factor when Google unavailable (ops may set ~1.3) |
| `reverseCacheTtlSec` / `placeCacheTtlSec` | `86400` | Max 30 days (Google ToS for cached lat/lng) |

Secrets are **not** config: `GOOGLE_MAPS_SERVER_KEY` lives only in the server `.env`.

## Cache and audit

- Server: ~60s in-memory cache per singleton key; bump `version` on PATCH.
- Admin PATCH → Zod validate → write → `AdminAuditLog` `{ actor, key, before, after, at }`.
- Clients: secure storage last-good; built-in safe defaults for cold start only — **no business numbers in Flutter**.

## Changelog

| Date | Change |
|------|--------|
| 2026-11-11 | Initial key list from Phase 0 product brief |
| 2026-11-11 | Phase 6: home_promo admin editor live; nudge_rules cron wired |
| 2026-11-15 | `maps` singleton (Google cost controls) |
| 2026-11-15 | `zones` singleton + zone type/services/version |
| 2026-11-15 | `maps.localMinHitsToSkipGoogle`; `landmarks` collection (admin-controlled) |
| 2026-11-18 | Form editors for app_config_*, home_promo, dispatch, surge, maps, pilot_quality. Bounds, units, flag catalog and risk badges live in backend `configMeta.ts` / `settingsCatalog.ts` and are served by `GET /admin/config/:key/meta`; add new flags/fields there. Schemas tightened (dispatch/surge/pilot_quality ranges, surge table rules, offerTimeoutSec < maxSearchSec). `dispatch.sweepIntervalSec` / `persistIntervalSec` apply only after a backend restart |
| 2026-11-18 | Form editors for support, maintenance, app_update. Validation: phone/SOS digits-only, https-only links, maintenance needs a message when on, app_update store links limited to Google Play / App Store, latestBuild ≥ minBuild, store link required when minBuild > 0. Forced-update and maintenance-on saves need a typed confirmation. `maintenance.allowAdmin` is stored but not enforced by the backend. Update-policy cache now cleared on save |
| 2026-11-18 | Form editor for zones (zone rules); default out-of-area messages defined once in backend `settingsCatalog.ts`. Raw-JSON config editor removed from admin — every config key now has a form |
