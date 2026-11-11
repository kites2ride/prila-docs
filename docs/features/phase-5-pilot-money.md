# Phase 5 — Pilot money and quality

**Status:** complete

## What it does
After each completed paid ride, the server writes **append-only ledger** entries and updates the pilot **wallet**:
- Cash rides: pilot keeps cash; **platform commission → dues**
- Online/UPI: net credited to withdrawable balance
- Commission from `CommissionRule` (%, fixed, or subscription = 0 per-ride cut); value for % is basis points (1500 = 15%)
- Earnings API: today / week / month + chart + transactions (IST day bounds)
- Wallet: withdrawable balance, dues, payout request
- Admin: Pilots list (wallet/dues/suspend/unsuspend/settle), Payouts approve/pay/reject
- My Review: average + list from rider ratings (`refreshPilotRating` on rate)
- Quality gate: `pilot_quality.minRatingToGoOnline` blocks going online when rating too low (and ≥5 ratings)
- Suspended pilots forced offline via LocationStore

## Pilot app
- Home: today's net + trips from `/pilot/earnings?range=today`
- Earnings tab: range selector, chart, transactions
- Reviews tab: avg + list
- Wallet: balance, dues, request payout, history

## Admin
- Config editor: `pilot_quality`
- Nav **Pilots**: list, wallet panel, suspend / unsuspend, settle dues
- Nav **Payouts**: filter + approve / pay / reject

## Config
- `pilot_quality` singleton
- Incentive rule seed `DAY10` (disabled) — credits wallet after N trips/day when enabled
