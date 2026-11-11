# Dispatch (how Prila finds a pilot)

**Dispatch** is the system that matches a rider’s pickup to nearby pilots in seconds — without checking every pilot in the city.

## Plain language

1. Pilots send GPS every few seconds. The server keeps **only the newest spot** in memory and puts each pilot in an **H3 hexagon cell**.
2. When you request a ride, we look in your cell and neighbouring rings until we have enough idle pilots (not on a ride, not already holding another offer).
3. We **offer the ride to a batch** of the closest ones (default 5) with a **15s** countdown. **Whoever accepts first** gets it; everyone else sees “taken” and the offer disappears.
4. The same hexagons can power a **surge heatmap** (more riders than pilots → higher price). Surge is **off by default** and only changes the signed quote at estimate time.

## Rollback

Set admin config `dispatch.enabled` to `false` to use the old Mongo `$geoNear` path.

## Tuning

All numbers (`h3Resolution`, `offerTimeoutSec`, rings, TTL, …) live under config keys `dispatch` and `surge` — start values only; tune with real Warangal data.
