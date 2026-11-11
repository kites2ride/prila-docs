# Ride industry research (Uber / Rapido / Ola) — Phase 4

## Patterns we adopt (industry standard)

| Pattern | Who | Prila |
|---------|-----|-------|
| Upfront quote locked by `fare_id` / `quoteId` | Ola, Uber | Signed `quoteId` + TTL; book without quote rejected |
| Server-authoritative trip state machine | All | Single transition service + timeline |
| First accept wins (atomic CAS / lock) | Uber, Rapido | `findOneAndUpdate` on expected status |
| Geo nearby → score → offer batch with timeout | Uber/Rapido | Mongo `$geoNear` + matching config |
| Ride start OTP | Ola (and many India apps) | 4-digit OTP, hash only stored |
| Socket for live updates; REST source of truth | All | Re-sync on reconnect |
| Money in smallest currency unit | All | Paise integers + fare snapshot |
| Coupons applied server-side at estimate/book | Ola auto-apply / codes | Coupon engine + flags |
| Women preference / women-only matching | Uber Women Preferences | **Prila Shakti** (flagged) |

## Flutter patterns (aligned with [2025 design patterns article](https://medium.com/@fahadbhatt/top-10-flutter-design-patterns-you-should-know-in-2025-0fed92b80a52))

We already use / continue: **Repository**, **MVVM (Riverpod Notifiers)**, **Factory** (tiles/fromJson), **Observer** (StreamProviders), **Builder** (fare/markers), **Singleton via providers**, **Adapter** (maps/payments), **Facade** (RideSession), **State** (ride status switch). We do **not** adopt BLoC in parallel — Riverpod is the chosen DI/state layer.

## Strange / caution items from research

1. **Uber Women Preferences is soft, not hard** — it increases chance of woman↔woman match but does **not** guarantee it; wait times can rise. Prila Shakti (your ask) is **stricter** (female rider ↔ female pilot only). We implement `prila_shakti` + `prila_shakti_strict` flags: strict = only female pilots offered; non-strict = preference scoring (later). Default **off**.
2. **Gender from first-name heuristics (Uber)** is fragile and exclusionary. Prila uses **explicit profile gender** (rider) and **KYC gender** (pilot). No name guessing.
3. **Ola previous cancellation dues** on next trip — we store `cancellationFeePaise` and can collect later; flag `collect_cancel_dues_on_next_ride` default off for v1 simplicity.
4. **Hotspot / forced pickup pins (Ola)** — not in Phase 4; city zones cover serviceability; hotspots can be a later config.
5. **H3 / Redis Geo at Uber scale** — overkill for ~1k users / one city. Mongo `2dsphere` + `$geoNear` is correct for v1; Redis/H3 is a Phase 8 scale-up option.
6. **Student coupons** usually need verification (Student Beans / .edu). We add `student` audience + `studentVerified` on rider; verification provider TBD — flag `student_coupon` default off until verifier exists.

## Growth hooks (built now, flag-gated)

- `FIRST_RIDE` — coupon/auto offer after signup, redeemable on first completed booking path
- `RIDE_MILESTONE` — e.g. after 5 completed rides
- `STUDENT_FIRST` — student-verified first booking
- `prila_shakti` — female-only matching when both sides eligible
