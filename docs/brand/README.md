# Prila brand kit

Vector re-creations of the approved Prila logos. Everything in `svg/` is pure outlined paths — no fonts, no embedded bitmaps — so it renders identically in browsers, design tools and rasterisers.

`reference/` holds the original artwork supplied by the founders. It is **reference only** and must not ship in any app or site.

## Files

| File (`svg/`, `png/`) | What it is | Use it for |
|---|---|---|
| `prila-wordmark-light` | Gradient **p** + ink "rila" ™ | Light surfaces: app headers (light theme), admin |
| `prila-wordmark-dark` | Gradient **p** + white "rila" ™ | Dark surfaces: app headers (dark theme), splash |
| `prila-wordmark-mono-ink` / `-mono-white` | Single colour | Print, watermarks, one-colour contexts |
| `prila-lockup-dark` / `-light` | Wordmark + "The People's Ride" | Customer splash, marketing, store listing |
| `prila-lockup-i-dark` | Alternative: white letters, gradient **i** | Marketing alternate (not used in product UI) |
| `prila-wordmark-multicolor` | Upright, one colour per letter | Campaign / social only (not used in product UI) |
| `prila-mark` | Three-swoosh mark, transparent | Splash, native launch screen, avatars |
| `prila-app-icon` / `-square` | Mark on brand dark (`#0B0B12`) | Customer launcher icon, admin favicon |
| `prila-pilot-icon` | Mark + neon frame + PILOT pill | Pilot launcher icon |
| `prila-pilot-badge` | PILOT pill with speed wings | Pilot header, pilot splash |
| `adaptive-fg-*` | Android adaptive-icon foregrounds | Generated into `mipmap-*/ic_launcher_foreground.png` |

## Where each asset ships

- **Customer app:**
  - Header: `PrilaWordmark`, which switches automatically between the light and dark variants.
  - Splash: `PrilaMark` + `PrilaLockup`.
  - Launcher: `prila-app-icon`, plus an Android adaptive icon.
  - Native launch screen: the mark on `#0B0B12`.
- **Pilot app:**
  - Header: `PrilaWordmark` + `PrilaPilotBadge`.
  - Splash: mark + wordmark + badge.
  - Launcher: `prila-pilot-icon`, plus an adaptive icon with a PILOT pill.
- **Admin:**
  - Sidebar: wordmark (light).
  - Login: app icon + wordmark.
  - Favicon: `prila-app-icon.svg`, with PNG fallbacks.

Flutter widgets live in `lib/core/widgets/prila_brand.dart`, kept identical in both apps. Never reference brand PNG paths directly from feature code.

## Rules

- Do not recolour, stretch, re-type or add effects to the logos.
- Brand gradient only in the logo artwork. Product UI is flat (no gradients) — see `docs/UI_REFERENCE.md`.
- Minimum wordmark height: 20 dp/px. Minimum clear space: the height of the **i** dot on every side.
- Use the light wordmark on light surfaces and the dark wordmark on dark surfaces.

## Regenerating

`tools/gen.py` builds the SVG masters from geometry (letterforms, bezier blades, Poppins outlines for the tagline and PILOT). `tools/build_assets.py` renders them via headless Chrome into every app asset: Flutter 1x/2x/3x, Android mipmaps and adaptive icons, iOS AppIcon and LaunchImage, admin public files.

```bash
python -m venv .venv && .venv/Scripts/pip install shapely numpy pillow fonttools
.venv/Scripts/python docs/brand/tools/gen.py docs/brand/svg prila-customer-app/assets/fonts
.venv/Scripts/python docs/brand/tools/build_assets.py docs/brand/svg .
```

These tools are for the design pipeline only. They are not app dependencies.
