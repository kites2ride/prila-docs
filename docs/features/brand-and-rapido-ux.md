# Brand assets + Rapido-simple UX

## What shipped
- Flat brand mark + wordmarks under `docs/brand/` (also copied into customer/pilot `assets/brand/` and admin `public/brand/`).
- Cursor rule `.cursor/rules/50-ux-rapido-ax.mdc` (always apply): Rapido-simple UX, implicit state machines, UX/DX/AX decision rule.
- `ui-ux-pro-max` skill installed for Cursor user skills, Claude user skills, and `.cursor/skills/`.
- Public site (`prila.in`) uses the mark, scroll sections (services, how it works, pilots, safety), legal pages unchanged in spirit.
- App headers + admin login/shell show the mark next to the gradient wordmark.

## Design intent
- Screenshots are **references only** — not pixel clones.
- Prefer large tiles, one primary CTA, ≥48dp taps, gradient only on CTAs/logo accents.
- Ride statuses remain server-authoritative; UI machines must map to them.

## Follow-ups
- Replace JPG marks with designer-final SVG exports when available.
- Add iOS `GoogleService-Info.plist` for Crashlytics/FCM.
- Optional: deeper Rapido home-tile polish in Flutter (icon-first Bike/Auto) behind feature flags.
