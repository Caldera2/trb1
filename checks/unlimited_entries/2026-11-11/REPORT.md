# Unlimited entries on fresh signals — 11 November 2026

ORB_EA **1.03** is installed on EURUSD, GBPUSD and USDJPY with **`InpMaxTrades=0`**, meaning no fixed entry-count cap per session/day. The implementation applies to any chart symbol; these are the three active demo instances. No crypto instance was attached.

All **231 native input values** were compared before and after. Only `InpMaxTrades` changed, from 1 to zero on each chart. The other **228 values** match: 5% equity risk, daily equity limit disabled, hold-losing-to-SL enabled, original magics 26021201/26021202/26021203, and existing filters and management.

The bot still requires a **fresh valid crossing** and keeps **one position per symbol**. After a position closes, a later crossing on a new signal bar may open another. Closing a position does not replay the old candle. The existing **12:00 server / 11:00 Lagos cutoff**, the three-consecutive-loss halt and broker/margin restrictions still apply. This removes the count quota; it does not force trades or stack simultaneous positions.

## Order uncertainty and restart protection

The former finite count also stopped attempts after an ambiguous broker response. That protection now uses a separate persisted **`U` + session tag** latch. A timeout or accepted-but-unconfirmed result blocks that session independently of its count setting. Later history reconciliation does not silently clear this explicit ambiguity latch.

An older crash can leave a reserved count without a confirmed history entry. The new gate continues blocking that reservation until history reconciles, so switching the old count cap to unlimited cannot discard this protection. Definite rejection releases the reservation, allowing a later fresh signal. Confirmed trade counts and attempted-bar state remain persisted and are not reset by deployment.

## Verification

Compilation: **0 errors, 0 warnings**. **22 checks passed**, zero failures, against the actual EA evaluator, execution-reservation and session functions. All execution calls, including the Trade library, are intercepted by virtual fills. Native demo positions and orders are unchanged by the tests.

The fixture verifies that 1,000 confirmed trades do not exhaust the unlimited count; the actual evaluator opens a sixth trade, avoids stacking and a same-candle repeat, and accepts a seventh after another fresh crossing. It also verifies entry SL/TP, history reconciliation, explicit ambiguity across reconstructed sessions, old crash reservations, definite rejection, cutoff and the consecutive-loss halt. These are virtual fixtures, not demo orders or a profitability backtest.

The read-only before/after snapshots show **$925.51** balance/equity, zero positions and pending orders, connected demo account 5636781, three ORB instances and the USDCAD equity logger. The existing daily halt flags remain zero. Post-deployment snapshot: **08:44:19 Lagos**. The terminal remained PID **24016** and was not restarted.

Installed binary SHA-256: `9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256`.

[Build manifest and input comparison](build_manifest.json), [source diff](source.diff), [test result](unit_result.txt), [actual test source](ORB_Unlimited_Test.mq5), [before snapshot](before_runtime.txt), [after snapshot](after_runtime.txt), [verification script](verify.py).

Exact UTF-16 `*_before.set`, `*_UNLIMITED.set` and independently read `*_after.set` files are saved here. Prior v1.02 source and binary are preserved under `before/`. A positive `InpMaxTrades` restores a finite per-session cap; already-recorded counts still apply. No historical profitability regression is claimed for this intentional entry-policy change.
