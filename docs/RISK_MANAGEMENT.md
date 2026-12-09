# Risk Management

The approved configuration is specific to the forward-demo experiment. It is not trading advice or an instruction to activate.

- Dynamic capital budget: 10% of current account equity.
- Aggregate margin limit: 10% of current equity, independently enforced.
- Maximum initial stop risk: EURUSD/GBPUSD/USDJPY 0.10% each; XAUUSD/XAGUSD 0.40% each.
- Aggregate open stop risk: 0.50% of current equity.
- Broker-day loss stop: 1%; persistent peak-equity drawdown stop: 5%; run-wide consecutive-loss stop: three.
- One position or pending order per symbol; three across the experiment account.
- Mandatory broker-side stop-loss and take-profit. Position sizes round down to broker volume increments. Metals are rejected if minimum volume exceeds any stop-risk, aggregate-risk or margin capacity.

Margin accounting counts broker open-position and pending-order margins once, then unresolved durable reservations and the proposal. `OrderCalcProfit`, `OrderCalcMargin` and `OrderCheck` support preflight; they do not guarantee broker acceptance. Existing protected positions are not automatically liquidated solely because equity falls. The complete rule is in [the approved capital policy](../checks/forward_demo/CAPITAL_ALLOCATION_POLICY.md).
