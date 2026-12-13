# Coupons (Growth → Coupons)

Plain-language summary of how coupons work end to end. Technical detail: `API_CONTRACT.md` (Coupons), `CONFIG_KEYS.md` (default coupons), `DECISIONS.md` (Coupons).

## For riders
- Coupons only appear when the **Coupons section** is ON in the admin panel. When it is OFF nothing can be applied, even active coupons.
- A rider can pick a public offer or type a code. The server re-checks everything when the ride is booked.
- Two recurring offers exist (once an admin turns them on): **SHAKTHI50**, 50% off Prila Shakthi rides every Wednesday (up to ₹50, twice a day), and **STUDENT10**, 10% off every ride for verified students (up to ₹25, four times a day). "Wednesday" always means Wednesday in India (IST).
- Only one discount per ride: a coupon cannot be added to a ride that already has a student offer.

## For pilots
- Pilots are paid on the full fare before the discount. Prila absorbs the discount. Cash dues shrink by the discount; if the discount is bigger than Prila's cut, Prila credits the difference to the pilot's wallet.

## For ops (admin panel)
- **Top bar:** Coupons section ON/OFF and Create coupon.
- **Default recurring coupons:** the two cards. Turn on/off, Edit limits (max discount, min fare, daily cap, total uses), see redemptions and discount burn.
- **Custom coupons:** every coupon you create stays in the list for good, filtered by All / Active / Scheduled / Expired-Inactive.
- A coupon whose end date has passed is treated as expired automatically; it is never deleted.
- **Turning a coupon back on** (paused, expired, exhausted or a default) opens a confirmation: shows why it was off, asks for a new end date if it expired (pre-filled +7 days) and optionally a new total-uses limit if it ran out, and needs the word CONFIRM typed.

## Usage accounting
A use is taken when the ride is booked, becomes final when the ride completes, and is given back when no pilot is found or the ride is cancelled before pickup (including the automatic sweeper).

## Customer app (how riders use coupons)
- **Master switch:** the app reads `couponsEnabled` from `/app/bootstrap` (top level, or inside `customerOffers`). Off = no coupon UI in Wallet, Confirm Ride or Home. The old `flags['coupons']` no longer controls anything in the app.
- **Confirm Ride:** the "Apply coupon" entry sits next to the payment method. Offers come from `GET /coupons/available`; a typed code or a tapped offer goes through `POST /coupons/validate`. The applied coupon shows as a removable pill (`CODE · -₹30 ×`) with the original fare struck through and the server's final fare. On Book the app sends `couponCode` on `POST /rides`; the server checks it again and reserves it.
- **Estimates carry no coupon:** `/rides/estimate` is only a base quote. The app never sends `couponCode` to it, so the older CouponRule path cannot reject a new coupon.
- **Re-checks:** when the service, Prila Shakthi choice, payment method or the quote's fare changes, the coupon is validated again. If the server no longer accepts it, it is removed and a short reason is shown.
- **No stacking:** if the quote already has a discount (Student Free Ride / automatic offer) the entry is disabled.
- **Wallet:** Promotions lists the same available coupons; tapping one (or typing a code) saves it for the next booking. It is validated once when the next quote is ready.
- **Home:** flat cards for offers available today (e.g. the two defaults), using the admin's titles.
- **Errors:** every `COUPON_*` code has an English and Telugu message in the app. Nothing is calculated in the app: amounts are the server's `discountPaise` / `finalFarePaise`.
- **Payment method:** rides are always recorded as `cash` for now (the UPI choice in Wallet is display-only), so coupons are checked as `cash`.
