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
| Font | Poppins (bundled) |
| Visual direction | Reference screens are **inspiration**, not pixel-perfect. Minimal, modern, professional; brand gradient on CTAs / logo / key accents only — not colourful on every screen |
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
