# TRB1 Architecture

## System layers

```mermaid
flowchart TD
  T[MT5 ticks and closed bars] --> M[Market context and structure]
  M --> S[21 independent ORB / SMC / ICT detectors]
  S --> Q[Qualification, fresh-setup identity and arbitration]
  Q --> R[Shared risk and portfolio admission]
  R --> E[Broker execution with mandatory SL / TP]
  E --> X[Durable exit intent and position reconciliation]
  X --> J[Run journal and outcome ledger]
  J --> C[Collector, daily reports and dashboard]
  K[Fail-closed calendar and supervisor leases] --> R
  H[Dynamic equity and margin budget] --> R
```

## Source boundaries

- Frozen engine: `src/mql5/experts/ORB_EA.mq5` plus strategy, market, execution, risk, management, telemetry, common and utility modules. Root-level filenames remain thin include shims for historical Git paths, native fixtures and supported compile commands.
- Forward adapter: `experiments/forward_demo/` adds run identity, leases, durable risk/calendar state, reporting metadata and the separately registered V4.2 independent route. It is not a strategy promotion.
- Shadow research: the original build and historical studies under `checks/` are preserved. They do not submit orders.
- Operational monitoring: `monitoring/` checks account/run identity, leases, calendar evidence and risk state; it collects only attributable experiment deals and emits reports.

## Entry and exit path

Each eligible newly closed M5 candle drives independent detector evaluation. The fresh-setup journal prevents consumed signals from being resubmitted. A candidate then passes time/session, spread, stop/target geometry, broker specifications, stop-risk, aggregate exposure, margin/free-margin, duplicate and account guards. Execution uses broker-side SL/TP and broker-supported DAY expiration. Existing exits and durable exit-intent reconciliation manage owned exposure. See [Strategy Reference](STRATEGY_REFERENCE.md) and [Risk Management](RISK_MANAGEMENT.md).

## Operational boundaries

The account-bound forward copy is demo-only and exact-account-bound. The default build is disarmed. Main branch and frozen baselines are separate. Runtime approvals, credentials, terminal state and reports stay outside Git. No build or CI job connects to a trading account.
