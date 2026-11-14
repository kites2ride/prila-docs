# Brand assets + Rapido-simple UX

## What shipped
- Vector brand kit in `docs/brand/` (see `docs/brand/README.md`): SVG masters re-drawn from the supplied artwork, plus a reproducible generator. Founder artwork kept only in `docs/brand/reference/`.
- Apps ship rendered PNGs (`assets/brand/`, 1x/2x/3x) via `core/widgets/prila_brand.dart`. Admin ships SVGs in `public/brand/`.
- Launcher icons: customer = swoosh mark on `#0B0B12`; pilot = neon-frame icon with PILOT pill. Both include Android adaptive icons, an Android 12 splash colour and an iOS AppIcon. Native launch screens use the dark canvas + mark.
- Cursor rule `.cursor/rules/50-ux-rapido-ax.mdc` (always apply): Rapido-simple UX, implicit state machines, UX/DX/AX decision rule.
- `ui-ux-pro-max` skill installed for Cursor user skills, Claude user skills, and `.cursor/skills/`.
- Public site (`prila.in`) uses the mark, scroll sections (services, how it works, pilots, safety), legal pages unchanged in spirit.
- App headers show the theme-aware wordmark (pilot adds the PILOT badge). Splash shows mark + lockup on the dark canvas. Admin shell/login use the wordmark; favicon = app icon.

## Design intent
- Screenshots are **references only** — not pixel clones.
- Prefer large tiles, one primary CTA, ≥48dp taps, gradient only on CTAs/logo accents.
- Ride statuses remain server-authoritative; UI machines must map to them.

## Follow-ups
- If a designer delivers final vector exports, drop them into `docs/brand/svg/` and rerun `tools/build_assets.py`.
- Public site (`prila.in`, not in this workspace) still needs the new `docs/brand/svg` files deployed to `/var/www/prila/brand/`.
- Add iOS `GoogleService-Info.plist` for Crashlytics/FCM.
- Optional: deeper Rapido home-tile polish in Flutter (icon-first Bike/Auto) behind feature flags.
