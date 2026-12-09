# Capital allocation validation

## Scope

The validation covers pure arithmetic, builder settings and staged MQL5
execution guards. It does not submit an order and does not access the connected
terminal.

## Checks

- Current equity directly determines the 10% trading-capital and margin caps.
- `ACCOUNT_MARGIN` and `ACCOUNT_MARGIN_INITIAL` are added once as distinct
  broker components. Existing per-order calculated margin is diagnostic only.
- Unresolved request reservation is added once until a broker order/history
  result reconciles it.
- `OrderCalcMargin` and `OrderCheck` projected margin are compared
  conservatively; they are alternative views, not additive liabilities.
- Down-rounded volume must satisfy symbol risk, the 0.50% aggregate stop-risk
  cap, the 10% margin ceiling, and broker free margin.
- Invalid or zero broker margin calculations, stale specifications, absent
  quotes, insufficient minimum-lot risk capacity, and over-allocation reject.
- A fall in equity blocks new entries when current usage exceeds the new cap;
  the policy never liquidates protected positions just to reduce margin.
- Python fixtures cover changing equity; current/open/pending/unresolved margin;
  OrderCheck projection; minimum lot; FX/metals; risk-versus-margin rejection;
  and fail-closed invalid broker calculations.
- Native Strategy Tester fixtures cover the staged admission helper and
  concurrent account-lock path. Native compilation evidence is recorded in the
  build report; no fixture calls a live broker request.

## Account-size matrix

The pure test suite checks all six required equity values. Risk capacity can
still be below the broker minimum volume, especially for metals or wide
structural stops. In that case the correct result is a rejection; the risk
budget is not raised. Broker-specific feasibility remains conditional on a
fresh connected demo quote and `OrderCalcProfit`, `OrderCalcMargin`, and
`OrderCheck`.

## Limitations

The matrix is deterministic software evidence using controlled inputs. It
cannot verify current Headway equity, leverage, free margin, contract metadata,
or live execution. These remain activation-time preconditions. The candidate
remains hard-disarmed and unattached.
