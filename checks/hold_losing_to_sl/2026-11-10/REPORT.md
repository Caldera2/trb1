# Losing positions held to their broker stops — applied 10 November 2026

ORB_EA **1.01** is installed and running on EURUSD, GBPUSD and USDJPY. Native input exports independently confirm `InpHoldLosingToSL=true` on each chart. The three initialization lines confirm the option is active. All **228 comparisons of existing runtime inputs** match the before snapshots: 5% equity risk, the same filters, and magics 26021201/26021202/26021203.

## Resulting behavior

- A protected losing position is kept open through the daily equity halt, consecutive-loss halt, an unknown persisted halt, the session time exit, or a recovery close. The broker SL and TP are retained. Loss means either the executable bid/ask is below break-even for that direction, or floating profit plus swap is negative.
- The daily loss rule still persists its halt and blocks **new entries**. It no longer acts as a 2% ceiling on an open losing position. A trade can continue toward its planned 5% SL risk.
- Holding does not return early from the normal manager: break-even and stop improvement continue when original risk is available. A missing/invalid quote defers a protected market close.
- A deferred time/risk exit can execute once the position is non-losing. A held position can therefore remain open overnight or across a broker-day reset. This is a changed exit policy, not a change to signal selection or initial stops/targets.
- A position **without a broker SL** is still closed for safety. A held position whose original risk cannot be recovered keeps its existing broker protection but cannot receive risk-dependent management until recovery succeeds.
- Each close retry rechecks the condition. The check uses the quote before sending; slippage between that check and a market fill can still produce a negative realized fill. Broker SL execution, gaps and broker stop-out are outside this EA decision.

## Verification

Production and test compilation: **0 errors, 0 warnings**. The test script includes the actual EA source and intercepts all execution requests, including the Trade library. It never calls native OrderSend or initializes the production event loop. **32 checks passed, zero failures, zero native trade requests.**

Checks cover BUY and SELL, daily/streak/unknown halts, session and recovery exits, missing SL, winning and break-even control closes, saved-halt restoration, entry blocking, absent/crossed quotes, negative swap, a requote changing the position into a loser, continued BE management while held, and another magic remaining untouched. [Exact test results](unit_test_lines.txt), [test source](../../../tests/ORB_Hold_Losing_Test.mq5).

The final read-only native account audit shows demo account 5636781 connected, balance/equity **$972.91**, **0 positions and 0 orders**. All three original baselines remain **$992.28** with today's halt and daily-loss cause still persisted. No halt was reset and no replacement trade was opened. Three ORB instances and the unchanged USDCAD equity logger remain attached. Terminal PID stayed **24016** throughout deployment. [Audit](runtime_after.txt), [initializations](initialization_lines.txt).

## Build and settings

Installed EA SHA-256: `cd642bc3702fd62c1a7585736c19a7896aab8fed511c10b6bdc723509068f506`.

The installed and workspace source/binary pairs match. Both shared includes and the equity logger retain their original hashes. The old frozen `4df0ad17...` build is preserved under `before/`; it is superseded for these runtime charts by this user-requested exit-policy change. Its historical 137-trade regression is **not** claimed for version 1.01, and no full historical rerun was performed for this change.

[Machine-readable build manifest](build_manifest.json), [complete source diff](source.diff), [verification script](verify.py).

Before and after UTF-16 native presets are saved separately for each symbol. Use the `*_after_reloaded.set` files for this new configuration; the original demo-package presets remain historical evidence. Disabling `InpHoldLosingToSL` restores the old immediate close decisions. Full rollback source/binary and pre-change runtime inputs are preserved here; rollback was not performed.

The Python MetaTrader5 read-only API was blocked by Windows Application Control, so deployment verification used native MT5 scripts and native Inputs exports. No Windows policy was changed.
