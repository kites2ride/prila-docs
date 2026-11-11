# Phase 1 — Backend Foundation Implementation Plan

> **For agentic workers:** Use executing-plans or implement task-by-task. Steps use checkbox syntax.

**Goal:** Runnable Fastify + Mongo + Zod + Socket.io backend with auth, config/bootstrap, audit, R2/FCM stubs, seed, and tests — no ride matching yet.

**Tech lock:** Node 22, Fastify 5, Mongoose 9, Zod 4, `@fastify/jwt`, Vitest 5, TypeScript 5.9 ESM.

## File map

```
prila-backend/
  package.json, tsconfig.json, .env.example, vitest.config.ts
  src/
    index.ts
    app.ts
    config/env.ts
    lib/{db,envelope,errors,logger,cache}.ts
    plugins/{auth,sensible}.ts
    modules/
      health/{routes}.ts
      auth/{routes,schemas,service,model}.ts
      app/{routes,schemas,service,model}.ts          # config + bootstrap + update-policy
      admin/{routes,schemas,service}.ts              # login + audit helper
      uploads/{routes,schemas,service}.ts            # R2 presign
      push/{service}.ts                              # FCM wrapper (no-op if unset)
      socket/{index,auth}.ts
    seeds/seed.ts
  tests/{auth,config}.test.ts
```

## Tasks

### Task 1: Scaffold + env + app shell
- [x] package.json scripts: `dev`, `build`, `start`, `typecheck`, `test`, `seed`
- [x] Zod `env` at boot; fail fast if required secrets missing (SMS optional)
- [x] Fastify with helmet, cors, rate-limit, pino redaction, envelope, global error handler
- [x] `GET /api/v1/health`
- [x] Mongo connect on boot

### Task 2: Auth
- [x] Rider + Pilot OTP request/verify (SMS stub when provider unset; `ALLOW_OTP_DEBUG`)
- [x] Refresh tokens; JWT `typ`: `access` | `pilot` | `admin`
- [x] Admin login from `ADMIN_LOGINS` map; 8h TTL; rate-limited
- [x] preHandlers: `authenticateRider`, `authenticatePilot`, `authenticateAdmin`
- [x] Tests: OTP verify, admin login, wrong typ forbidden

### Task 3: Config singletons + bootstrap + audit
- [x] Models for config docs + AdminAuditLog
- [x] GET bootstrap, GET update-policy (60s cache)
- [x] Admin PATCH config with Zod + version bump + audit
- [x] Tests: bootstrap shape, audit on patch

### Task 4: R2 + FCM + Socket.io
- [x] R2 presign service (503 if env empty)
- [x] FCM service (no-op if credentials missing)
- [x] Socket.io on Fastify; JWT handshake; namespaces `/rider` `/pilot`

### Task 5: Seed + verify
- [x] Seed one city, services (bike, auto, parcel, logistics), fare rules, default configs
- [x] `npm run typecheck` + `npm test` pass
- [x] Phase 1 report; stop for approval
