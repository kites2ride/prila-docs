# Prila Architecture

**Product:** Prila — "The People's Ride"  
**Launch target:** ~1,000 users, one city first, delivery February 2027  
**Principle:** ~80% of app behaviour is server/admin-driven. Flutter apps are thin clients.

## System overview

```mermaid
flowchart TB
  subgraph clients [Clients]
    CA[prila-customer-app<br/>Flutter]
    PA[prila-pilot-app<br/>Flutter]
    AD[prila-admin<br/>Vite React TS]
  end

  subgraph backend [prila-backend]
    API[Fastify REST /api/v1]
    SIO[Socket.io /rider /pilot]
    CFG[Config singletons + 60s cache]
    RSM[Ride state machine]
    MATCH[Dispatch H3 + LocationStore]
    LEDGER[Ledger / money paise]
  end

  subgraph data [Data and infra]
    MONGO[(MongoDB same server)]
    R2[Cloudflare R2]
    FCM[Firebase FCM]
    SMS[DLT SMS OTP]
  end

  CA -->|HTTPS JWT typ=access| API
  PA -->|HTTPS JWT typ=pilot| API
  AD -->|HTTPS JWT typ=admin| API
  CA <-->|socket| SIO
  PA <-->|socket| SIO
  API --> CFG
  API --> RSM
  API --> MATCH
  API --> LEDGER
  API --> MONGO
  SIO --> MONGO
  API --> R2
  API --> FCM
  API --> SMS
  CFG --> MONGO
```

## Bootstrap (server-driven)

On launch and resume, each app calls:

`GET /api/v1/app/bootstrap?app=customer|pilot&platform&build`

Returns: config, feature flags, update policy, enabled services for resolved city, maintenance status, segment topics.

Apps store last-good copy in secure storage and **fail open** (cached → built-in safe defaults), except required update and maintenance mode.

## Data flow — book a ride

```mermaid
sequenceDiagram
  participant R as Rider app
  participant B as Backend
  participant M as Mongo
  participant P as Pilot apps
  participant S as Socket.io

  R->>B: POST /rides/estimate
  B->>M: fare rules + quote TTL
  B-->>R: signed quoteId + breakdown
  R->>B: POST /rides (quoteId)
  B->>M: ride requested→searching + timeline
  Note over B: LocationStore (memory) + H3 rings — no Mongo geo query
  B->>S: batch ride:offer to nearby idle pilots (15s)
  S-->>P: offer card + expiresAt countdown
  P->>B: POST accept (first wins atomic)
  B->>M: pilot_assigned + OTP hash
  B->>S: ride:assigned + ride:offer_taken to others
  loop while online / in trip
    P->>S: pilot:location (throttled)
    B-->>B: update LocationStore cell index
    S-->>R: relay in ride:id room
    B->>M: persist location in batches (not hot path)
  end
  P->>B: arrived → start(OTP) → complete
  B->>M: ledger + fare snapshot
```

### Dispatch sequence (detail)

```mermaid
sequenceDiagram
  participant P as Pilot
  participant LS as LocationStore
  participant R as Rider
  participant D as Dispatch
  participant M as Mongo

  P->>LS: pilot:location → cell index
  R->>D: book → searching
  D->>LS: findCandidates (H3 rings)
  D->>P: ride:offer (batch)
  P->>D: accept
  D->>M: CAS searching→pilot_assigned
  D->>P: offer_taken (losers)
  D->>R: ride:assigned
```


## Ride state machine (server-authoritative)

All transitions validated in **one** ride state machine service. Atomic `findOneAndUpdate` on expected status. Every transition appends to `ride.timeline[]` (`at`, `actor`, `from`, `to`, `location?`).

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> searching
  searching --> pilot_assigned: first accept
  searching --> no_pilot_found: max search time
  pilot_assigned --> pilot_arriving
  pilot_arriving --> pilot_arrived
  pilot_arrived --> in_progress: OTP ok
  in_progress --> completed
  completed --> paid: optional

  requested --> cancelled_by_rider
  searching --> cancelled_by_rider
  searching --> cancelled_by_system
  pilot_assigned --> cancelled_by_rider
  pilot_assigned --> cancelled_by_pilot
  pilot_assigned --> cancelled_by_system
  pilot_arriving --> cancelled_by_rider
  pilot_arriving --> cancelled_by_pilot
  pilot_arriving --> cancelled_by_system
  pilot_arrived --> cancelled_by_rider
  pilot_arrived --> cancelled_by_pilot
  pilot_arrived --> cancelled_by_system
  in_progress --> cancelled_by_system
```

### Invariants

- One active ride per rider; one active ride per pilot.
- Booking requires valid, unexpired signed `quoteId`.
- Ride start requires 4-digit OTP (hash stored only).
- Socket is notification only; REST is source of truth after reconnect/resume.
- Money in paise; fare breakdown + config version snapshotted on the ride.

## Module layout (backend)

```
prila-backend/src/modules/<module>/{routes,schemas,service,model}.ts
```

Typical modules: `auth`, `app` (bootstrap/config), `admin`, `riders`, `pilots`, `rides`, `matching`, `cities`, `services`, `fares`, `ledger`, `push`, `promo`, `analytics`, `nudges`, `sos`, `uploads`.

## Flutter layout (both apps)

```
lib/core/{theme,network,router,storage,config,l10n,widgets,utils}
lib/features/<feature>/{data,domain,presentation}
```

Riverpod Notifiers = ViewModels. Repositories own Dio/socket. Design system via `ThemeExtension` + shared `core/widgets`.

## Ops layer (admin)

Static `ADMIN_LOGINS` map → JWT `typ: 'admin'` (8h). Overview KPIs (IST day bounds), config editors with audit log, cities/zones, fares, matching, live map, push, promo, reports, analytics, nudges, SOS, ledger/payouts.

## Storage and messaging

| Concern | Choice (v1) |
|---------|-------------|
| Database | MongoDB on same server as backend |
| Files | Cloudflare R2 (presigned uploads) |
| Push | FCM free plan (topics + tokens) |
| OTP SMS | Indian DLT-registered provider (TBD) |

## Related docs

- [CONFIG_KEYS.md](./CONFIG_KEYS.md)
- [API_CONTRACT.md](./API_CONTRACT.md)
- [UI_REFERENCE.md](./UI_REFERENCE.md)
- [DECISIONS.md](./DECISIONS.md)
