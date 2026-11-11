# Phase 6 — Ops layer + UI polish

**Status:** complete

## Ops
- **FCM push:** `sendPush` no-ops until `FIREBASE_SERVICE_ACCOUNT_PATH` is set. Device token register + permission sync + admin send + ride milestone pushes + inbox.
- **Analytics:** `POST /analytics/events`; admin event list; overview DAU / logins / screen time.
- **Permissions stats:** `POST /devices/permissions` from apps; `GET /admin/permissions/stats`.
- **Home promo:** config singleton `home_promo` (per app); customer home banner from bootstrap.
- **Reports inbox:** create + admin resolve/dismiss.
- **SOS:** rider create + admin ack; optional topic push `ops_sos`.
- **Share trip:** signed 6h token; public read strips fare/phone (coarse pickup only).
- **Nudges:** `NudgeRule` + 15-min cron (disabled seeds: IDLE_PILOT, RIDER_COMEBACK).

## UI polish
- Shared Flutter widgets: shimmer, LocationPairTile, FareChip, StatTile, PilotInfoCard, EtaBanner, PrilaAppHeader, RadarSearchAnimation, StatusChecklist, OtpBoxes.
- Hot paths retrofitted (customer + pilot).
- Admin brand neutrals + skeleton ListPage + new ops nav pages.

## Later (you)
- Place Firebase service account JSON path in backend `.env`.
- Add `google-services.json` / `GoogleService-Info.plist` to Flutter apps.
