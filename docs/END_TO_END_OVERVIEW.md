# Prila — how it works end to end

*Status as of 16 Nov 2026 (after Maps Steps 1–7). Plain-language overview for the owner and the team.
Technical details live in `API_CONTRACT.md`, `CONFIG_KEYS.md`, `UI_REFERENCE.md` and `features/dispatch.md`.*

---

## 1. The four pieces

| Piece | Who uses it | What it does |
|---|---|---|
| **Prila** (customer app) | Riders | Book bike / auto / parcel / logistics, see the fare first, track the pilot, pay cash, rate |
| **Prila Pilot** (pilot app) | Drivers ("pilots") | Go online, get ride offers, navigate with Google / Apple Maps, run the trip, see earnings |
| **Admin panel** (web) | Prila ops team | Live map, rides, pilots, zones, fares, settings, payouts, reports |
| **Backend** (server) | All three above | Decides fares, finds pilots, checks service zones, talks to Google, keeps money records |

**Rule:** the apps never decide anything important themselves. Price, service area, which pilot gets the ride, and
every limit come from the backend, and ops can change them in the admin panel without a new app release.

---

## 2. Rider journey (customer app)

1. **Open the app → Home.** A big **"Where to?"** bar and service tiles: Bike and Auto as big tiles, Parcel and Logistics below.
   It also shows Home / Work shortcuts, the last 3 places and any ride that is still going on.
   - If the rider is **outside the service area**, a notice says so right away ("Prila is not available here yet").
2. **Search.** Pickup fills in from **current location**. The cursor jumps to **Drop**.
   - Before typing: "Set location on map", saved places, recent places.
   - While typing (from 3 letters): own recent places first, then **landmarks added by ops** (e.g. Kazipet Junction),
     then Google results ("Powered by Google").
   - Any place can be saved as **Home** or **Work**.
3. **Or set on map.** The rider drags the map under a fixed pin. The address appears when the map stops moving.
4. **Fare screen.** It shows:
   - the route on the map;
   - **one clear price in ₹**, plus km · min and Cash;
   - a service switcher (Bike / Auto / …).

   The price is **locked** for 2 minutes (the quote). If it expires, it refreshes by itself.
   - Outside the service area → a clear "not here yet" screen instead of a price.
5. **Book.** One tap. A double tap can't create two rides.
6. **Finding a pilot.** The backend offers the ride to nearby free pilots, closest first (see section 4).
   If nobody accepts within ~2 minutes, the rider is told "no pilot found" and can try again.
7. **Pilot assigned → tracking.** The map shows:
   - the pilot as an arrow that glides and turns;
   - "Arriving in N min";
   - the **4-digit start OTP**;
   - the **pilot card**: photo, name, ★ rating, and the **vehicle number in large plate-style letters** so the rider can
     match the bike or auto. The pilot's phone number is never shown.

   If the pilot cancels, the rider is **not** cancelled: the app shows **"Your pilot cancelled. Finding you another
   pilot…"** and searches again automatically, for free.
8. **Pilot arrives → rider tells the OTP → trip starts.** The map shows the route to the drop.
9. **Drop → pay cash → rate the ride.**

**Parcels:** on the fare screen the rider picks **Pay at pickup** (sender pays the pilot) or **Pay at drop** (receiver
pays the pilot).

**Cancelling (rider):** free while searching. After a pilot is assigned, a **cancellation fee** (₹20 by default, set
per fare rule) applies.

---

## 3. Pilot journey (pilot app)

1. **Sign up → KYC.** Personal details, vehicle type and number, and documents (DL, RC, ID, selfie, bank / UPI).
   Documents are stored privately. The pilot sees **"Documents under review"**.
   - Ops get a red count on **KYC review** in the admin panel (plus an optional desktop pop-up) and approve or reject.
   - **Rejected:** the app shows "Your documents were rejected by the Prila admin", the **reason**, "Please contact
     admin" with a **Contact admin** button, and **Re-upload documents** (the wrong ones are highlighted). Only the wrong ones need uploading again; the
     others are kept on the server, even if the app was reinstalled.
   - Only approved pilots can go online.
2. **Go online.** Allowed only when:
   - location is on;
   - the pilot is **inside a service zone** for their vehicle type.

   Otherwise the pilot sees a clear message.
3. **Ride offer.** A card shows:
   - pickup and drop;
   - **"1.2 km to pickup · Trip 4.3 km"**;
   - the fare.

   The pilot taps **Accept** or **Skip**. Each offer waits 15 seconds.
4. **Trip screen.** The map is on top. Below it there is one instruction, one place and one big button:
   - **Go to pickup**: **Navigate** opens **Google Maps** (two-wheeler mode for bike / parcel). On iPhone it falls back
     to **Apple Maps**. Then the pilot taps **I've arrived**.
   - **Ask rider for OTP**: the pilot types the 4 digits and taps **Start trip**.
   - **Drop the rider**: Navigate to the drop, then "Collect ₹123 cash" and **Complete trip**.
   - **Cancel ride** (before the trip starts): pick a reason (vehicle problem, pickup too far, rider not reachable,
     emergency, other). The rider is automatically given another pilot. No penalty for now.
   - **Parcels:**
     - Pay at pickup: "Collect ₹X from the sender before you start". Start is enabled only after the pilot confirms
       the cash. If the sender refuses, the pilot cancels with "Sender refused to pay".
     - Pay at drop: "Collect ₹X from the receiver". If they refuse, the pilot taps **Receiver didn't pay**; the ride
       completes and ops follow up.
     - **Call sender** is available during the delivery.
5. **Earnings / Wallet / Reviews.**
   - Earnings: today / week / month and trips.
   - Wallet: platform dues (commission, 15% by default), withdrawable balance and payout requests.
   - Reviews: ratings from riders.

**Directions always open outside Prila** (Google Maps or Apple Maps). Prila never pays for turn-by-turn navigation.

While online, the pilot app sends GPS about every 4 seconds. It sends GPS **only while online**.

---

## 4. What happens in between (dispatch)

1. The rider books. The backend looks for **free, online, approved** pilots of the right vehicle type near the pickup.
   - It searches in hexagon rings: ~0.7 km² tiles, up to 3 rings and 3 km.
2. It offers the ride to the **closest pilots first** (up to 5 at a time). Each offer lasts 15 seconds.
   If nobody accepts, it tries the next ones and widens the search.
   - It stops after 2 minutes with **"no pilot found"**.
3. The first pilot to accept gets the ride. The others' offers disappear.
4. **Pilots with stale GPS** (nothing for 30 seconds) are skipped. So are fake or jumping locations.

All these numbers live in admin settings (**Dispatch** page) and can be tuned with real Warangal data.

---

## 5. How the fare is decided

### Short answer

**The rider pays exactly the price shown before booking.** Once booked, nothing changes it: not traffic, not a longer
road, not waiting at a signal.

For the **same Point A → Point B**, the price changes only for these reasons. The rider always sees the reason on the
fare screen ("Night fare", "Rush hour", "High demand", "Heavy traffic") and the line "1.2× the normal fare".

| What can change the price for the same A → B | Today |
|---|---|
| **Admin edits the fare rule** (base fare, per km, per minute, minimum fare, platform fee, fixed multiplier) | Yes. This is the main lever. |
| **Night** | **Yes**, inside the city's night hours (admin → Cities → Pricing times, default 10 pm–6 am). Multiplier per service in Services & fares (default 1.2×). |
| **Rush hour** | **Yes**, inside the rush-hour bands set per city (admin → Cities → Pricing times). None by default. Free: no Google cost. |
| **Fewer drivers in the area** (live surge) | **Yes. On by default.** See the table below. |
| **Live traffic** | **Off by default.** Switch: Maps settings → `routeTrafficAware`. When on, a jam adds its extra minutes at the per-minute rate. Google charges more per route call. |
| **Overall cap** | Night × rush hour × high demand × traffic together are **never more than 1.5× the normal fare** (per city; admin can set it lower, never higher). |
| **Coupon** | Only lowers the price. Applied **after** surge, so the rider always gets the full discount. |
| **Vehicle type** | Yes. Bike and auto have different rates and different road routes (two-wheeler vs car). |
| **Waiting at pickup** | **No, not yet.** The fare rule has a waiting charge, but it isn't charged. |
| **Google is down** | Rare. The backend uses straight-line distance × a road factor, so the price can differ slightly. |
| **Google changes its road map** | Rare, small. The same route is reused for 15 minutes. |

### The formula (what the backend does)

```
normal price = base fare + (per-km rate × road km) + (per-minute rate × normal drive minutes)
trip price   = base fare + (per-km rate × road km) + (per-minute rate × drive minutes, with traffic if that is on)
             × night      (service's night multiplier, only inside the city's night hours)
             × rush hour  (the band's multiplier, only inside a band; overlapping bands → the higher one)
             × demand     (live surge × the fare rule's fixed multiplier)
             → never more than cap × normal price            (cap 1.5× unless admin lowers it)
             → at least the minimum fare
             − coupon discount                               (if any; after surge)
rider pays   = trip price + platform fee
```

- **The price is locked into the quote** (2 minutes to book) and copied onto the ride. Completing the trip uses the
  same number, with the reasons saved on the ride.
- Night and rush hours use the **city's local time** at the moment of the quote.

**Example** (Bike, default rates: ₹20 base, ₹8/km, ₹1/min, ₹30 minimum, ₹5 platform fee, night 1.2×):
Kazipet → MGM Hospital, 9.1 km road, 25 min normal drive time.

| When | Trip price | Rider pays (+ ₹5, rounded) |
|---|---|---|
| 2 pm, quiet | 20 + 8 × 9.1 + 1 × 25 = ₹117.8 | **₹123** |
| 11 pm (night 1.2×) | 117.8 × 1.2 = ₹141.4 | **₹146** |
| 9 am rush band 1.1× and busy area 1.2× | 117.8 × 1.1 × 1.2 = ₹155.5 | **₹161** |
| 11 pm, busy area 1.4× (1.68× → capped) | 117.8 × 1.5 = ₹176.7 | **₹182** |
| With live traffic on, 10 min jam | 117.8 + 10 = ₹127.8 | **₹133** |

### Live surge ("High demand")

- The city is split into ~5 km² hexagons.
- For the pickup's hexagon, the backend compares **different riders who asked for a fare in the last 10 minutes** with
  **free pilots there now**. One rider refreshing the fare screen counts once, so nobody pushes up their own price.

| Riders asking ÷ free pilots | Price |
|---|---|
| under 1.5 | normal |
| 1.5 or more | ×1.2 |
| 2.5 or more | ×1.4 |
| 4 or more | ×1.5 (surge's own maximum) |

  Example: 3 riders asking and 2 free pilots → 1.5 → ×1.2. All values are editable (admin → Surge).
- Surge is **decided once at the quote** and never changes after booking.
- The "Busy areas right now" layer on the Live map shows where it applies.

**Not built yet:** a waiting charge after X free minutes.

---

## 6. What the admin can do and monitor

### Watch live

| Page | What you see / do |
|---|---|
| **Live map** (per city) | Every online pilot as a coloured dot that moves every 5 s: free / deciding / on a ride / no GPS. It also shows riders looking for a pilot (pink pulse), rides in progress (pickup → drop line) and service zones. Click any dot for details. "Right now" counts work as filters. Optional layers: **Busy areas right now** (where to send pilots) and **Riders turned away** (where to expand, last 90 days). |
| **Overview** | Headline numbers |
| **KYC review** | Red count of pilots waiting (plus optional desktop pop-ups). Open a pilot, view documents (click to enlarge), **Approve**, or **Reject** with a required reason and the wrong documents ticked. Waiting / Approved / Rejected tabs. |
| **Rides** | Find any ride by status, see its details and timeline, cancel a ride. **⚠ Payment not collected** filter: parcels where the receiver didn't pay, with a "Mark resolved" note. |
| **SOS** | Emergency alerts from rides |
| **Maps (cost)** | Google usage counters: billable calls vs free cache hits, and the settings that control cost (kill switch, limits, minimum letters, debounce) |

### Manage people and money

| Page | What you do |
|---|---|
| **Pilots** | List pilots (vehicle, KYC status), suspend / unsuspend, settle commission dues |
| **Payouts** | Approve, mark paid or reject pilot withdrawal requests |
| **Reports / Analytics** | Trips, revenue, commission, trends |
| **Audit log** | Who changed what in the admin panel, and when |

### Control where and how Prila works

| Page | What you do |
|---|---|
| **Cities** | Add or enable cities |
| **Zones (map)** | Draw **service zones** (where rides are allowed, per vehicle type, with a district label) and **blocked zones** (no pickups, e.g. airport). "Test a point" checks any location. |
| **Zone rules** | Turn enforcement on or off, and edit the messages riders and pilots see outside the zones |
| **Landmarks** | Add well-known local places (stations, hospitals, colleges). Search finds them for free, before asking Google. |
| **Services & fares** | Per city and vehicle: base fare, per km, per minute, minimum fare, platform fee, cancellation fee, multipliers. Includes a fare preview calculator. |
| **Dispatch / Surge / Pilot quality** | Search radius, offer timeout, retries, GPS freshness, surge on / off and its table, pilot quality rules |
| **App config / Home promo / Nudges / Push** | Feature flags, home banners, nudges and push notifications without an app release |
| **Maintenance / App update / Support** | Maintenance mode, force or optional update, support contacts |

---

## 7. Google Maps: cost and key safety (Step 7 results)

### Google calls per ride (measured by an automated test)

| Moment | Google calls |
|---|---|
| Pickup from current location (address lookup) | 1 |
| Typing the drop (3+ letters, ~2 pauses) | 2 searches |
| Tapping a Google result | 1 place details |
| Fare screen: bike, switch to auto, back to bike, refresh | 2 (one route per vehicle type; the rest are reused) |
| Booking, whole pilot trip, rider tracking, admin live map | **0** |
| **Total, new rider typing a new place** | **6 requests** |
| **Repeat rider using a recent / saved place or a landmark** | **1** (just the route) |

- When a search ends with picking a result, Google bills the typing as part of that one place lookup (session
  pricing), so the typing calls cost little or nothing extra.
- Both apps' maps (showing the map, pins, pilot movement) are **free** on mobile.
- The admin map costs one map load per page visit (10,000 free per month).
- Navigation runs in Google / Apple Maps: **₹0 to Prila**.
- Ops can see live counts on **Maps (cost)**.

### Keys: each one only works in its own place (tested 16 Nov 2026)

| Key | Lives in | Tried from this PC (wrong place) | Inside the builds |
|---|---|---|---|
| Android | app build (gitignored `local.properties`) | **Refused** by Google | only in the two APKs |
| iOS | app build (gitignored `Secrets.xcconfig`) | **Refused** | — (iOS not built on Windows) |
| Admin web | admin `.env` (built into the website) | **Refused** (paid lookups, and a fake website address) | only in the admin website |
| Server | backend `.env` only | **Refused** (this PC isn't the server) | **in no app, no website** |

- No key is in any git repository or git history (scanned all 5 repos).
- **Action for go-live:** the server key is locked to the server's IP address. When the backend moves to its real
  server, add that server's IP to the key's allowed list in Google Cloud, or Places / Routes will fall back.
- Bookings still work without Google (straight-line distance), but search won't.

---

## 8. Not built yet / known gaps

| Item | Note |
|---|---|
| Masked calling | "Call sender" (parcels) uses the sender's real number. Masking needs a paid calling provider. |
| Money for "receiver didn't pay" | Ops settle these manually (note on the ride). The pilot isn't charged commission on them. |
| KYC files storage check | Make sure the file storage (R2) bucket's public access doesn't expose the `kyc/` folder |
| UPI / online payment | Cash only today. The ride model accepts UPI, but there is no payment gateway. |
| Waiting charge | Field exists in fare rules but isn't applied to bookings (see section 5) |
| Call rider / call pilot | Needs number masking, so nobody sees real phone numbers |
| Live updates over sockets | Apps and admin poll (2–5 s). Fine for launch; switch when traffic grows. |
| Running more than one backend server | Live pilot positions, caches and limits are held in one server's memory. Move them to Redis before scaling out. |
| iOS builds | Need a Mac. The Maps wiring is in place but untested on iPhone. |
| Telugu strings | 48 new strings need a native speaker's review |
| On-device check | Maps, pins, Navigate and the admin Live map still need a run on a real phone and browser |
