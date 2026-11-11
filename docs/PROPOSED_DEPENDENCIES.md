# Proposed Dependencies

**Backend (Phase 1):** Accepted 2026-11-11 — see DECISIONS.md.  
**Admin (Phase 2):** Accepted 2026-11-11 — Vite 8 + React 19 + Tailwind 4.  
**Flutter (Phase 3):** Accepted — Riverpod 2.6, Dio, go_router, secure storage, maps, geolocator, permission_handler, Firebase packages (config files later), EN+TE l10n, prod-only via `--dart-define-from-file=env/prod.json`.

**Do not install until approved.** Versions sampled from this machine / npm registry on 2026-11-11.

Local toolchain observed:

| Tool | Version on this machine |
|------|-------------------------|
| Node.js | v22.21.1 (propose **Node 22 LTS**) |
| npm | 11.14.1 |
| Flutter | 3.47.4 (stable) |
| Dart | 3.13.3 |

---

## 1. prila-backend

**Runtime:** Node.js **22.x LTS**, TypeScript **ESM**, `"type": "module"`.

### dependencies

| Package | Proposed | Role |
|---------|----------|------|
| `fastify` | `^5.12.8` | HTTP server |
| `@fastify/helmet` | `^13.2.0` | Security headers |
| `@fastify/cors` | `^11.4.1` | CORS |
| `@fastify/rate-limit` | `^11.2.2` | Rate limiting |
| `@fastify/jwt` | `^10.2.7` | JWT (alt: `jose` alone) |
| `jose` | `^6.2.17` | JWT helpers if needed alongside/instead |
| `mongoose` | `^9.12.1` | Mongo ODM |
| `zod` | `^4.6.7` | Env + request validation |
| `socket.io` | `^4.8.4` | Realtime |
| `pino` | `^10.4.0` | Logging + redaction |
| `firebase-admin` | `^14.5.0` | FCM |
| `@aws-sdk/client-s3` | `^3.1166.0` | R2 (S3-compatible) |
| `@aws-sdk/s3-request-presigner` | `^3.1166.0` | Presigned uploads |
| `node-cron` | `^4.6.0` | Nudges / scheduled jobs |
| `dotenv` | `^18.0.10` | Local env load |

### devDependencies

| Package | Proposed | Role |
|---------|----------|------|
| `typescript` | `^5.9.x` or `^7.0.2` | Types *(registry latest 7.0.2 — prefer stable 5.x unless you want 7)* |
| `tsx` | `^4.23.15` | Dev runner |
| `vitest` | `^5.1.0` | Tests |
| `@types/node` | `^22` (align with Node 22) | Types |
| `pino-pretty` | latest | Dev log pretty |
| `mongodb-memory-server` | `^11.3.0` | Optional integration tests |

**Scripts (planned):** `dev`, `build`, `start`, `typecheck`, `lint`, `test`, `seed`

---

## 2. prila-admin

**Stack:** Vite + React + TypeScript + Tailwind.

| Package | Proposed | Role |
|---------|----------|------|
| `vite` | `^8.3.8` | Bundler |
| `react` | `^19.3.1` | UI |
| `react-dom` | `^19.3.1` | UI |
| `typescript` | `^5.9.x` | Types |
| `tailwindcss` | `^4.3.5` | Styles (@tailwindcss/vite plugin) |
| `@tailwindcss/vite` | matching Tailwind 4 | Vite plugin |
| `@types/react` / `@types/react-dom` | matching React 19 | Types |
| `@vitejs/plugin-react` | latest compatible | React plugin |

**Notes:**

- No React Router — simple path router + sidebar shell (as specified).
- Google Maps JS via restricted key in env only.
- No extra UI kit unless you approve later.

**Scripts (planned):** `dev`, `build`, `preview`, `typecheck`, `lint`

---

## 3. prila-customer-app & prila-pilot-app (same stack)

**SDK constraint:** Flutter **3.47.x** / Dart **^3.13.3** (match local stable).

### runtime (pubspec dependencies)

| Package | Proposed constraint | Role |
|---------|---------------------|------|
| `flutter_riverpod` | `^3.0.0` or latest 2.x/3.x compatible with 3.47 | State / DI |
| `riverpod_annotation` | matching riverpod_generator | Codegen annotations |
| `freezed_annotation` | `^3.0.0` / latest | Immutable models |
| `json_annotation` | `^4.9.0` | JSON |
| `dio` | `^5.8.0` / latest 5.x | HTTP |
| `go_router` | `^16.0.0` / latest | Routing + redirects |
| `flutter_secure_storage` | `^9.2.0` / latest | Tokens + promo/update state |
| `google_maps_flutter` | `^2.12.0` / latest | Map display |
| `geolocator` | `^14.0.0` / latest | Location |
| `permission_handler` | `^12.0.0` / latest | Permissions |
| `socket_io_client` | `^3.1.0` / latest | Realtime |
| `firebase_core` | latest compatible | Firebase |
| `firebase_messaging` | latest compatible | FCM |
| `flutter_local_notifications` | latest compatible | Local notifications |
| `package_info_plus` | latest | Build / version |
| `in_app_update` | latest | Android update (customer+pilot) |
| `url_launcher` | latest | Store / support / maps intent |
| `cached_network_image` | latest | Images |
| `intl` | SDK-aligned | l10n |
| `flutter_localizations` | SDK | l10n |

Pilot-only additions (same approval batch):

| Package | Role |
|---------|------|
| `flutter_background_service` or Android foreground-service plugin (TBD at Phase 3) | Online location |
| iOS background location modes (Info.plist) | Store-justified |

### dev_dependencies

| Package | Role |
|---------|------|
| `build_runner` | Codegen |
| `riverpod_generator` | Providers |
| `freezed` | Models |
| `json_serializable` | fromJson |
| `flutter_lints` / `very_good_analysis` | Lint *(prefer `flutter_lints` unless you want stricter)* |
| `mocktail` | Unit tests |

**Flavors:** `dev` / `staging` / `prod` via `--dart-define-from-file` + separate applicationIds.

---

## 4. Explicitly out of Phase 0 install

- No `npm install` / `flutter pub get` until you approve this list (and any pin adjustments).
- No app source scaffolds in the hyphenated repos yet (Phase 1–3).
- Razorpay, Ola Maps adapters deferred to Phase 7.

---

## Approval checklist

Please reply with:

1. Approve as proposed / approve with edits (list pins).  
2. Backend: prefer `@fastify/jwt`, `jose`, or both?  
3. Vitest major: **4.x** or **5.x**?  
4. Tailwind **4** OK for admin (vs 3)?  
5. Riverpod **3** vs stay on **2.x** for Flutter?
