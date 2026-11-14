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

## Implementation notes

- Home tiles and promos from bootstrap factories — not hardcoded feature widgets.
- Fare amounts only displayed from server responses.
- One exhaustive `switch` on ride status drives sheets/screens.
- Customer and pilot `core/theme` + `core/widgets` stay aligned when possible.
