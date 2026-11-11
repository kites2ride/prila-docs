# Phase 2 — Admin Panel Foundation

> Implement task-by-task. Prod-only environments (no staging/dev flavors yet).

## Backend additions
- [x] `GET /admin/overview?from&to` (IST day bounds → UTC query)
- [x] `GET /admin/audit` paginated
- [x] Cities / zones list + upsert
- [x] Services list + patch
- [x] Fare rules list + upsert + `POST /admin/fares/preview`
- [x] Commission rules get/patch (basic)

## Admin app (`prila-admin`)
- [x] Vite + React 19 + TS + Tailwind 4
- [x] Login → sessionStorage JWT; shell + path router (no React Router)
- [x] `adminFetch`, `useAdminQuery`, `useStickyState`, `ListPage`, `Pager`, `StatCard`
- [x] Pages: Overview, App Config, Matching, Support, Maintenance, App Update, Cities/Zones, Services/Fares, Audit
- [x] Confirm dialogs for money/matching saves
- [x] `npm run typecheck` + `npm run build`
