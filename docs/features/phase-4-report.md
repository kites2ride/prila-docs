# Phase 4 report — Ride flow (E2E foundations)

**Status:** complete — awaiting approval to proceed to Phase 5  
**Date:** 2026-11-11

## Delivered

### Backend
- Signed `quoteId` estimate → book → matching → accept (atomic) → arrive → start OTP → complete → rate/cancel
- Fare engine in **paise**; Flutter never calculates
- Coupons: `FIRST100`, `RIDE5`, `STUDENT1` seeded **disabled**; flags `coupons`, `student_coupon`
- Prila Shakti: flags `prila_shakti` + `prila_shakti_strict`; explicit gender only (no name heuristics)
- Pilot offer poll: `GET /pilot/rides/offers` (REST source of truth; socket emits still present)
- Admin: `GET/POST /admin/rides…`

### Customer app
- Book (estimate → find) → track (poll) → cancel / rate → history
- Flag-aware coupon field + Shakti toggle

### Pilot app
- Online toggle + location → poll offers → accept/skip → arrive → OTP start → complete (cash)

### Admin
- Rides list (status filter) + detail drawer with timeline + confirm cancel

### Docs
- `docs/features/ride-industry-research.md` — Uber / Rapido / Ola + Flutter patterns
- Config flags documented in `CONFIG_KEYS.md`

## Strange research findings (actioned)

1. Uber Women Preferences is **soft** — Prila Shakti is **strict** by default when enabled (`prila_shakti_strict`).
2. Avoid name→gender heuristics — explicit profile/KYC gender only.
3. Ola cancel dues / hotspots — hooks/flags only; v1 off.
4. H3/Redis geo — deferred; Mongo `$geoNear` for v1.
5. Student coupons need verification — `studentVerified` + flag until provider exists.

## Verification

| Check | Result |
|-------|--------|
| Backend `tsc` | pass |
| Backend vitest | 11 passed |
| Admin `tsc` | pass |
| Customer `flutter analyze` | infos only |
| Pilot `flutter analyze` | infos + fixed dead_code |

## Defaults (ops can flip in admin App config)

| Flag | Default |
|------|---------|
| `coupons` | off |
| `student_coupon` | off |
| `prila_shakti` | off |
| `prila_shakti_strict` | on (when Shakti later enabled) |

## Out of Phase 4 (later)

- Live Google Maps / Places proxy (stub suggest exists)
- Socket.io wired in Flutter (REST poll works now)
- Auto-apply coupons / wallet / UPI
- Soft Shakti scoring mode
- Student verifier integration
