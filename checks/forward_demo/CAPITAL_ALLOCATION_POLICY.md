# Dynamic capital allocation policy

**Version:** TRB1 forward-demo capital policy 1.0  
**Applies to:** the separate, account-bound Headway-Demo experiment only  
**Frozen strategy source:** `5852791155e9cce8bacf000d6c4400b8589b5fe5`

## Allocation and independent limits

`TradingCapital = current account equity × 10%`. The amount is a software
budget; it is not a segregated broker balance. The maximum total margin usage
is independently limited to 10% of current equity. FX per-position stop risk
is capped at 0.10% of current equity; XAUUSD and XAGUSD at 0.40%; total
cost-buffered open stop risk at 0.50%. A trade must pass the stop-risk and
margin tests independently. Daily loss remains 1%, peak-equity drawdown 5%,
and the run-wide loss streak stop three.

Every equity and floating P/L update changes these budgets. If existing
exposure exceeds a reduced budget, new exposure is rejected and the condition
is journaled. Existing protected positions remain under their normal broker-SL,
broker-TP and management rules; this allocation policy does not liquidate
them.

## Margin accounting

At synchronized admission, under the existing account-wide execution lock:

1. Read positive current USD equity and broker free margin.
2. Read `ACCOUNT_MARGIN` (open positions) and
   `ACCOUNT_MARGIN_INITIAL` (all pending-order margin reservations). Their
   sum is the broker-reported base; visible existing orders are not added again.
3. Add only a durable unresolved local request reservation. It is written before
   submission and cleared on definitive rejection or broker reconciliation.
4. Calculate proposed margin with `OrderCalcMargin`.
5. Build the exact market or DAY-pending request with mandatory SL/TP and check
   it with `OrderCheck`. Infer the broker projection from returned equity minus
   returned free margin; compare that view with the calculated base plus
   proposed margin and use the larger projection. Do not add the two projections.
6. Require the projected usage to be no greater than 10% of current equity and
   the proposal to fit broker free margin after any unresolved reservation.

An accepted request clears its local reservation only after broker acceptance
or reconciliation. An uncertain request retains its reservation and blocks
further submissions. A crash between broker acceptance and local clearing can
temporarily overstate usage; that fails safe until exact order/history
reconciliation.

## Sizing and costs

Sizing uses broker `OrderCalcProfit` at structural SL geometry, current
contract/tick metadata, minimum/step/maximum volume, spread, configured adverse
deviation, the existing conservative spread reserve, and USD 3/lot round-trip
commission reserve. The existing 20-point adverse-deviation reserve remains.
Volume is floored to the broker step. Minimum volume above the individual or
aggregate risk budget, broker margin limit, or free margin is rejected with a
diagnostic. Stops are never tightened to make a trade affordable.

`OrderCheck` is not a replacement for final broker execution. It is a
pre-submission check and can still be followed by a broker rejection or a
changed quote.

## Approved inputs

The machine-readable source of truth is
[`CAPITAL_RISK_CONFIG.json`](CAPITAL_RISK_CONFIG.json). The exact EA inputs,
presets, manifest and approval must match it. The operating mode remains
Headway-Demo only; the build rejects live accounts, non-USD accounts and
unmatched account identity.

## Representative account-size checks

The pure sizing suite evaluates $100, $500, $1,000, $5,000, $10,000 and
$100,000 equity arithmetic. These are software fixtures, not broker quotes or
claims that minimum lots are executable. Native costs, margin, stop distance,
and eligibility are still obtained from current MT5 broker calculations at
runtime.

## Sources

- [MQL5 account properties](https://www.mql5.com/en/docs/constants/environment_state/accountinformation)
- [MQL5 OrderCalcMargin](https://www.mql5.com/en/docs/trading/ordercalcmargin)
- [MQL5 OrderCheck](https://www.mql5.com/en/docs/trading/ordercheck)
- [MqlTradeCheckResult](https://www.mql5.com/en/docs/constants/structures/mqltradecheckresult)
