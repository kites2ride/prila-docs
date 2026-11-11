# Prila Dispatch (Uber H3 matching) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Status:** Approved with amendment — **batch first-accept** (not sequential). Implementation in progress / landed core.

**Goal:** Replace Mongo `$geoNear` hot path with Uber-style in-memory H3 cell search + **batch offer** (first accept wins; others `offer_taken`), ~15s countdown, few-second location pings.

**Architecture:** New `src/modules/dispatch/` behind `LocationStore` / `DispatchQueue` / `EtaProvider` interfaces. v1 = in-process Maps + timers (no Redis). Mongo only for persistence, ride state, admin map, restart fallback.

**Tech note:** Video transcript + frames confirm four ideas only — (1) latest location in fast memory, (2) cell + neighbours, (3) one offer at a time ~15s, (4) hexagons (H3) also used for surge. Your pasted prompt is the engineering expansion of that same design.

---

## Gap vs current Prila (inspected)

| Area | Today (Phase 4) | Target |
|------|-----------------|--------|
| Candidate search | `Pilot.aggregate($geoNear)` in `rides/matching.ts` | In-memory `cellIndex` + H3 `gridDisk` rings |
| Offer style | `offerBatch` → emit to **batch** of pilots | **One** pilot locked → wait accept/skip/timeout 15s → next |
| Location hot path | REST `/pilot/location` + loose socket `location` → Mongo | Socket `pilot:location` → `LocationStore` only; Mongo batched |
| Busy locking | Mongo `idle` / active ride query | In-memory `idle\|offered\|on_ride` + Mongo CAS on accept |
| Cells | None | `h3-js` res 8 (match) / res 7 (surge) |
| Surge | Fare `surgeMultiplier` on FareRule | Rolling demand/supply per H3 cell, snapshotted into quote |
| Apps | REST poll offers; no continuous location strategy | Pilot location strategy + full-screen offer countdown from `expiresAt`; customer dispatch status events |
| Config | `matching.*` (radius, batchSize, …) | New `dispatch.*` + `surge.*` (+ keep quote TTL) |

**Must preserve:** ride state machine, signed quoteId, OTP start, Shakti filters, idempotent accept/skip/cancel, REST as source of truth.

**Decision reversal:** Phase 4 research deferred H3 as “overkill”; this work **explicitly adopts H3 now** (still no Redis in v1).

---

## Dependency approval required

| Package | Where | Version | Why |
|---------|-------|---------|-----|
| **`h3-js`** | `prila-backend` (+ `prila-admin` for heatmap polygons) | **`^4.5.0`** (npm latest 2026-11-11) | `latLngToCell`, `gridDisk`, `cellToBoundary` |

No other new deps unless load-test tooling is approved later.

---

## Files to create / change (proposed)

### New — `prila-backend/src/modules/dispatch/`
- `types.ts` — `PilotLiveState`, offer payload, dispatch log entry
- `locationStore.ts` — interface + `InMemoryLocationStore`
- `dispatchQueue.ts` — interface + in-process timers / cancel tokens
- `eta.ts` — `EtaProvider` (haversine; optional road refine stub when `etaRefineTopN>0`)
- `h3.ts` — thin wrapper around `h3-js`
- `intake.ts` — Zod validate + reject stale/accuracy/spoof/speed-jump
- `candidates.ts` — ring expansion `findCandidates`
- `offerLoop.ts` — per-ride `DispatchJob`
- `surge.ts` — counters + multiplier table (flagged off)
- `persistence.ts` — batched Mongo location flush + sweeper
- `recovery.ts` — restart searching rides
- `routes.ts` — admin live / heatmap / dispatch-log / metrics
- `schemas.ts` — Zod for ping + config

### Change — backend
- `rides/service.ts` — remove `offerBatch`; start `DispatchJob` on `searching`; accept/skip/cancel go through dispatch
- `rides/matching.ts` — deprecate `$geoNear` path (keep thin re-export of flags/quote TTL or delete)
- `socket/index.ts` — `pilot:location` contract; disconnect → release offer
- `app/schemas.ts` + seeds + `CONFIG_KEYS.md` — `dispatch` + `surge` singletons
- `rides/model.ts` — `dispatchLog[]` (or side collection)
- Tests under `tests/dispatch/*.test.ts`

### Change — pilot app
- `features/location/location_update_strategy.dart`
- Offer full-screen UI + countdown from server `expiresAt`
- Wire socket `/pilot` (already have `socket_io_client`)

### Change — customer app
- Finding-pilot screen mapped to `dispatch:searching` / `dispatch:matching` / `ride:assigned`
- Cancel + retry on `no_pilot_found`; REST re-sync on resume

### Change — admin
- Dispatch settings editor
- Live map + H3 overlay (`cellToBoundary`)
- Ride dispatch log + overview metrics

### Docs / rules (after approval)
- New `.cursor/rules/45-dispatch.mdc` (alwaysApply)
- Update `40-ride-domain.mdc`, `ARCHITECTURE.md` (Mermaid sequence), `API_CONTRACT.md`, `DECISIONS.md`
- `docs/features/dispatch.md`
- Import rule in root `CLAUDE.md`

---

## Exact timing (video ↔ config)

| Video wording | Config key | Default |
|---------------|------------|---------|
| “location every few seconds” | `pilot.locationIntervalSec` / `locationDistanceM` | **4s / 20m** |
| “don’t answer in about **15 seconds**” | `dispatch.offerTimeoutSec` | **15** |
| “find … in **10 seconds**” (UX) | first offer target + search budget | candidate search **&lt;10ms**; first offer **&lt;1s**; total search **`maxSearchSec=120`** |
| Stale / not matchable | `dispatch.locationTtlSec` | **30** |
| Re-search after pool exhausted | `dispatch.researchDelaySec` | **5** |
| H3 match cell | `dispatch.h3Resolution` | **8** (~460m edge) |
| Neighbour rings | `dispatch.maxRingK` | **3** |
| Stop when enough | `dispatch.minCandidates` | **5** |
| Hard distance cap | `dispatch.maxPickupDistanceM` | **3000** |
| GPS accuracy gate | `dispatch.maxAccuracyM` | **50** |
| Surge | `surge.enabled` | **false** until tuned |

All marked “to be tuned with real data” in docs.

---

## Socket / REST contract additions (for `API_CONTRACT.md`)

**Pilot → server:** `pilot:location` `{ lat, lng, accuracyM, headingDeg, speedMps, recordedAt, isMocked }`  
**Server → pilot:** `ride:offer` (with `expiresAt`), `ride:offer_cancelled`, `OFFER_EXPIRED` / `OFFER_NO_LONGER_VALID` on accept reply  
**Server → rider:** `dispatch:searching`, `dispatch:matching`, `ride:assigned`, `ride:no_pilot_found`  
**Admin:** `GET /admin/dispatch/live`, `/heatmap`, `/admin/rides/:id/dispatch-log`, overview metrics  
Keep REST accept/skip/cancel + active ride as source of truth.

---

## Build order (stop for approval after each step)

- [ ] **Step 0** — this plan (wait)
- [ ] **Step 1** — LocationStore + intake + sweeper + batched persist + tests
- [ ] **Step 2** — Candidate search + tests
- [ ] **Step 3** — Offer loop + atomic assign + cancel + restart + race tests
- [ ] **Step 4** — Pilot location + offer UI; customer finding screen
- [ ] **Step 5** — Admin dispatch settings, live H3 map, dispatch log, metrics
- [ ] **Step 6** — Surge (off by default)
- [ ] **Step 7** — Load test 1k pilots / burst requests; report p50/p95, memory, event-loop lag

---

## Risks

1. **Single Node process** — in-memory store lost on crash until pings rebuild (~4s); searching jobs restarted from Mongo.
2. **Batch → sequential offers** — changes pilot UX and may lengthen time-to-match under low acceptance; configs tunable.
3. **`$geoNear` removal** — must not leave dual paths; feature-flag `dispatch.enabled` optional for rollback during Step 3.
4. **Shakti** — filter in `findCandidates` / lock path, not only Mongo query.
5. **Mock GPS** — flag for admin; never use in matching.
6. **h3-js in admin** — needed for polygon overlay; bundle size small.

---

## Approval checklist (owner)

Reply with approval (or edits) for:

1. Proceed with this design and Step 1 after approve  
2. Add dependency **`h3-js@^4.5.0`** to backend (+ admin for map)  
3. Replace `matching.batchSize` batch-offer with sequential `dispatch.offerTimeoutSec=15`  
4. New config keys `dispatch.*` / `surge.*` (defaults above)  
5. Optional rollback flag `dispatch.enabled` (default on after cutover) — recommend **yes**
