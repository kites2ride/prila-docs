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
| `dispatch` | enabled, h3Resolution, maxRingK, minCandidates, maxPickupDistanceM, offerTimeoutSec, batchSize, researchDelaySec, maxSearchSec, **boostStepPaise, boostMaxPaise**, locationTtlSec, sweep/persist intervals, maxAccuracyM, **rankWeightDistance / rankWeightRating / rankWeightIdle, rankIdleCapMin, rankNeutralRating, rankMinRatings** | enabled true; res 8; ring 3; min 5; 3000m; **15s**; batch 5; research 5s; max 120s; boost step 1000 / cap 5000 paise (₹10 / ₹50, cap 0 = off); **blockSelfRides true** (a pilot cannot accept a ride booked from a rider account with the same phone; logged as a fraud flag); ttl 30s; **ranking: weights 0.6 distance / 0.2 rating / 0.2 idle, idle cap 30 min, neutral rating 4.0 below 5 ratings** (lowest score offered first) | backend dispatch hot path; admin | **Tune with real data**; `enabled:false` → `$geoNear` |
| `surge` | enabled, h3Resolution, windowMin, table[], maxMultiplier | enabled **true**; res 7; window 10m; table <1.5→1×, 1.5→1.2×, 2.5→1.4×, 4→1.5×; max 1.5 | estimate (snapshot into quote, before coupon, inside the city cap); admin heatmap | Demand = different riders asking in the window (refreshes count once). Existing databases keep their stored value: turn it on in admin → Surge |
| `pilot_quality` | minRatingToGoOnline, maxCancelRate7d, minTripsForCancelRate, autoSuspendEnabled | 3.0 / 0.5 / 5 / false | pilot go-online gate; admin editor | Suspension is admin action in v1 |
| `support` | support phone, WhatsApp, SOS numbers, terms URL, privacy URL | TBD with owner | both apps, admin | |
| `account_menu` | Customer Account tab: sections → items (title/subtitle/body per language, icon, tint, status, flag, action) — see "Account menu" below | tiles: My Rides / Wallet / Notifications | customer app, admin | Layout + copy only. **Never put money, secrets or user data here.** Missing key → app shows built-in nav tiles only |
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
| `prila_shakti_strict` | on (when Shakti on) | matching | Hard filter female pilots only (vs soft preference later). **No fallback**: a rider with no Shakti Captain gets an explicit choice in the app, never a silent switch |
| `age.minSignupAge` (`MIN_SIGNUP_AGE`) | 17 | customer (`app_config_customer`) | Rider must be at least this old (server computes age from DOB in IST) |
| `age.studentMinAge` (`STUDENT_MIN_AGE`) | 17 | customer | Student coupon / badge lower bound |
| `age.studentMaxAge` (`STUDENT_MAX_AGE`) | 21 | customer | Student coupon / badge upper bound (use 19 for under-20 only) |
| `collect_cancel_dues_on_next_ride` | off | customer | Ola-style cancel dues — deferred |
| `referrals` | off | customer | Customer-facing flag for the referral UI. The referral endpoints themselves are always on (programme values are env keys below) |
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
| `service_configs` | serviceKey `bike` \| `auto` \| `parcel` \| `logistics` (unique), displayName, isVisible (default true), isComingSoon (default false), comingSoonMessage (default "Launching soon in your area!"), sortOrder 1–4 | customer Home grid (`GET /config/services`), booking guard (`POST /rides`), admin → Services Control | Hidden overrides Coming Soon. Seeded on server start. Hidden/Coming Soon service → `POST /rides` 403 (`SERVICE_UNAVAILABLE` / `SERVICE_COMING_SOON`). Distinct from `services.enabled` (fares/vehicle availability) |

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

## Home extras (bootstrap)

- `city.services[]` items may carry `subtitle` (≤40 chars) and `badge` (≤14 chars), each a string or `{ "en": "...", "te": "..." }`. Missing → the app's defaults (bike badge "Fastest").
- `promo` (`home_promo`) drives the dark banner: `enabled`, `title`, `body`, `cta` (button label, default "Apply") and `deepLink` — an **https URL** or `/notifications` / `/saved-places`. No valid `deepLink` → the banner shows without a button.
- The "Pickup from" address is the rider's current location reverse-geocoded by `GET /maps/reverse` (once per app session, no permission prompt).

## Account menu (`account` in the bootstrap payload)

Everything in the customer Account tab except the device-level rows (profile card, SOS, dark mode, language, log out) comes from here. Ops can add, hide, reorder or re-word rows without an app release. Edited in admin → App config → Account menu; audited like every config.

```jsonc
"account": {
  "sections": [
    { "id": "quick", "layout": "tiles",            // tiles | list | hero
      "items": [
        { "id": "rides",  "title": {"en":"My Rides","te":"నా రైడ్స్"}, "icon": "rides",
          "action": {"type":"tab","value":"rides"} },
        { "id": "offers", "title": {"en":"Offers","te":"ఆఫర్లు"}, "icon": "offer", "tint": "#FF6B3D",
          "action": {"type":"page"} }                // opens /account/offers (generic page)
      ] },
    { "id": "money", "layout": "list", "title": {"en":"Money & rewards","te":"డబ్బు & రివార్డులు"},
      "items": [
        { "id": "coins", "title": {"en":"Prila Coins"}, "subtitle": {"en":"Earn on every ride"},
          "body": {"en":"Longer text for the generic page"}, "icon": "coin", "tint": "#FFA000",
          "status": "soon",                          // soon = "Soon" pill + "Coming soon" page; live = normal
          "flag": "coins",                           // optional: hidden unless flags.coins == true
          "enabled": true,
          "action": {"type":"page"} }
      ] },
    { "id": "earn", "layout": "hero",
      "items": [ { "id": "become-pilot", "title": {"en":"Become a Pilot"}, "subtitle": {"en":"Earn with Prila"},
                   "icon": "bike", "action": {"type":"url","value":"https://prila.in/pilot"} } ] }
  ]
}
```

**Rules the app enforces (anything else is silently dropped, never crashes):**

| Field | Allowed |
|-------|---------|
| `id` | `^[a-z0-9][a-z0-9-]{0,39}$` (section and item) |
| text | plain string (= English) or `{ "<2-3 letter lang>": "…" }`; title ≤60, subtitle ≤90, body ≤600, section title ≤40 chars; shown as plain text only (no HTML/markdown) |
| `icon` | one of: rides wallet bell offer card coin pass badge gift shield contacts umbrella claim redeem work group bike help info star home place language lock doc (unknown → generic icon). New names need an app release |
| `tint` | `#RRGGBB` |
| `layout` | `tiles` (2-column quick tiles) · `list` (card of rows) · `hero` (solid dark highlight card) |
| `status` | `live` · `soon` |
| `action.type` | `page` (generic `/account/<id>` page) · `tab` (`rides`\|`wallet`) · `route` (only `/notifications` and `/saved-places`; new routes need an app release) · `url` (**https only**, no credentials in the URL, opens in the external browser) |
| limits | ≤12 sections, ≤24 items per section |

Backend Zod schema should mirror the table (reject, don't just trim) and the admin editor should preview the result. When a feature gets a real screen, the app team adds a dedicated route for its `id`; ops then flips `status` to `live`.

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
| 2026-11-27 | `service_configs` collection: per-service Show in App / Coming Soon control |
| 2026-11-27 | Notifications: `device_tokens`, `notification_campaigns` collections; inbox gains category/type/imageUrl/isRead. Env `PUSH_DATA_ONLY_RIDE_OFFERS=true` switches pilot ride offers to data-only pushes (22 s TTL): turn on only after the pilot app with the background handler is released |
| 2026-11-18 | Form editors for app_config_*, home_promo, dispatch, surge, maps, pilot_quality. Bounds, units, flag catalog and risk badges live in backend `configMeta.ts` / `settingsCatalog.ts` and are served by `GET /admin/config/:key/meta`; add new flags/fields there. Schemas tightened (dispatch/surge/pilot_quality ranges, surge table rules, offerTimeoutSec < maxSearchSec). `dispatch.sweepIntervalSec` / `persistIntervalSec` apply only after a backend restart |
| 2026-11-18 | Form editors for support, maintenance, app_update. Validation: phone/SOS digits-only, https-only links, maintenance needs a message when on, app_update store links limited to Google Play / App Store, latestBuild ≥ minBuild, store link required when minBuild > 0. Forced-update and maintenance-on saves need a typed confirmation. `maintenance.allowAdmin` is stored but not enforced by the backend. Update-policy cache now cleared on save |
| 2026-11-18 | Form editor for zones (zone rules); default out-of-area messages defined once in backend `settingsCatalog.ts`. Raw-JSON config editor removed from admin — every config key now has a form |
| 2026-11-29 | `app_config_customer.age` (min signup age, student age range). Editable in admin → App config; returned in `/app/bootstrap` as `age` |

## app_config_customer.couponsEnabled

Boolean, default `false`. Master kill switch for admin-managed coupons (Admin → Growth → Coupons). Also returned in bootstrap.

### Default recurring coupons (documents in the `coupons` collection, not config keys)

Seeded insert-only at server start and by `npm run seed`; a restart never overwrites an admin edit or the on/off state. Both start **OFF**, public, evergreen (`expiresAt` empty).

| Code | presetKey | Offer | Rule | Admin-tunable |
|---|---|---|---|---|
| `SHAKTHI50` | `shakthi_wednesday` | 50% off, max ₹50 | Wednesday on the Asia/Kolkata calendar, Prila Shakthi rides only (woman rider, not blocked), 2 uses per rider per IST day | max discount, min fare, per-day cap, total uses |
| `STUDENT10` | `student_daily` | 10% off, max ₹25 | every day, approved and unexpired Student ID, 4 uses per rider per IST day | same |

If a custom coupon already owns one of these codes, the seed skips it and logs a warning.


## Support contact (`SupportConfig` collection, singleton `_id: "default"`)
Separate from the older `support` ConfigSingleton key. Edited in Admin, read pre-login by both apps via `GET /api/v1/public/support-config`.
Fields: `pilotSupportPhone`, `pilotSupportWhatsApp`, `customerSupportPhone`, `customerSupportWhatsApp`, `supportHoursEn`, `supportHoursTe`, `updatedByAdminId`, `updatedAt`.
Env (first-run seed only, never overwrites an admin edit): `SUPPORT_PHONE`, `SUPPORT_WHATSAPP`; both pilot and customer numbers start from them. Unset or malformed seeds as empty. Created on first read/write (no separate migration step; Mongo).

## Referral programme (admin-editable `ReferralSettings`; Admin → Settings → Referrals)

One singleton Mongo document (`_id: "default"`), the only source of truth for the rules. Auto-seeded with the defaults at server start and created lazily on first read, so a fresh database never lacks it. Money is integer PAISE here (the public config endpoint converts to rupees). Edit via `GET/PUT /api/v1/admin/settings/referrals`; the apps read `GET /api/v1/public/referral-config`. Each `ReferralRecord` snapshots the trips/reward at creation, so later edits do not move the goalposts for existing referrals; coupons are issued from the settings live at the moment of qualification.

| Field | Default | Meaning |
|---|---|---|
| `enabled` | true | Off: applying/saving a referral code returns 400 `REFERRALS_DISABLED`; rewards for existing referrals are held (not paid) until it is on again |
| `riderRequiredTrips` | 1 | Completed rides the referred customer needs (1-50) |
| `riderRewardAmount` | 3000 | PAISE. Flat amount off of each referral coupon (Rs 30), never more than the fare. No percentage |
| `riderCouponValidityDays` | 30 | Validity of each coupon (1-365) |
| `pilotRequiredTrips` | 10 | Completed rides the referred pilot needs (also needs approved KYC) (1-500) |
| `pilotRewardAmount` | 10000 | PAISE credited to the referrer pilot's wallet (Rs 100) |
| `updatedAt`, `updatedByAdminId` | | Audit fields. Saves are audited as `referral_settings.update` |

The old env keys `PILOT_REFERRAL_REQUIRED_TRIPS`, `CUSTOMER_REFERRAL_REQUIRED_TRIPS`, `PILOT_REFERRAL_REWARD`, `CUSTOMER_REFERRAL_REWARD` and `REFERRAL_COUPON_EXPIRY_DAYS` were REMOVED (ignored if still set). Only the share links remain in env:

| Env key | Default | Meaning |
|---|---|---|
| `PILOT_APP_DOWNLOAD_URL` | `https://prila.example.com/pilot` | PLACEHOLDER: set the real store/landing link. `?ref=<CODE>` is appended in share messages |
| `CUSTOMER_APP_DOWNLOAD_URL` | `https://prila.example.com/app` | PLACEHOLDER, same |
