# Forward Experiment Readiness Status

**As of 9 December 2026 (Africa/Lagos).** The dated holdout amendment is approved. The experiment package is prepared and disarmed. No forward profitability result exists; the project remains research-only until separate final activation approval.

## Verified

- Strategy source remains frozen at `5852791`; engineering baseline `036fc6c` and documentation baseline `2bb9300` are unchanged. Main and origin/main remain at `337f6c4`; this work stays on `codex/trb1-v42-forward-demo`.
- All 21 detectors remain in the frozen Shadow system. A separate experimental copy has all 21 independently Active, all five instruments, empty Restricted allowlist, and no mandatory strategy agreement.
- All experimental presets and the exact-settings builder use `InpMaxTrades=0`, fresh setup identity, one position/pending per symbol, and at most three across the portfolio. The V4.2 four-model routing treatment is named in the manifest.
- The final review build compiled with 0 errors and 0 warnings. It embeds no real account identity, `InpForwardEnabled=false`, and no approval binding; no order can be submitted from that review package.
- A persistent supervisor `risk_state.json` now stores run/account-bound high-water equity and drawdown, closed-position loss streak, and permanent halt flags. Missing/corrupt/mismatched state fails closed. The supervisor latches STOP at 5% drawdown or three consecutive run-wide net losses and withdraws the entry lease; the EA cancels only its own pending orders when connected, and existing protected positions continue their management.
- Causal warm-up now accepts previously completed bars and rejects insufficient history. Signal evaluation uses closed-bar context; no future data are read.
- Pending limits require Headway DAY-expiration support and use `ORDER_TIME_DAY`; internal candidate expiry remains earlier. The latest account snapshot showed mode `15` for all five symbols (includes DAY + limit); prior demo evidence records a DAY pending order accepted.
- Latest read-only snapshot at 08:47 UTC: demo Headway-Demo USD hedging account, equity/free margin $1,108.11, zero positions/orders at that instant. Read-only symbol specs and risk headroom are recorded in [the approval packet](APPROVAL_PACKET.md).
- Native tester fixture: 17/17 cadence/duplicate/multi-symbol/portfolio/cleanup assertions; 100% real ticks. Full unittest discovery: 67 passed. The latest focused cadence/plan pytest count is recorded in the final package manifest.
- The approved amendment retires the affected original 1 Dec 2026–31 May 2027 holdout as independent evidence and seals the 1 Mar–31 Aug 2028 replacement. No replacement-period outcomes were accessed.

## Conditional or blocked

- **No account isolation:** three existing chart EAs, four enabled scheduled tasks, and four active local order-capable worker processes remain. The account appeared flat at one snapshot but had shown a position on an earlier poll. No complete backup or remote/VPS/manual exclusivity proof exists. Existing bots, tasks, charts and settings were not changed.
- A provisional 90-weekday candidate schedule is 10 Dec 2026–19 Apr 2027, excluding expected full closures on 25 Dec, 1 Jan, and 26 Mar. Descriptive review dates are 22 Jan (day 30) and 5 Mar (day 60). It is not activation-ready; the exact Headway 2026–27 symbol sessions/holidays and offsets must be refreshed, and the full calendar regenerated if the start is missed.
- Account-bound binary and presets have not been produced; those require a private exact plan after isolation, final approval, and fresh account/spec/risk checks. All prepared hashes are in [the final approval packet](APPROVAL_PACKET.md) and `.validation/forward-immediate-final-20261209/manifest.json` (local ignored build directory).
- Current metals figures are only headroom estimates. No current quote-level cost/margin/stop eligibility was tested; minimum volume must pass `OrderCalcProfit`, `OrderCalcMargin`, and `OrderCheck` at final enrollment.

## Unproven

- No strategy profitability, expectancy, or stable edge has been demonstrated in this forward experiment.
- Native sequential fills are controlled Strategy Tester executions, not Headway demo evidence and not proof that a detector will generate signals at any particular frequency.
- Supervisor restart and risk-state persistence are validated by controlled Python fixtures; actual account restart/outage remains untested and is not required or permitted before the activation gate.
- The 30/60/90-day reviews are descriptive screens, not promotion criteria. No unqualified detector is enabled on a live account.

## Decision

**NO-GO for activation on the current shared account.** The engineering package can be reviewed, but first establish the approved run-long isolation conditions, complete and verify the backup, confirm stable flatness and exclusive use, refresh the exact Headway calendar/specifications, generate the account-bound build, and obtain separate final activation approval. No order has been placed; no existing bots were suspended; live trading remains disabled.
