# Prila Decisions (ADR-lite)

Dated log. Append new entries; do not rewrite history.

---

## 2026-11-11 — Phase 0 workspace bootstrap

**Status:** Accepted (Phase 0 execution)

**Context:** Multi-app ride-hailing product (customer, pilot, admin, backend) needs shared rules/docs without a monorepo of application code.

**Decision:**

- Workspace repo `prila/` holds rules + docs only; `.gitignore` excludes the four project folders.
- Each of `prila-customer-app`, `prila-pilot-app`, `prila-admin`, `prila-backend` is its own git repo (`main`, Conventional Commits).
- Cursor `.cursor/rules/*.mdc` is the single source of truth; root and per-repo `CLAUDE.md` import them.
- ~80% behaviour is server/admin-driven via config singletons + bootstrap.
- MongoDB co-located with backend in v1; files on Cloudflare R2; push via FCM; OTP via DLT SMS (provider TBD).
- Money in paise; ride state machine server-authoritative; Flutter never calculates fares.

**Consequences:** Always open `prila/` in Cursor. Dependency installs and app scaffolds wait for owner approval of the Phase 0 proposed versions list.

---

## 2026-11-11 — Existing local Flutter folders

**Status:** Accepted — deleted by owner

**Decision:** `prila_customer/` and `prila_pilot/` removed. Canonical Flutter repos are `prila-customer-app/` and `prila-pilot-app/`.

---

## 2026-11-11 — App flavors: production only

**Status:** Accepted

**Context:** No separate staging/dev environments yet.

**Decision:** Ship and run **production** configuration only for both Flutter apps and treat admin/API env as a single prod-oriented setup for now. Do not add `dev`/`staging` flavors until the owner asks. Dart-define / env files should default to prod values when introduced in Phase 3.

---

## 2026-11-11 — Phase 6 ops + UI polish

**Status:** Complete

- FCM gated on `FIREBASE_SERVICE_ACCOUNT_PATH` (no-op until set)
- Analytics, devices/permissions, push inbox, reports, SOS, share trip, nudges cron
- Flutter + admin UI polish (shared widgets, ops pages)
- Details: `docs/features/phase-6-ops.md`

---

## 2026-11-11 — Phase 5 pilot money & quality

**Status:** Complete

- Append-only ledger on ride settle; cash → platform dues; incentives → wallet balance
- Payouts request/approve/pay; admin dues settle + suspend
- Earnings today/week/month IST; My Review from ratings
- Details: `docs/features/phase-5-pilot-money.md`

---

## 2026-11-11 — H3 dispatch (batch first-accept)

**Status:** Accepted

- **Dispatch** = in-memory H3 cell matching (not city-wide scan); dep `h3-js@^4.5.0`
- **Batch offer** (not sequential): closest idle pilots get the offer together; first accept wins; others `ride:offer_taken`
- Never offer pilots already `offered` / `on_ride`
- `dispatch.enabled` rollback to `$geoNear`; `surge.*` heatmap default **off**
- Details: `docs/features/dispatch.md`, rule `45-dispatch.mdc`

---

## 2026-11-11 — Phase 4 industry + growth hooks

**Status:** Accepted (Proceed to Phase 4)

- Match Uber/Ola/Rapido core: upfront quote, atomic first-accept, OTP start, REST truth + sockets
- Coupons: first ride, 5th-ride milestone, student-first — server rules, flags default **off**
- Prila Shakti: female↔female matching foundation; `prila_shakti` + `prila_shakti_strict`; default **off**
- Explicit gender fields (no name heuristics)
- Details: `docs/features/ride-industry-research.md`

---

## 2026-11-11 — Phase 3 Flutter dependency lock

**Status:** Accepted (Proceed to Phase 3)

- Riverpod + generator, freezed, json_serializable, Dio, go_router, flutter_secure_storage
- google_maps_flutter, geolocator, permission_handler, socket_io_client
- firebase_core / firebase_messaging (shared Firebase project; config files supplied later)
- package_info_plus, in_app_update, url_launcher, cached_network_image, intl
- l10n: **en + te** only
- No multi-flavor; `env/prod.json` via `--dart-define-from-file`

---

## 2026-11-11 — Product answers (Phase 0 close-out)

**Status:** Accepted

| Topic | Decision |
|-------|----------|
| App IDs | `com.prila.customer`, `com.prila.pilot` |
| Display names | Customer: **Prila**; Pilot: **Prila Pilot** |
| Launch services | Bike, Auto, Parcel (≤5 kg), Logistics (>5 kg). Home may group Parcel/Logistics; both are first-class service types |
| Font | Plus Jakarta Sans (bundled, SIL OFL) |
| Visual direction | Reference screens are **inspiration**, not pixel-perfect. Minimal, modern, professional; flat, zero-gradient, 85/10/5 neutral-charcoal-accent system (see UI_REFERENCE.md) |
| SMS OTP | Provider/DLT later via env; build SMS adapter stub now; no real send until configured |
| Domains / server | Owner provides later |
| Firebase | **One shared** project (all flavors) |
| Payments | Cash from day 1; **UPI online from day ~15** behind feature flag `online_payments` / `upi` |
| Pilot commission | Support **all three**: `% per ride`, `fixed fee`, `subscription` — admin-configurable, clear in ledger |
| KYC | Manual admin approve/reject in v1 |
| Languages | **English + Telugu** only (not Hindi for launch) |

---

## 2026-11-11 — Phase 1 dependency lock (backend)

**Status:** Accepted (proceeding to Phase 1 with these pins)

- Node 22 LTS, TypeScript ESM, Fastify 5, Mongoose 9, Zod 4, Socket.io 4, Vitest 5
- Auth: `@fastify/jwt` (primary); no separate `jose` unless needed later
- TypeScript: `^5.9` (stable line; avoid TS 7 until needed)
- Admin/Flutter deps remain proposed until their phases

---

## 2026-11-15 — Google Maps through the backend + geo-fencing

**Status:** Accepted (owner chose option A)

**Context:** Paid Google lookups (Places, Routes, Geocoding) need cost control and key safety; ops must decide where Prila operates.

**Decision:**

- Apps hold only map-display keys. Places / Geocoding / Routes go through `/maps/*` with the server key (IP-restricted). Routes is server-only regardless, because route distance sets the fare.
- Place Details requests `location,formattedAddress` only (Essentials SKU); the place name comes from the autocomplete suggestion.
- Recents, saved places and ops-curated landmarks are searched before Google (Step 4).
- Geo-fencing: pickup AND drop must be inside enabled service zones of the same city that offer the service; blocked zones stop pickups only and override service zones; pilots go online only inside service zones for their vehicle type. One shared decision function serves estimate, booking (re-check), go-online, bootstrap and the admin "Test a point".
- Enforcement stays off until the first service zone is drawn; disabling cities never re-opens service.
- Zone edits are validated server-side (no self-crossing, size limits), versioned (optimistic lock) and audited. No Google Drawing Library (removed May 2026).

**Consequences:** Demand turned away outside zones is stored per H3 cell for expansion decisions (90-day TTL). In-memory caches / limiters are per instance; move to Redis when we run more than one API instance.

## 2026-11-16 — Pilot navigation hands off to Google Maps / Apple Maps

**Status:** Accepted (owner)

**Context:** Pilots need turn-by-turn to pickup and drop. In-app navigation (Google Navigation SDK) is paid per trip, heavy, and needs extra review; every Indian ride app hands off to Google Maps.

**Decision:** The pilot trip screen shows Prila's own map (free mobile Maps SDK, stored route polyline, zero web-service calls) and a **Navigate** button that opens Google Maps (two-wheeler mode for bike/parcel on Android), falling back to Apple Maps on iPhone, then Google Maps web.

**Consequences:** No navigation cost to Prila; the pilot leaves the app while driving and returns to tap the next action. Android `<queries>` and iOS `LSApplicationQueriesSchemes` (`comgooglemaps`) were added. Also enabled core library desugaring in both apps (required by `flutter_local_notifications`; build-time only).

## 2026-11-16 — KYC review, pilot cancel, parcel payment

**Status:** Accepted (owner)

**Decision:**

- **KYC:** pilots submit documents to the server (`pending`). Admins get a red count badge on **KYC review** (polled every 30 s) and an optional desktop pop-up. Approve, or reject with a **mandatory reason** shown to the pilot word for word (optionally marking the wrong documents). Rejected pilots see "Your documents were rejected by the Prila admin. Reason: … Please contact admin" and can re-apply from the app, uploading only the documents marked wrong (the rest are kept on the server, so this also works after a reinstall). Only approved pilots can go online.
- **Documents are private:** stored under `kyc/<pilotId>/`; no public URL is returned; admins view them through 5-minute signed links; the approved selfie is shown to riders through a 1-hour signed link. *Ops: make sure the R2 bucket's public access does not expose `kyc/`.*
- **Pilot cancel (before the trip starts):** the rider is not cancelled. The ride goes back to searching (that pilot excluded), with a fresh 2-minute search, no rider fee and no pilot penalty (counted only). After the trip starts, only support can cancel.
- **Parcels:** the rider chooses **Pay at pickup** (sender pays; the pilot confirms cash before starting) or **Pay at drop** (receiver pays). If the receiver refuses, the pilot taps "Receiver didn't pay": the ride completes, the pilot owes no commission on it, and ops follow up from Rides → Payment not collected. A pilot can call the sender during an active parcel. If the sender refuses at pickup, the request ends.
- **Call sender uses the real number** (owner request), limited to the assigned pilot of an active parcel and counted. Number masking needs a paid calling provider (later).
- **Security fixes found while testing:** a pilot can accept only a ride offered to them (and not one they skipped or cancelled); going online requires approved KYC.

**Consequences:** Money for "receiver didn't pay" rides is settled manually by ops for now.

## 2026-11-16 — Time, demand and traffic in the fare

**Status:** Accepted (owner)

**Decision:**

- **Rush hour:** fixed time bands per city with their own multiplier (admin → Cities → Pricing times). No Google cost.
- **Live traffic:** available (`maps.routeTrafficAware`) but **off by default**. When on, the extra jam minutes are charged at the per-minute rate; Google's no-traffic time is the "normal" trip.
- **Night:** night hours per city (admin), multiplier per service on the fare rule (admin).
- **Live surge ("high demand"): on by default** with the table <1.5 → 1×, 1.5 → 1.2×, 2.5 → 1.4×, 4 → 1.5× (riders asking ÷ free pilots near the pickup, last 10 min). Demand counts **different riders**, so refreshing never raises your own price.
- **Overall cap:** night × rush × demand × traffic never exceed **1.5× the normal fare** (per city; admin may lower, not raise).
- **Coupon after surge** (bug fix): surge used to be applied after the coupon and partly cancelled the discount.
- **Rider sees why:** "Night fare", "Rush hour", "High demand", "Heavy traffic" and "1.2× the normal fare" on the fare screen. The price stays locked at the quote.

**Consequences:** Existing databases keep their stored `surge.enabled` value; turn surge on in admin → Surge after deploying.

## 2026-11-29 — Profile setup, 17+ gate, student eligibility, strict Shakti stays strict

- **Post-OTP profile:** new riders set name, gender and date of birth on one screen. The server computes age from DOB in IST, rejects under `minSignupAge` (17), and locks DOB after the first valid save. Only Admin (Customers page) can correct it, with an audit entry.
- **Student eligibility:** `isStudentEligible` = age within `studentMinAge`..`studentMaxAge`, computed on the server (`isRiderEligibleForStudentCoupon`). Student coupons check it on every use, so they expire when the rider ages out. The old `studentVerified` flag no longer grants them.
- **Notifications:** no age-based rule. All accounts at or above the minimum age follow the normal opt-in, quiet-hours and daily-cap rules.
- **Shakti stays a hard filter** (`prila_shakti_strict`, `findCandidates`, lock path unchanged). No 15-second soft fallback. Booking shows the toggle only to female riders, OFF by default per ride. When a Shakti ride ends with no Captain the app offers "Try Shakti Again" or "Book any verified Captain"; it never switches on its own.
- **Pilot gender is admin-only** (KYC approve or the Pilots page). Verifying a pilot as female also opts them into Shakti; any other value opts them out.


## 2026-12-05 — Prila Shakthi: per-city switch, mutual safety cancels

- **Per-city, not global.** `City.shakthiEnabled` (default off; Admin → Service areas → City & Pricing) replaces the `prila_shakti` / `prila_shakti_strict` flags as the gate. The flags remain in config but no longer affect booking or matching.
- **Booking.** `shakthiRequested` on estimate (`shakti` accepted as the old alias), bike and auto only. Server requires city on + rider `gender=female` + not `shakthiBlocked`, else 403, and re-checks at Book. Same fare as the regular ride. Estimate returns `shakthiAvailability {bike, auto}` to eligible riders.
- **Dispatch (`dispatch/shakthi.ts`, shared by H3 and legacy paths).** Safety-paused pilots never match. Shakthi ride: female pilots only. Regular ride: female pilots with `shakthiOnlyMode` are skipped unless the rider is a woman, or it is a parcel between 06:00 and 19:00 IST and the pilot enabled `shakthiAllowDaytimeParcels`. Ride stores `riderGender` so dispatch does no rider lookup.
- **Gender lock.** Pilot-side gender edits after KYC `pending`/`approved` return 403 `GENDER_LOCKED`. Approval stores the declared gender if ops did not set one, and turns Shakthi-Only Mode on for women (first verification only).
- **Rider cancel `PILOT_IDENTITY_MISMATCH`** (Shakthi rides, after assignment): fee 0, ride ends, pilot `safetyPaused` (offline, cannot go online: `SAFETY_PAUSED`), high-priority `SHAKTHI_PILOT_MISMATCH` alert.
- **Pilot cancel `MALE_PASSENGER_ON_SHAKTHI`** (women pilots, Shakthi rides): ride re-searches, no `cancelCount`, rider `shakthiMismatchStrikes` +1; at 2 the rider is `shakthiFlagged` with a review alert. Ops clear the flag or set `shakthiBlocked`.
- **Ops actions** are audit-logged (`shakthi.*`). Alerts live in `SafetyAlert` and show on Admin → SOS & safety alerts.

## Coupons (admin-managed)

- Master switch `couponsEnabled` lives in `app_config_customer` (default `false`, returned in bootstrap as `couponsEnabled` and `customerOffers.couponsEnabled`). OFF: `GET /coupons/available`, `POST /coupons/validate` and `couponCode` on `POST /rides` fail with `COUPONS_DISABLED` (403).
- Prila absorbs the discount. The ride stores `originalFarePaise`, `discountPaise`, `finalFarePaise`; `fareTotalPaise` is what the rider pays. Pilot net and commission are computed on the PRE-discount fare. Cash dues = `commission + platformFee - discount`; if that is negative Prila credits the difference to the pilot's wallet balance. Ledger gets a `coupon_subsidy` row; `platformRevenuePaise` is reduced by the discount.
- `usedCount` = reserved + redeemed. Reserved atomically at booking (`usedCount < maxTotalUses`), redeemed on completion, released on `no_pilot_found` / any cancellation (also the sweeper). A boost that re-opens a `no_pilot_found` ride re-reserves; if that fails the discount is removed from the ride.
- No stacking: `couponCode` at booking is rejected (`COUPON_STACKING_NOT_ALLOWED`) when the quote already carries a student / legacy `CouponRule` discount.
- Admin never edits `couponsEnabled` through App config by accident: the App config page carries the value through unchanged.
- **Recurring defaults** `SHAKTHI50` (Wednesday IST, Shakthi rides) and `STUDENT10` (verified students): seeded insert-only, OFF by default, never deletable (there is no delete route at all). Their discount rule is locked; admins only tune limits.
- **Day rules use the IST calendar** (`istWeekday`, `istDayStart`), never the server timezone. Per-day caps count reserved + redeemed uses since 00:00 IST.
- **Expiry is computed, not stored**: a coupon past `expiresAt` is `expired` and rejected even when `isActive` is still true; rows are never auto-deleted or auto-switched.
- **Switching a coupon ON always goes through `POST /reactivate` with the typed word CONFIRM** (the toggle endpoint only pauses). Expired custom coupons need a new future end date; exhausted ones a higher limit or unlimited. Defaults are evergreen, so reactivating an expired default clears its end date.
- **Bug fixed on the way:** `PATCH /admin/coupons/:id` used zod `.partial()`, which keeps `.default()`s, so editing one field silently reset audience, visibility, per-rider limit, etc. Patch and create now use separate schemas.
- **Customer app moved to the Coupons API:** `couponsEnabled` replaces `flags['coupons']`; `/rides/estimate` no longer takes a coupon; the code goes on `POST /rides` after `POST /coupons/validate`. Wallet legacy promos (`/rider/wallet`) are no longer shown in the Promotions sheet. The Account tab's "active promos" card still reads those legacy promos (left unchanged). `GET /coupons/available` ignores `shakthiRequested` (it filters Shakthi-only offers by the rider, not the trip), so a Shakthi-only offer can be listed while the rider has not picked Shakthi; validating it then says to choose Prila Shakthi.

## Customer app: "Promotions" → "Coupons", full-screen Coupons page, auto-apply best (2026-12-13)
- Rider-facing copy says **Coupons** everywhere (Wallet, Account card, Home cards); gated on `couponsEnabled`. Wallet/Account/Home entries open `/coupons` (`CouponsPage`): `Add coupon code` bar + per-offer `Book now` / `Details`. `Book now` queues that code in `pendingCouponProvider` and opens destination search.
- Confirm Ride priority: queued/typed code is validated first (server `POST /coupons/validate`); if it does not qualify, a short reason shows and the best eligible offer takes over. With no pick, the offer with the highest server `discountPaise` (> 0) is validated and shown as `CODE · Auto-applied (-₹X)` with `Change` / `×`. `×` keeps auto-apply off until the route changes or the rider picks a coupon. The app never computes a discount.
- `/coupons/available` now also returns `citySlugs`, `remainingUserUses`, `remainingTodayUses`.


### Customer app: Home coupon ticket + auto-apply re-evaluation (2026-12-13)
- Home no longer shows the big coupon cards. One slim notched ticket floats above the bottom nav (`PromoTicketBar`, `HomeCouponTicket`): shown only when `couponsEnabled`, `/coupons/available` returns an offer, and at least one offer is unseen. Seen = opened on the Coupons page (any entry point) or dismissed with ✕; saved on the phone (`SeenCouponsStore`, key `CODE:<expiresAt|evergreen>`, pruned against the latest list, cleared on logout), so it stays hidden across restarts until a new or re-dated coupon appears. Seen offers still show in Wallet, the Account card and Confirm Ride auto-apply. Body tap opens the Coupons page; it never saves a code silently.
- Confirm Ride: an ✕ on the auto-applied coupon keeps auto-apply off for that quote only. A new quote (route, service, Shakthi choice or fare changed) evaluates auto-apply again.

## Referral programme (pilot + customer)

- **Collection.** Mongo, so no SQL migration: `ReferralRecord` is a new collection (unique `referredUserId`, so a person is referred once). `referralCode` on `Pilot` / `Rider` has a partial unique index (null allowed). `Pilot.referredByCode` (already existed) is now upper-cased and validated; `Rider.referredByCode` added. Rewards are integer paise (`rewardPaise`); env values are whole rupees.
- **Customer reward = private per-rider flat coupon.** Riders have no wallet, so on qualification each of referrer and friend gets a one-use `Coupon` with `isPublic: false` and the new `ownerRiderId`. Coupon evaluation rejects any other rider as `COUPON_INVALID`; owned coupons are left out of `/coupons/available` and the admin list. Creation is idempotent per (record, party) through the unique `issueKey`. Needs `couponsEnabled` on to be redeemed.
- **Pilot reward** goes to the referrer's wallet via one atomic update guarded by a `referral:<recordId>` marker plus a unique ledger key (type `incentive`), so a retry cannot pay twice. A pilot qualifies only with approved KYC AND the trip count; approval re-checks the record.
- **Hook.** Progress is counted at the end of `finishCompletion` (after `settleRideCompletion`), idempotent per ride (`countedRideIds`), and never fails ride completion (errors are logged without PII).
- **First-time definition.** Pilot: KYC documents submitted. Customer: first ride requested. Both have an `onboardingCompleted` flag, plus a lazy check instead of a data migration: a pilot with `kycStatus != not_started` or a rider with any ride is treated as onboarded.
- **Strict validation.** A bad code on the profile endpoints rejects the whole save (`INVALID_REFERRAL_CODE`, `SELF_REFERRAL`, `ALREADY_ONBOARDED`, all 400). Re-sending the saved code is a no-op so apps can re-save the profile.

### Referral rules moved from env to admin-editable `ReferralSettings` (2026-12-16)
- Trips, rewards, coupon amount and validity, and an on/off switch now live in one singleton Mongo document (`ReferralSettings`, `_id: "default"`, seeded at start, created lazily), edited at `/admin/settings/referrals` and read publicly at `/public/referral-config`. The five env keys (`*_REFERRAL_REQUIRED_TRIPS`, `*_REFERRAL_REWARD`, `REFERRAL_COUPON_EXPIRY_DAYS`) were removed so there is a single source of truth. Defaults: customer 1 trip, flat Rs 30 off, 30 days; pilot 10 trips, Rs 100.
- Customer reward coupons are a private single-use FLAT coupon (`discountType: flat`, `discountValue` = `riderRewardAmount` paise, `ownerRiderId`; no coupon-model change; no percentage, no cap). A short-lived percentage variant (`riderDiscountPercentage`) was dropped the same day; percentage coupons already issued stay valid, and the stale settings field is `$unset` at startup.
- `enabled = false`: applying or saving a code returns 400 `REFERRALS_DISABLED` (re-sending an already-saved code stays a no-op); trips still count but rewards are held until it is re-enabled. Existing referral records keep their trip/reward snapshot; coupon terms come from the settings at qualification time.
