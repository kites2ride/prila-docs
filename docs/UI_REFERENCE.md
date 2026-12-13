# Prila UI Reference

Client screens are **references**, not pixel-perfect targets. Build a clean, flat, high-contrast, outdoor-legible UI in the style of Uber / Rapido / Ola. **Zero gradients** in the product UI (the logo artwork is the only gradient).

Saved assets: `docs/ui-reference/customer-app-flow.jpg`, `pilot-app-flow.jpg`, `pilot-account-theme.png`.  
Brand kit: `docs/brand/` (vector masters + usage in `docs/brand/README.md`). Moodboards are **references only** — ship Rapido-simple UI per `.cursor/rules/50-ux-rapido-ax.mdc`.

**Font:** Plus Jakarta Sans (bundled in `assets/fonts`, SIL OFL — no runtime download). Telugu falls back to the system Telugu font. **Languages (launch):** English, Telugu.

## Design system (customer app — source of truth: `lib/core/theme/prila_colors.dart` + `prila_theme.dart`)

**85 / 10 / 5 rule:** 85% crisp neutral surfaces (white + soft cool grey) · 10% deep charcoal (text + primary buttons) · 5% brand accent.
**Flat & crisp:** cards are separated by background contrast (`#FFFFFF` vs `#F4F6F8`) and 1px borders. Soft shadow (`PrilaColors.floatingShadow`) **only** for widgets floating over the live map. No `elevation` above 2.
**No hardcoded colours / icons / gradients in screens** — enforced by `test/design_rules_test.dart`.

### Colours (light) — dark mode keeps the same roles (primary button = light fill + dark label)

| Token | Value | Use |
|-------|-------|-----|
| `brandDark` | `#0F172A` | Primary CTA, active nav, high-priority banners |
| `brandAccent` | `#6D28D9` (one hex to change) | Selected vehicle border, input focus, route line, links, active toggles |
| `brandAccentSoft` | `#F5F3FF` | Selected row fill, active chip, active nav pill |
| `bgPrimary` | `#FFFFFF` | Scaffold, sheets, floating cards |
| `bgSecondary` | `#F4F6F8` | Inputs, "Where to?" pill, fare box, secondary chips |
| `bgElevated` | `#F8FAFC` | Grouped list backgrounds |
| `bgScreen` | `#F6F7F9` | Scaffold of the tab screens (Home / Rides / Account) so white cards pop |
| `dividerSoft` / `borderNav` | `#F1F5F9` / `#E5E7EB` | Inset dividers inside cards / bottom-nav top divider |
| `borderDefault` / `borderStrong` | `#E2E8F0` / `#CBD5E1` | 1px outlines, dividers / drag handle, secondary button outline |
| `textPrimary` | `#0F172A` | Headings, prices, titles |
| `textSecondary` | `#475569` | Addresses, descriptions |
| `textMuted` | `#64748B` | Hints, ETAs, inactive tabs |
| `textDisabled` | `#94A3B8` | Disabled only |
| `textOnDark` / `textOnDarkMuted` | `#FFFFFF` / `#CBD5E1` | On `brandDark` / accent |
| `pickupGreen` / `pickupGreenSoft` | `#16A34A` / `#DCFCE7` | Pickup dot, confirmed, applied coupon |
| `dropRed` / `dropRedSoft` | `#E11D48` / `#FFE4E6` | Drop square, cancel, errors |
| `ratingAmber` | `#F59E0B` | Stars, "fastest", surge/traffic warning |

Dark mode: `bgPrimary #0B1220`, `bgSecondary #131C2E`, `borderDefault #1E293B`, `textPrimary #F8FAFC`, `brandDark #F8FAFC` (inverse CTA), `brandAccent #A66BFF`. No pure `#000000` anywhere.
Brand purple/pink identity lives in the **logo** and the accent only; the old five-colour gradient is retired from product UI.

### Typography — Plus Jakarta Sans, tabular figures on every style (fares, distances, OTP, ETA never jump)

| Role | Size / weight / tracking | Colour |
|------|--------------------------|--------|
| Screen title / greeting | 22–24 / w700 / -0.5 | textPrimary |
| Section / sheet header | 18 / w700 / -0.3 | textPrimary |
| Vehicle name / price | 16–17 / w700 / -0.2 | textPrimary |
| Button label | 16 / w600 / -0.2 | textOnDark / textPrimary |
| Address title / input | 15 / w600 / -0.1 | textPrimary |
| Body / address subtitle | 13–14 / w400 | textSecondary |
| ETA / meta / badges | 12 / w500 / +0.1 | textMuted |

Accent colour on text is for tappable links only; semantic colours only for status pills.

### Spacing & radius (`PrilaSpace`, `PrilaRadius`)
4/8 grid. Screen padding 16 (20 on onboarding/login). Radii: chips & OTP boxes 8 · inputs & search 12 · buttons 14 · cards & ride rows 16 · bottom-sheet top corners 24 · pills 999.

### Components
- **Button** (`PrilaButton`): full width, min height 54, radius 14, flat. `primary` = solid `brandDark`; `secondary` = white + 1.2px `borderStrong`; `destructive` = `dropRedSoft` fill + `dropRed` label.
- **Bottom sheet:** white, 24px top radius, 40×4 drag handle (10px top / 16px bottom), sticky footer with the CTA above a 1px divider.
- **Vehicle rows:** `[icon 56×40] [name + trip summary] [bold fare]`; selected = `brandAccentSoft` fill + 2px `brandAccent` border, radius 16.
- **"Where to?"**: white, 54px, radius 16, 1px border + very soft shadow (`searchShadow`), green dot, "Now" pill. Between them a rotating placeholder (`RotatingHint`, every 2.6s, vertical slide + fade 400ms): "Where to?" (dark w600) → "Search Home..." → "Search Work..." → "Railway Station..." → "Bus Stand..." (slate w500); static under reduce-motion.
- **Bottom nav:** floating obsidian capsule (`navCapsule` `#0F172A`, 66px, fully round, margin 16/0/16/14, 1px white-8% border, soft shadow) hovering above the bottom edge; the Scaffold uses `extendBody: true` and scrollable tab bodies add `context.navBottomSpace` (100px) so nothing hides behind it. Tabs Home / Rides / Wallet / Account. Active = animated violet pill (`navPill` `#6D28D9`, radius 26, padding 16×8) with a **filled** white 20px icon + w600 11.5px label; inactive = **outlined** `#94A3B8` 21px icon + 11px w500 label. 220ms easeOutCubic. Tablets use a side rail instead.
- **Home header:** logo + bell, then "Pickup from" (12px muted) over a tappable one-line address (map pin, bold 16px, chevron-down) from the rider's live location; tap opens search focused on pickup. 
- **Home promo banner:** slim 72px dark banner between the service grid and Recents; title/body/cta/deep link come from the server promo; the button shows only with a valid deep link.
- **Service cards:** 2 columns, 94px, 12px gaps. White card, 16px radius, 1px `borderNav`, shadow black 3% / blur 8. Name (15 w700), muted 12px subtitle and, under it, a tiny soft-violet badge (bike = "Fastest") top-left; 48×48 solid pastel tile bottom-right (fill + 1px border + saturated 24px icon): bike sky `#E0F2FE/#BAE6FD/#0284C7`, auto amber `#FEF3C7/#FDE68A/#D97706`, parcel pink `#FCE7F3/#FBCFE8/#DB2777`, logistics green `#DCFCE7/#BBF7D0/#16A34A` (tokens `serviceTints`; dark mode has darker equivalents). Icons: bike = motorcycle, auto = rickshaw (Flutter built-in glyphs), parcel/logistics Lucide. Zero gradients. Subtitle / badge come from `services[].subtitle` / `.badge` when the server sends them.
- **My Rides:** title, All / Completed / Cancelled chips (active = dark fill), cards with service badge, name, "Today • 3:49 PM", status pill, route, divider, Rebook + bold fare.
- **Route:** solid green circle → dashed 1.5px line → solid red square. Never map-pin icons for both rows.
- **OTP / plate:** dark pill with white tabular digits (ride OTP); plate in a grey bordered pill, uppercase.
- **Icons:** `lucide_icons_flutter` only. **Loading:** pulsing skeleton blocks (`SkeletonBox`, `ShimmerLoader`), never a centred spinner on an empty screen.

Manual Dark Mode toggle in Account (persisted).

**Accessibility:** min tap target 48; text scale 0.85–1.3 without overflow; contrast checked in both modes.

## Wallet & Account screens (customer app)

- **Wallet tab:** title; obsidian *Prila Credits* card (`₹0.00` or the server balance, tabular figures, chevron opens credit history, info chip "Earned from referrals & cashback • Auto-applies on rides", no Add Money / Gift Card); *Payment methods* group (UPI Scan and Pay / Cash, accent check marks the default, tap switches it — a stored preference, the ride is still recorded as cash and the rider pays the driver directly); *Promotions & Referrals* group (Promotions + count pill → sheet of server promo codes with Apply, Add promo code → sheet, Add referral code → sheet). Promo codes work through the booking estimate (flag `coupons`); referral codes need flag `referrals`; credits/promos need flag `wallet`.
- **Account tab:** profile header (name, phone, rating badge only when the server has a rating, 56px violet avatar), 2×2 quick cards (Help, Safety & SOS with rose border, Saved Places, Notifications — Wallet and Rides are in the bottom bar), growth cards (Invite friends → Refer & Earn sheet with copy + WhatsApp share; "You have active promos" only when the server has promos), any server `account` sections, then *App & More* (Earn with Prila, Dark Mode switch in accent, Language picker English/తెలుగు) and Log Out + `Prila vX.Y.Z`.
- Tabs reserve 110px at the bottom for the floating nav. Tints are the solid pastel tokens (`serviceTints`: sky, amber, pink, green, violet, rose, slate). Zero gradients.

## Shared widgets (`core/widgets`)

| Widget | Role |
|--------|------|
| `PrilaButton` | Primary / secondary / destructive button |
| `PrilaCard` | Surface container |
| `LocationPairTile` | Green circle → dashed line → red square |
| `FareChip` | Display server fare |
| `StatTile` | Earnings / KPI tile |
| `PilotInfoCard` | Pilot + vehicle + rating |
| `RadarSearchAnimation` | Finding pilot |
| `StatusChecklist` | searching / matching / confirming |
| `EtaBanner` | e.g. "On the way • 6 min" |
| `SettingsTile` | Account rows |
| `PrilaBottomNav` | 4-tab nav |
| `PrilaAppHeader` | Logo + bell + greeting |
| `EmptyState` / `ErrorState` / `ShimmerLoader` / `SkeletonBox` | Screen states (skeleton = pulsing grey blocks) |

## Customer app screens (v1)

1. Splash  
2. Permissions explainer  
3. Phone login → OTP  
4. Profile setup  
5. Home — greeting, server-driven service tiles (Bike / Auto / Parcel·Logistics), promo, recent/saved Home/Work  
6. Search pickup/drop  
7. Estimate — map + route, fare per service, payment method, Find Ride  
8. Finding a Pilot — radar + checklist, cancel  
9. Ride Confirmed — pilot card, rating, vehicle, call, ride OTP, Track Ride  
10. Live tracking — moving marker, ETA banner  
11. Trip complete — rating + tip-ready  
12. My Rides — list, detail, receipt  
13. Wallet  
14. Account — profile, saved places, language, dark mode, support, SOS, log out, delete account, version  
15. Notifications  

**Global gates:** update dialog, maintenance screen, home promo.

### Booking flow as built (Step 4)

Rapido/Uber pattern, icon-first, one primary action per screen. Brand gradient only on the logo and the main button. Pickup is always **green (circle)**, drop is always **pink (square)**: dots, pins and map markers all use these.

| Screen | Route | What the rider does | States handled |
|--------|-------|---------------------|----------------|
| Home | `/home` | Big "Where to?" bar; Bike / Auto large tiles, other services as rows; Home / Work shortcuts and 3 recents (one tap → fare screen) | active ride on top, "not in your area" notice from bootstrap |
| Search (set_route) | `/book` | Pickup defaults to current location; type drop. Empty: Set on map → saved → recents. Typing: own recents, ops landmarks, then Google ("Powered by Google") | location off / denied / denied forever, offline, search down, no results |
| Set on map | `/book/map?end=pickup\|drop` | Drag the map under a fixed pin; address appears when the map stops; Confirm | address lookup failed (can still confirm) |
| Fare (quote_ready) | `/book/confirm` | Route line + pins; switch service; ₹ fare, km · min, Cash; Book | loading skeleton, out of service area, offline / error + Retry, quote expired → refreshed |
| Tracking | `/ride/:id` | Map with route and pilot arrow gliding between updates; status, ETA, OTP below | re-centre after the rider pans |

**Cost rules in the UI:** search waits for `maps.autocompleteMinChars` and debounces by `maps.autocompleteDebounceMs` (both from bootstrap). One session token per search, ended by the place lookup. Address lookup runs only after the map settles. No Google calls during a ride.

## Pilot app screens (v1)

1. Splash  
2. Phone login → OTP  
3. Onboarding / KYC — personal, vehicle type/number, docs from server list (DL, RC, ID, selfie, bank/UPI)  
4. Under review / rejected-with-reason  
5. Request home — online/offline, incoming offer card (pickup/drop, distance, fare, Accept/Skip countdown), today's earnings + trips  
6. Navigate to pickup (Google Maps intent)  
7. Arrived  
8. Enter rider OTP → start  
9. In trip  
10. Complete + collect cash  
11. My Earning — Today/Week/Month, chart, transactions incl. platform fee  
12. My Review  
13. Wallet — balance, platform dues, payouts  
14. Account — current booking, history, my account, language, dark mode, log out, delete, version  

### Trip screen as built (Step 5)

One screen for the whole trip (`/ride/:id`): map on top, a panel below with **one instruction, one place, one action**.

| Stage (ride status) | Heading | Map | Action |
|---|---|---|---|
| `pilot_assigned` / `pilot_arriving` | Go to pickup · "1.2 km to pickup" | own blue dot + green pickup pin | Navigate · **I've arrived** |
| `pilot_arrived` | Ask rider for OTP | pickup pin | 4 OTP boxes → **Start trip** (enabled at 4 digits; wrong OTP clears the boxes) |
| `in_progress` | Drop the rider · "Trip 4.3 km" | stored route line (dashed straight line if none) + pink drop pin | Navigate · "Collect ₹48 cash" · **Complete trip** |

- **Navigate** hands off to the phone's maps app: Android → Google Maps turn-by-turn (`mode=l` two-wheeler for bike/parcel, `d` for auto); iPhone → Google Maps app, else Apple Maps; last resort → Google Maps web. No Google API cost to Prila.
- The map fits pilot + target on load and on each stage change; a re-centre button appears only after the pilot pans.
- The screen follows the 2 s active-ride poll, so a rider cancel shows without a manual refresh.
- Offer card on home shows "x km to pickup · Trip y km" (computed on the phone).

## Admin — Live map (Step 6)

Separate page (**Live map**, second in the menu), one city at a time (dropdown; remembers the last city).

- **Refresh:** every 5 s the page asks the backend for the city's pilots and live rides and moves the dots (1 s glide); the Google map itself loads once. Paused while the browser tab is hidden. "Updated Xs ago" turns red after 15 s without a successful update.
- **Pilot dots** (letter = B/A/P/L vehicle): green = free, amber = deciding on an offer, purple = on a ride, grey = no GPS within `dispatch.locationTtlSec` (not getting rides).
- **Rides:** pink pulse = rider looking for a pilot (at pickup); dashed purple line from green pickup dot to pink drop square = ride in progress.
- **"Right now" counts** double as filters (click a row to show only those).
- **Layers** (checkboxes): Pilots, Rides, Service zones (on by default); **Busy areas right now** and **Riders turned away** (off by default).
  - Busy areas: surge-size hexes (~5 km²), riders in the last 10 min vs free pilots; yellow balanced → orange → red (send pilots). Refreshes every 30 s.
  - Riders turned away: ~0.7 km² hexes outside zones within 40 km of the city, last 90 days; darker = more attempts (where to expand).
- **Click a dot or line** → side card (pilot: name, vehicle number, status, last GPS, current ride; ride: status, from/to, waiting/booked time, pilot, ride id) with a link to Pilots / Rides.

## Implementation notes

- Home tiles and promos from bootstrap factories — not hardcoded feature widgets.
- Fare amounts only displayed from server responses.
- One exhaustive `switch` on ride status drives sheets/screens.
- Customer and pilot `core/theme` + `core/widgets` stay aligned when possible.
