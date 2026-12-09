# TRB1 V4.2 Forward Demo Enrollment Review

> **Superseded current-state snapshot.** This review was recorded at 10:11:32 UTC, before the user confirmed laptop-only account use and before the authorized local isolation maintenance. Its statement that bots remained running is historical. Current verified isolation and activation blockers are in [the final enrollment readiness report](FINAL_ENROLLMENT_READINESS_20261209.md).

**Review timestamp:** 9 December 2026, 10:11:32 UTC
**Result:** Package prepared; activation is **NO-GO** pending run-long account isolation and a verified broker calendar.

## Decision

The exact Headway-Demo-bound candidate and five instrument presets were generated and compiled in a private, ignored build directory. The candidate is deliberately hard-disarmed: `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, and `InpV3AllowDemo=false`. It was not installed or attached to MT5. No order was submitted, no existing position or order was changed, and the frozen strategy source was not modified.

The user was unsure whether another terminal, VPS or other trading session is connected and asked that local bots keep running. Therefore account exclusivity is not established. Existing bots and scheduled tasks remain active, so the approved isolation condition is unmet. The final account snapshot was flat, but that state can change while those bots run. Do not arm this build or attach it to a chart until run-long isolation, a fresh flat-account check, the exact broker calendar and separate final activation approval are complete.

## Account and isolation evidence

The read-only inventory at 10:11:32 UTC verified the existing connected Headway-Demo account is a demo account with algorithmic trading enabled. It showed equity and free margin of $1,108.11, zero open positions, zero pending orders and 54 charts. Three M5 charts had `ORB_EA` attachments: EURUSD, GBPUSD and USDJPY.

The local process census found four enabled scheduled tasks: the scanner and execution-consumer tasks were Running; the demo bot and natural-outcome waiter tasks were Ready. Four worker processes were present: two scanner workers and two execution-consumer processes that can submit orders. This fresh, role-matched census resolves the local worker count for this review; earlier totals of seven and five were not comparable inventories. It cannot establish whether a remote terminal, VPS or mobile session exists.

The local bots were deliberately left running. No task was disabled, no chart or EA was changed, no process was stopped, and no position was closed or pending order cancelled.

A private verified backup is stored under `%LOCALAPPDATA%\TRB1\demo-maintenance\TR58638f\backup\comprehensive-verified`. It contains 938 indexed files totaling 110,829,162 bytes; all 938 SHA-256 checks matched, with no missing or mismatched files. Five active process lock files were recorded as transient and omitted; they must not be restored as durable state. The backup manifest records that no suspension occurred and no positions or orders were touched.

## Candidate configuration

The candidate preserves the requested experiment scope:

- All 21 existing detectors are independently Active in this experimental copy; a single strategy can qualify a trade. The original Shadow build remains unchanged, and the Restricted allowlist is empty.
- Symbols: EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD. Each preset has a dedicated run magic number.
- Continuous evaluation on eligible newly closed M5 candles, `InpMaxTrades=0`, at most one position or pending order per symbol and three total.
- V4.2 independent routing remains enabled for FVG, OTE, BPR and Silver Bullet; the other models retain their registered opening-range routing.
- Pending orders request broker-supported `ORDER_TIME_DAY` expiration.
- Maximum initial risk 0.10%, aggregate open risk 0.50%, daily loss 1%, persistent peak-equity drawdown stop 5%, and three consecutive losses. Broker-side SL and TP remain mandatory. Metals are skipped whenever the minimum executable size or actual structural stop fails these limits.
- No martingale, uncontrolled averaging, forced entries, live-account execution or automatic halt reset.

With the observed $1,108.11 equity, the account-currency ceilings were $1.10811 per trade, $5.54055 aggregate open risk, $11.08110 daily loss and $55.40550 peak-to-trough run drawdown. These are caps; current spread, margin, stop geometry, exposure and broker checks still apply to every proposed trade.

## Read-only quote and eligibility check

The quote check at 10:02:20 UTC used `OrderCalcProfit`, `OrderCalcMargin` and `OrderCheck` only. `OrderSend` was not called. Minimum volume and step were 0.01 lots for every instrument; broker-reported minimum stop distance was zero and DAY expiration was supported. The sample stop geometry below is diagnostic, not a strategy stop or an authorization to trade. Commission, swap and real slippage are excluded; fresh checks are required at enrollment and per signal.

| Symbol | Min lot / step | Contract size | Tick loss value per lot | Spread | Spread cost at 0.01 lot | Sample loss at 0.01 lot | Margin | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| EURUSD | 0.01 / 0.01 | 100,000 | $1.00 | 7 points | $0.07 | $0.28 | $1.09 | Both diagnostic OrderChecks passed |
| GBPUSD | 0.01 / 0.01 | 100,000 | $1.00 | 8 points | $0.08 | $0.29 | $1.30 | Both diagnostic OrderChecks passed |
| USDJPY | 0.01 / 0.01 | 100,000 | $0.62027 | 10 points | $0.06 | $0.19 | $1.00 | Both diagnostic OrderChecks passed |
| XAUUSD | 0.01 / 0.01 | 100 | $1.00 | 36 points | $0.36 | $0.57 | $3.78 | Diagnostic near-floor checks passed; actual strategy stop geometry remains unverified |
| XAGUSD | 0.01 / 0.01 | 5,000 | $5.00 | 16 points | $0.80 | $1.85 | $2.26 | Ineligible at the sampled stop: $1.85 exceeds the $1.10811 cap; buy check also returned Invalid stops |

Silver's sampled spread alone consumed about 72% of the per-trade risk budget. The sell diagnostic passed broker OrderCheck but still exceeded the risk ceiling, so no silver trade is eligible under that geometry. Gold is not qualified by its near-floor diagnostic: each actual setup must pass risk, spread, margin, stop-distance and OrderCheck with its unchanged structural stop. No gold or silver order was submitted.

## Dates, holdout and broker calendar

The private candidate pins a provisional 90-weekday sequence from **10 December 2026 through 19 April 2027**, with descriptive reviews on **22 January 2027 (day 30)** and **5 March 2027 (day 60)**. Its UTC boundaries are 9 December 2026 22:00 through 19 April 2027 21:00. This assumes the prior +2/+3 broker offset schedule and omits expected full closures on 25 December, 1 January and Good Friday. These dates are provisional, not an approved run calendar.

Headway's published MT5 guide says the terminal's per-symbol Specification is the place to verify quote and trade sessions. The current 2026–27 holiday table for these five instruments was not found in Headway's public announcements. The latest exact holiday table found was for 24–26 December 2025, which cannot verify 2026 dates. Therefore the 90-date schedule and offsets must be regenerated after a fresh five-symbol broker-session check and the relevant 2026–27 holiday announcement. [Headway MT5 session guide](https://hw.online/faq/metatrader-5-trading-hours-guide-market-sessions-server-time/) · [Headway's 2025 Christmas schedule](https://hw.online/company-news/trading-hours-revised-december-24-26/)

The approved amendment preserves the original research records, retires 1 December 2026–31 May 2027 as untouched validation evidence for affected comparisons, and seals 1 March–31 August 2028 as the replacement holdout. No replacement-holdout outcomes were accessed. The forward experiment has not started and has no profitability result.

## Build and validation

The current private build is `.validation/forward-account-bound-disarmed-final-20261209/`. Its public sanitized receipt is [ENROLLMENT_CANDIDATE.json](ENROLLMENT_CANDIDATE.json); its full local manifest contains 22 SHA-256 entries and ten frozen-source pins. The account login, terminal data path and candidate approval digest remain private and are not included in the repository.

MetaEditor compiled the exact account-bound candidate with **0 errors and 0 warnings**. All five presets were verified against the private demo identity and settings; each uses its unique magic, `InpMaxTrades=0`, independently Active detectors, an empty Restricted allowlist and the stated risk limits. The generated engine's constant execution guard rejects order submission even if the preset or a stale lease is changed. The frozen-source regression, Python compilation and full unit suite passed (**70 tests**). A prior native Strategy Tester execution fixture passed 17/17 assertions on real ticks; that is not evidence of Headway forward performance. The existing holdout and frozen strategy source hashes are unchanged.

The reporting scripts are prepared, and a fresh synthetic dashboard was rendered at `.validation/forward-dashboard-final-20261209/index.html` with the synthetic-data notice visible. It includes equity, win rate, profit factor, expectancy, drawdown, strategy/instrument/session cuts, MFE/MAE, slippage, rejected signals and recovery errors. No actual trades have been collected; the live supervisor and daily report job are not running. When authorized, the collector keeps actual broker trades separate from shadow outcomes and reports net P&L with commission, swap, spread and slippage attribution.

## Activation checklist

Activation remains blocked until all of the following are true:

1. Confirm every account access path, including other terminals, VPSs and mobile/desktop sessions. Establish exclusive use for the full experiment; if that cannot be proved, do not use this shared account.
2. Obtain fresh authorization for the required maintenance suspension. Back up and verify the current configuration and recovery state, suspend all conflicting local EAs/tasks/workers, and confirm they cannot restart. The current user instruction was to keep local bots running, so this step has not been performed.
3. Verify the account is still the exact demo account and is flat; verify the five symbols' current contract, cost, margin, stop and expiration settings. Re-run the quote and risk checks immediately before activation.
4. Verify the current Headway symbol sessions, holiday closures and UTC offsets; regenerate the exact 90-date calendar, day-30/day-60 reviews and the account-bound build. Any changed date requires new artifact hashes.
5. Verify the final risk state, lease expiry, emergency STOP, persistent daily-loss and high-water drawdown state, portfolio exposure, duplicate prevention, DAY pending expiry and mandatory broker SL/TP.
6. Review the exact final build and five preset hashes, approve the run ID, date range and risk caps, then provide separate final authorization for demo orders and the approved exploratory outcome scope.
7. Confirm the STOP and restoration procedure. At the end, reconcile all experiment-owned exposure before restoring the backed-up bots. Do not activate live trading.

**Current decision: NO-GO.** The candidate is reviewable but must remain disarmed and unattached. The engineering branch remains separate from `main`; live trading is disabled and the original Shadow configuration is preserved.
