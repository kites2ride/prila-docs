# Prila security checklist (customer app + backend)

Findings from a code review on 2026-11-21. **Static review only** — no penetration test, no dependency audit run, no production config seen. Tick items off as you verify them. Severity: **H**igh / **M**edium / **L**ow.

## A. Fixed in the customer app (verify in your next build)

| # | Issue | Fix |
|---|-------|-----|
| A1 | App auto-filled any `debugCode` the server returned, in release too. If `ALLOW_OTP_DEBUG` is ever on in prod, anyone gets in without the SMS | `kDebugMode` gate in `auth_repository.dart` + `otp_page.dart` |
| A2 | A failed token refresh (timeout, offline, 5xx) wiped the session = random logouts. Also the refresh call had no timeout | Session cleared only on 400/401/403 from refresh; 20 s timeouts (`api_client.dart`) |
| A3 | `env/` was listed under Flutter `assets:` → the env JSON (URLs, and anything you ever put there) was shipped inside the APK/IPA | Removed from `pubspec.yaml` (values are compiled in by `--dart-define-from-file`) |
| A4 | Release build could silently fall back to `http://10.0.2.2` | `AppEnv.assertSecureForRelease()` throws at start-up if an endpoint isn't `https://` |
| A5 | Android backup could copy app data off the device | `android:allowBackup="false"` |
| A6 | Server-driven Account menu = new untrusted input (links, text, icons) | Strict allowlist parser: https-only URLs, allowlisted routes, `#RRGGBB`, plain text, size limits; bad payload can't break bootstrap (unit-tested) |

## B. Backend — fix before launch (highest value first)

| # | Sev | Finding | What to do |
|---|-----|---------|-----------|
| B1 | **H** | **OTP can be brute-forced.** Code is 4 digits (`randomInt(1000, 9999)`); each `/auth/otp/request` deletes the old challenge and resets `attempts` to 0, so an attacker requests a fresh code and gets 5 new guesses, repeatedly | Per-**phone** limits (e.g. ≤5 requests/hour, ≤10 verify failures/hour → lock 1 h) kept in Redis/DB, not per IP. Use 6 digits. Don't reset attempts on re-request within the TTL (reuse the live challenge). Compare with `timingSafeEqual`. Make the attempts increment atomic (`findOneAndUpdate $inc`) — today two parallel requests can both read `attempts=4` |
| B2 | **H** | **`trustProxy: true`** (`app.ts:54`) trusts any `X-Forwarded-For`. If the API is reachable directly (or through the tunnel), a client can send a fake header and every IP-based rate limit — including OTP and admin login — is bypassed | Trust only your real proxy: `trustProxy: ['<proxy cidr>']` or the hop count; behind Cloudflare use `CF-Connecting-IP` and block direct origin access |
| B3 | **H** | `ALLOW_OTP_DEBUG` returns the OTP in the HTTP response | Boot-time guard: if `NODE_ENV=production` and the flag is on → refuse to start. Never set it on any internet-reachable server (including the tunnel you're using now) |
| B4 | **M** | **SMS pumping / cost abuse**: `/auth/otp/request` sends an SMS for any number, 10/min/IP (see B2) | Per-phone + per-device caps, daily SMS budget alarm, block premium/foreign prefixes you don't serve, optional CAPTCHA / app attestation (Play Integrity / App Attest) |
| B5 | **M** | **No logout / revoke**: the app only deletes tokens locally; the refresh token stays valid until expiry | Add `POST /auth/logout` (revoke the `jti`), call it from `AuthRepository.logout()`, also remove the push token for that device. Add "log out everywhere" and revoke all on account delete/suspend |
| B6 | **M** | OTP hash is plain `sha256(code)` — with a 4-digit space it's reversible in microseconds if the DB leaks | HMAC with a server secret (pepper), plus B1 |
| B7 | **M** | Refresh rotation: confirm **reuse detection** (a revoked `jti` presented again = theft → revoke the whole family) and that access tokens are short (≤15 min) | Check `refreshTokens()`; add family/`deviceId` |
| B8 | **M** | `/app/bootstrap` is unauthenticated | Fine for flags, but make sure nothing internal leaks (city ids, ops numbers, the `account` menu must hold copy only). Cache + rate limit it |
| B9 | **M** | Account-menu endpoint/admin editor | Zod schema mirrors `CONFIG_KEYS.md` (reject, don't trim); admin-only write; `AdminAuditLog` entry; https-only URLs |
| B10 | **L** | Global limit 300/min/IP is generous for write endpoints | Tighter limits on `/rides` create/cancel, SOS, share-trip, coupon apply, payments |

### Authorization checks to verify route by route (IDOR)
- [ ] `GET/POST /rides/:id…` — rider can only read/cancel/rate **their own** ride (check `ride.riderId === token.sub` in the query, not after)
- [ ] Pilot endpoints reject rider tokens and vice versa (`typ` claim checked on every route)
- [ ] Share-trip link: token is unguessable (≥128-bit), expires, read-only, never exposes phone numbers
- [ ] SOS endpoint: rate-limited, tied to the caller, can't be triggered for another user
- [ ] Fare, surge, coupons, wallet, commission computed server-side only; reject client-sent amounts
- [ ] Socket.IO: authenticate on connect (token in `auth`, **not** in the query string), authorise room joins (a rider can only join their own `ride:<id>`), validate every payload
- [ ] Suspended accounts: access tokens stop working immediately (check status in a middleware or keep access TTL short)
- [ ] Admin panel: separate auth, strong passwords/2FA, login rate limit, CORS restricted to the admin origin, no admin routes reachable with a rider token

## C. Customer app — still to do / decide

| # | Sev | Item |
|---|-----|------|
| C1 | **M** | **Release build hygiene**: build with `flutter build apk/ipa --obfuscate --split-debug-info=build/symbols` and keep the symbols (upload to Crashlytics). Enable R8 (`isMinifyEnabled = true`, `isShrinkResources = true`) with a tested ProGuard file |
| C2 | **M** | **Google Maps / Firebase API keys** are in your working tree (`android/local.properties`, `ios/Flutter/Secrets.xcconfig`, `google-services.json`). They're gitignored, good, but a Maps key is always extractable from the app. In Google Cloud Console **restrict** each key: Android (package `com.prila.customer` + release **SHA-1**), iOS (bundle id), API restrictions (Maps SDK only). Keep Places/Directions/Geocoding on the **server** key (you already proxy them). Set budget alerts. If any key was ever pasted in chat/screenshots/commits, rotate it |
| C3 | **M** | **Certificate pinning** for `api.prila.in` (e.g. pin the SPKI of your cert + a backup) or at least the intermediate CA. Skip pinning for dev/tunnel builds. Plan a rotation path so a cert change can't brick the app |
| C4 | **M** | **Token storage**: `flutter_secure_storage` defaults are OK. Consider iOS `KeychainAccessibility.first_unlock_this_device` and Android `encryptedSharedPreferences` (test migration so existing users don't lose their login) |
| C5 | **L** | Clear user-specific caches on logout (bootstrap cache is not user data, but recents/places providers should be invalidated) |
| C6 | **L** | Root/jailbreak or emulator detection is not present. Optional for a ride app; Play Integrity / App Attest gives a stronger signal for OTP abuse (B4) |
| C7 | **L** | Screenshots/screen recording: consider `FLAG_SECURE` on OTP, payment and ride-OTP screens |
| C8 | **L** | Crashlytics: confirm no phone numbers, tokens or OTPs are in logged messages / custom keys; set a user id as an opaque id only |
| C9 | **L** | `pubspec` pins use `^` ranges: commit `pubspec.lock`, run `flutter pub outdated` and `dart pub audit`-style checks (or OSV scanner) in CI; same for `npm audit` on the backend |
| C10 | **L** | Android: `targetSdk` follows Flutter's default — keep it current for Play policy; no `usesCleartextTraffic` is set (good) |

## D. Right now, today

- [ ] `env/prod.json` currently points at a **temporary Cloudflare quick tunnel** to your laptop. Anyone with that URL can reach your local backend: keep `ALLOW_OTP_DEBUG` **off** for anything shared, use a throwaway database, close the tunnel when done, and **restore `https://api.prila.in/...` before any release build** (A4 will fail the build/start if it isn't https, but it won't know the tunnel is temporary).
- [ ] `prila-backend/prila-9c4ed-firebase-adminsdk-….json` (Firebase Admin service account) is in the repo folder. It's gitignored and untracked (verified) — keep it out of Docker images (`.dockerignore`), CI logs and chat; load it from a secret store / env in production. If it was ever shared, rotate it in Firebase console.
- [ ] Never paste tokens, OTPs, `.env` or key files into chats/issues/screenshots.

## E. Legal / compliance (not legal advice — confirm with counsel)

- India **DPDP Act 2023**: consent notice and purpose limits for phone/location/contacts, data-principal rights (access, correction, erasure → you need an account **delete** flow in-app, also required by Apple and Google Play), breach notification, retention schedule for ride and location history.
- App stores: privacy-policy URL, Play **Data safety** form and Apple **privacy labels** must match what the app really collects (location, phone, device ids, crash data, contacts if "Trusted Contacts" ships).
- **Insurance / Claims / Payments / Wallet** screens: insurance distribution (IRDAI), RBI payment-aggregator / PPI rules, PCI scope (use the gateway's hosted fields/SDK — never handle card numbers yourself), GST invoices.
- Trusted Contacts / Ride Circles store other people's phone numbers → get consent text and a way for them to opt out.
- Terms of use, privacy policy, cancellation/refund policy, and pilot (driver) agreement should be linked from the app (`support` config already has `termsUrl`/`privacyUrl`).
