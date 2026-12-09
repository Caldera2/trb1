# Forward-demo metals risk amendment and calendar gate

**Date:** 9 December 2026
**Branch:** `codex/trb1-v42-forward-demo`
**Preparation base:** c62a6c9
**Strategy baseline:** `5852791`
**Status:** Metals-only risk increase approved and implemented in a compiled, hard-disarmed candidate; 76 regression tests pass. Calendar procedure is proposed for operator approval. No orders are authorized or submitted.

## Scope

The user-approved amendment changes only the per-trade ceiling for XAUUSD and XAGUSD in the separate forward-demo experiment. EURUSD, GBPUSD, and USDJPY remain at 0.10%. Gold and silver are capped at 0.40% each. The shared portfolio ceiling remains 0.50%; therefore even one 0.40% metal position leaves no more than 0.10% for other open and reserved exposure. Daily loss stays 1%, peak-equity drawdown stays 5%, and the run-wide stop remains three consecutive losses. The experiment still permits at most one position or pending order per symbol and three across the portfolio, requires broker-side SL and TP, uses broker-supported DAY expiry, and rejects live accounts.

All 21 detectors, all five instruments, independent strategy qualification, continuous M5 scanning, `InpMaxTrades=0`, the empty Restricted allowlist, and the existing V4.2 FVG/OTE/BPR/Silver Bullet routing treatment remain as approved. The frozen strategy source, original Shadow build, published research, main branch, and replacement holdout are unchanged. This amendment introduces no strategy rule or exit change.

## Costed risk definition

The execution copy and supervisor reserve risk using the same assumptions:

- Maximum adverse entry deviation: 20 broker points.
- Added stop-side spread reserve: the greater of current full bid/ask spread and the existing per-symbol maximum spread (EURUSD/GBPUSD/USDJPY 40 points, XAUUSD 85 points, XAGUSD 45 points).
- Round-trip commission reserve: USD 3.00 per lot, applied even when the account's actual commission is lower.
- Account currency must be USD. Missing price, contract, conversion, margin, or cost data blocks sizing or fails the supervisor closed.

Sizing uses `OrderCalcProfit` at the adverse entry and stop-side cost reserve, then adds the round-trip commission. It floors to broker volume steps. If the minimum lot exceeds the instrument cap, it rejects the signal. Portfolio reservations include the same buffers for positions, pending orders, and the proposed order. Stops are never tightened to create eligibility. Realized spread, slippage, commission, swap, and fees remain recorded separately; the reserve is a pre-trade safety estimate and is not subtracted again from realized P&L.

## Fresh local preflight

Read-only checks on 9 December 2026 confirmed the existing Headway-Demo account connected and flat, with USD currency, equity and free margin of $1,108.11. The refreshed account preflight was captured at 15:59 UTC and the metals `OrderCalcProfit`/`OrderCalcMargin`/`OrderCheck` diagnostic at 16:02 UTC. No trade request was submitted. The local environment remains isolated: no attached chart EAs, all four inventoried scheduled tasks disabled, zero worker processes running, zero open positions, and zero pending orders. The user confirmed there is no VPS, remote terminal, or external service on this account. The previous run-long suspension and verified backups remain in effect. No maintenance suspension or restoration was repeated for this amendment.

| Instrument | Cap | Cash ceiling at $1,108.11 equity | Minimum volume / step | Contract size | Loss tick value per lot | Observed spread / reserved spread | Max structural stop ticks after cost reserves* |
|---|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | 0.10% | $1.10811 | 0.01 / 0.01 | 100,000 | $1.00 | 8 / 40 | 47 |
| GBPUSD | 0.10% | $1.10811 | 0.01 / 0.01 | 100,000 | $1.00 | 8 / 40 | 47 |
| USDJPY | 0.10% | $1.10811 | 0.01 / 0.01 | 100,000 | $0.6206 | 10 / 40 | 113 |
| XAUUSD | 0.40% | $4.43244 | 0.01 / 0.01 | 100 | $1.00 | 36 / 85 | 335 |
| XAGUSD | 0.40% | $4.43244 | 0.01 / 0.01 | 5,000 | $5.00 | 12 / 45 | 23 |

Shared ceilings are $5.54055 portfolio risk, $11.08110 daily loss, and $55.40550 peak-equity drawdown. Each instrument reports DAY expiry and limit-order support in the current specification snapshot. The supervisor's cash-risk table and instrument-specific caps are in the private preflight artifact; this committed report omits the account login and terminal data path.

\*The stop-tick headroom deducts the USD 3.00/lot round-trip commission, 20-point deviation and the larger of observed/configured spread at minimum volume. It is a mathematical bound, not a strategy stop or evidence of an eligible signal.

### Read-only metal minimum-geometry check

At the fresh quote, a minimum-volume diagnostic used the broker's reported stop/freeze distance, current bid/ask, the cost reserves above, and `OrderCalcProfit`, `OrderCalcMargin`, and `OrderCheck`. The synthetic protected requests returned `OrderCheck=Done` on both sides:

| Instrument | Minimum-lot risk in lower-bound geometry | 0.40% cap | Required margin | Result |
|---|---:|---:|---:|---|
| XAUUSD | $1.45 | $4.43244 | $3.79 | Minimum-volume lower bound passes |
| XAGUSD | $3.93 | $4.43244 | $2.30 | Minimum-volume lower bound passes; $0.50 headroom |

This only establishes that the minimum broker-distance diagnostic can fit the new cap at that snapshot. No actual strategy signal or structural stop was present. An actual metal order remains eligible only when its own unmodified structural stop, costs, spread, margin, aggregate risk, and broker checks pass. No metal order was sent.

## Clock and dated calendar evidence

Windows reported successful NTP synchronization to `time.windows.com`; its synchronization status showed approximately eight seconds of root dispersion. The system UTC clock and fresh Headway quote timestamps on the five symbols indicated a current server offset of **UTC+2 (120 minutes)**. This is a read-only observed offset for 9 December 2026, not a guarantee of a future offset.

The account's weekly symbol sessions had been read from MT5 on 9 December in broker time. Headway's 2025 dated notices document a change from GMT+2 to GMT+3 after 30 March 2025 and a return from GMT+3 to GMT+2 on 26 October 2025. They do not verify a 2027 Headway transition date. Headway's general material describes GMT+2/GMT+3 as common, but is not a 2027 account-specific schedule. The UK government's 2027 clock-change dates are 28 March and 31 October; those dates do not establish the Headway server transition.

As of 9 December, the official Headway company-news index shows its latest dated trading-hours bulletin as the 19 November notice for 20–27 November 2026. Searches found no dated Headway holiday/early-close schedule covering the proposed 2026–27 run and no Headway-specific 2027 DST notice. Thus the 10 December 2026–19 April 2027 schedule and assumed +3 transition from 28 March remain **provisional**. Do not describe assumed Christmas/New Year, Good Friday, or other closures as Headway-confirmed dates.

Sources: [Headway's current company-news index](https://hw.online/company-news/company/), [Headway's dated March 2026 DST notice](https://hw.online/company-news/trading-hours-revised-daylight-saving-time/), [Headway's 20–27 November 2026 schedule](https://hw.online/company-news/trading-hours-revised-november-20-27/), [Headway's general MT5 session/server-time guide](https://hw.online/faq/metatrader-5-trading-hours-guide-market-sessions-server-time/), [UK 2027 clock-change dates](https://www.gov.uk/when-do-the-clocks-change).

## Calendar procedure proposed for approval

This procedure keeps the fixed 90 eligible trading-day objective and does not guess future broker dates:

1. Before activation, obtain Headway's dated holiday and early-close notices and written confirmation of the 2027 server-time transition for this MT5 server. Cross-check the current quote/trade sessions for all five symbols in MT5.
2. Build exactly 90 ascending broker dates from the confirmed sessions. A date counts only if at least one supported instrument has a broker-open strategy window. If all five are closed, or a confirmed early close removes every eligible strategy window, carry that day number forward to the next eligible broker date. Recalculate the UTC end and day-30/day-60 reviews from the confirmed list.
3. Pin each broker date and its expected UTC offset in the private approval record and exact-build manifest. Build and hash the account-bound copy against that mapping. The experiment stays disarmed until a separate final activation approval names those exact dates, offsets, hashes, and risk settings.
4. Before the first eligible window on each pinned date, compare synchronized UTC with fresh Headway server timestamps and require the offset to match the private date map within 90 seconds. Check the broker's quote/trade session and any new official notice. An unrecognized offset, an unknown closure or early close, unavailable current session information, stale quote, or abnormal spread prevents new entries for the affected period. Existing protected positions retain broker SL/TP and normal safety management.
5. Do not edit dates, offsets, or costs inside a run. If Headway later changes its calendar or the account offset differs, stop new entries, preserve the current risk/STOP state, reconcile existing exposure, obtain the updated official notice, then issue a newly dated run record and build hashes before any restart. Do not reset a latched daily, consecutive-loss, drawdown, or emergency stop.

**Operator decision required:** approve or amend this proposed calendar procedure before final activation. The current candidate does not claim a final 90-date schedule or verified 2027 Headway DST/holiday calendar.

## Current validation and activation state

The account-bound candidate remains in ignored local `.validation` with `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, and `InpV3AllowDemo=false`. The installed EA was not replaced or attached. The synthetic dashboard preview was regenerated and remains labeled synthetic. No order has been submitted. The exact source, binary, manifest and preset hashes, compilation result, refreshed read-only evidence, and regression results are summarized in [RISK_AMENDMENT_CANDIDATE.json](RISK_AMENDMENT_CANDIDATE.json) and [STATUS.md](STATUS.md).

The original 1 December 2026–31 May 2027 interval remains retired as untouched evidence for the affected historical comparisons. The replacement 1 March–31 August 2028 holdout remains sealed. Starting this visible exploratory demo run does not expose those outcomes. Preserve all prior records and do not route results into the historical promotion study.
