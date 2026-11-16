# Prila UI Reference

Client screens are **references**, not pixel-perfect targets. Build a clean, minimal, modern, professional UI. Brand gradient only on CTAs, logo, and sparse accents — not a colourful treatment on every screen.

Saved assets: `docs/ui-reference/customer-app-flow.jpg`, `pilot-app-flow.jpg`, `pilot-account-theme.png`.  
Brand kit: `docs/brand/` (vector masters + usage in `docs/brand/README.md`). Moodboards are **references only** — ship Rapido-simple UI per `.cursor/rules/50-ux-rapido-ax.mdc`.

**Font:** Poppins (bundled). **Languages (launch):** English, Telugu.

## Brand

**Gradient (CTAs, logo, key accents only):**  
Yellow `#FFC400` → Orange `#FF8A00` → Pink `#FF2D95` → Purple `#8B2CF5` → Cyan `#00C2FF`

| Token | Value |
|-------|-------|
| Primary | Purple `#8B2CF5` |
| Secondary | Pink `#FF2D95` |
| Pickup / success | Green `#5BD100` |
| Drop pin | Pink `#FF2D95` |
| Error / Log Out / Delete | Red `#E53935` |

### Light mode

| Token | Value |
|-------|-------|
| Background | `#F7F6FB` |
| Surface | `#FFFFFF` |
| Border | `#ECEAF2` |

### Dark mode

| Token | Value |
|-------|-------|
| Background | `#0B0B12` |
| Surface | `#16161F` |
| Raised | `#1E1E2A` |
| Border | `#2A2A38` |

Manual Dark Mode toggle in Account (persisted).

**Typography:** Poppins (bundled assets — confirm with owner). Defined type scale in `core/theme`.

**Shape:** cards 16–20 radius; full-width pill gradient buttons height 52–56; soft gradient "aurora" header swoosh; 4-tab bottom nav with active tab in gradient/primary.

**Accessibility:** min tap target 48; text scale up to 1.3 without overflow; contrast checked in both modes.

Implement colours/spacing via `ThemeExtension` — no hardcoded colours/sizes inside features.

## Shared widgets (`core/widgets`)

| Widget | Role |
|--------|------|
| `PrilaGradientButton` | Primary CTA |
| `PrilaCard` | Surface container |
| `LocationPairTile` | Green/pink pins + dotted connector |
| `FareChip` | Display server fare |
| `StatTile` | Earnings / KPI tile |
| `PilotInfoCard` | Pilot + vehicle + rating |
| `RadarSearchAnimation` | Finding pilot |
| `StatusChecklist` | searching / matching / confirming |
| `EtaBanner` | e.g. "On the way • 6 min" |
| `SettingsTile` | Account rows |
| `PrilaBottomNav` | 4-tab nav |
| `PrilaAppHeader` | Logo + bell + greeting |
| `EmptyState` / `ErrorState` / `ShimmerLoader` | Screen states |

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
