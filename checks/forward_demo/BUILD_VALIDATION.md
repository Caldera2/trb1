# Disarmed Build Validation

> The entries below preserve prior review receipts. The current prepared candidate is the **9 December 2026 account-bound, hard-disarmed enrollment build** documented in [the final readiness report](FINAL_ENROLLMENT_READINESS_20261209.md) and [sanitized candidate receipt](ENROLLMENT_CANDIDATE.json). Earlier entries and account snapshots are historical.

**Status:** local review build only. No demo order submission or installation into the operating terminal. Separate no-order portfolio and daily-risk fixtures ran only in the dedicated portable Strategy Tester.

- Strategy source baseline: `5852791155e9cce8bacf000d6c4400b8589b5fe5`
- Engineering baseline: `036fc6ca9c54915ea3eb4f2812acb15688c53d0b`
- Documentation baseline: `2bb93009d3c90c8ae82d2ceb7bdd66761cd8763f`
- Build profile: `review_only`; run ID `review_only`; account login `0`; `InpForwardEnabled=false`; all 21 modes Shadow; Restricted mask `0`; five instruments.
- Native compiler result: MetaEditor `Result: 0 errors, 0 warnings`.
- The builder verified each native strategy source file against both the strategy and engineering baseline commits before staging.
- The EA was compiled from staging under repository `.validation`; the binary is intentionally excluded from Git.
- Source SHA-256: `7498b775373645d0e0236d4bd158cafd6cb5edfec34303d7fcab3974644094c4`
- Compiled review EA SHA-256: `6f2bbcdf9d77dc7dbf65a5233b7ea336f1933159d436576a55da65a45f13140b`
- Forward adapter SHA-256: `bffa4b65330fb8d9795461bef7ee398a13d3b55080945a4e9b609e2042175573`
- Builder SHA-256: `615229bd357ab165de3e52c23d4f4892862d4c760725c814ede3ad75ce68198d`

An approved-plan code path was separately compiled with a synthetic account ID and nonexistent data directory. Its generated presets set `InpForwardEnabled=true`, `InpV32ShadowMask=0` (all 21 independently Active), `InpV32RestrictedMask=0`, risk at 0.10%/0.50%/1.00%, and it embedded the approved run dates with broker-clock normalization. This local-only binary was never attached and cannot match the existing MT5 data directory.

The original review-build manifest is preserved in [REVIEW_BUILD_MANIFEST.json](REVIEW_BUILD_MANIFEST.json); its compiled binary remains in ignored `.validation/forward-review-v42-verified/`. `forward_demo/presets/` contains human-labeled, disarmed copies for inspection, not a deployment package. The five presets in a real approved package are regenerated from the frozen commit, run ID, account and symbol, and must be individually reviewed before attaching anything.

## 9 December 2026 readiness build and guard verification

The fresh review build in `.validation/forward-review-v42-approval/` compiled with MetaEditor `0 errors, 0 warnings`. It still embeds login `0`, `InpForwardEnabled=false`, all 21 detectors in Shadow, the empty Restricted allowlist, five supported instruments, and the original 1 June 2027 time gate. Its binary is **not** an immediate-start or order-capable candidate. The exact build receipt and its five preset hashes are in the ignored local `manifest.json`; headline hashes are:

| Artifact | SHA-256 |
|---|---|
| Staged EA source | `7498b775373645d0e0236d4bd158cafd6cb5edfec34303d7fcab3974644094c4` |
| Compiled review EA | `ae58e31565b7f9ce72358226f44b62083059c9231b621c66600607a07aff5ec8` |
| Forward adapter | `bffa4b65330fb8d9795461bef7ee398a13d3b55080945a4e9b609e2042175573` |
| Builder | `615229bd357ab165de3e52c23d4f4892862d4c760725c814ede3ad75ce68198d` |
| Supervisor/control source | `2b3aec2d80cdc7a75d887882a418019c4d7594c953c8f08745ae97c2ed5b69dc` |
| New daily-risk native fixture source | `f62ad5aa2990ddee844a0187312caa0215a74ce0d02ac698ba28ae63a1d385e1` |

Offline regression results: 24 targeted pytest cases passed; the documented full offline unittest suite ran 49 tests and passed. Supervisor tests cover same-run restart with an open, protected, run-owned position; rejection of foreign, unprotected, or altered-account state; fresh enrollment requiring flatness; OS lock acquisition/release despite a stale lock file; the 15-second lease boundary; and latched emergency STOP.

Three native no-order guard fixtures ran in the dedicated portable MT5 Strategy Tester using the Open Prices model on a pre-holdout interval, with live trading disabled:

| Fixture | Result | What it checks |
|---|---:|---|
| `ORB_V31_Portfolio` | 12/12 | Shared portfolio lock/reservation, protected EURUSD+GBPUSD pending exposure, risk-cap rejection, order-count cap, and cleanup. |
| `ORB_V32_Mixed_Portfolio` | 8/8 | Forex/metals classification, simultaneous EURUSD/XAGUSD exposure, contract-aware risk and the 0.50% metals-cap rejection. |
| `ORB_Forward_Daily_Guard` | 5/5 | Broker-day equity baseline, configured daily-loss breach, durable halt latch, and continued block on the next check. |

The native test binaries used in `.validation` were compiled with zero errors and warnings. They created and canceled **simulator-only** pending orders in the portable tester; the daily test sent no orders. The separate review EA was not attached. The first real-tick fixture launch did not complete because the portable terminal's tick synchronization timed out; the guard fixtures were rerun under Open Prices, which is sufficient for their deterministic control assertions and is not performance evidence. The first metal fixture attempt used the legacy 1.00% metal cap and failed its expected rejection; rerunning with the intended 0.50% cap passed all eight assertions. No account, bots, tasks or operating terminal were modified.

The Python supervisor recovery fixture is a controlled unit simulation, not a terminal restart with a real broker position. Actual same-account restart validation remains conditional on an approved isolation window and final activation. The MQL lease reader continues to reject heartbeats older than 15 seconds; a new-process lease timeout was tested at the contract boundary, not by interrupting the live account.

The complete test/build hashes and native log hashes are summarized in [the dated validation receipt](VALIDATION_20261209.json). A 5% maximum run drawdown stop is only a proposal at this stage and is not in this compiled binary. The immediate-start approval remains blocked by the holdout amendment, dated build change, exclusive account isolation, and final activation approval.

## 9 December 2026 continuous-opportunity review build

> Historical snapshot for the earlier Shadow review package. It is superseded by the final-preparation candidate section below; its all-Shadow settings and hashes are not the current experimental-copy build.

The cadence update is a separate review-only candidate on `codex/trb1-v42-forward-demo`, based on branch commit `19c0b213e98e607f6e51f0a27b093950d2f3b535`. It preserves strategy baseline `5852791155e9cce8bacf000d6c4400b8589b5fe5`, engineering baseline `036fc6ca9c54915ea3eb4f2812acb15688c53d0b`, documentation baseline `2bb93009d3c90c8ae82d2ceb7bdd66761cd8763f`, and the original Shadow build. Local `main` and `origin/main` both remain at `337f6c46938e04d84bd96ede1ce620917e950034`; no strategy source files differ from the frozen strategy commit.

The exact-settings builder and all five review presets set `InpMaxTrades=0`. They retain one position or pending order per symbol and three across the portfolio, along with 0.10% per-trade risk, 0.50% aggregate open risk, 1.00% daily loss, and the existing broker and portfolio protections. The V4.2 four-detector routing treatment is explicitly compiled into the experimental copy and documented above. The other 17 detectors keep their completed opening-range route. Those historical review presets were disarmed with account login `0`, `InpForwardEnabled=false`, all 21 Shadow, and Restricted mask `0`.

MetaEditor compiled `.validation/forward-cadence-v42-review3/ORB_TRB1_Forward_Demo.mq5` with **0 errors and 0 warnings**. The generated review binary is `dce75ed8c00462ba145fe50698d8135d6cd4812e071cf0a3ce548598726f4d05`; source SHA-256 is `f4a90725e97f1d4707e9c8d578a3c5ddf56603820131318b970181181be8912a`. Its five preset hashes and the full input manifest are in [CONTINUOUS_OPPORTUNITY_MANIFEST.json](CONTINUOUS_OPPORTUNITY_MANIFEST.json). The build directory is local and ignored by Git.

Validation on this revision:

- `pytest tests/test_trb1_forward_cadence.py tests/test_trb1_forward_plan.py -q`: **17 passed**. The new offline admission scenarios cover two fresh same-symbol entries within one window after a win or loss, a different strategy after close, simultaneous opportunities across three instruments, the portfolio ceiling, consumed-setup blocking, safety halt, and rejection of a non-setup. Static checks bind these scenarios to the cadence input, new-M5 evaluator, occupied-signal scanning, duplicate guard, and registered route windows.
- `python -m unittest discover -s tests`: **59 passed**.
- `git diff --check`: clean.
- The existing native V4.2 no-order routing fixture receipt records **48/48** pattern/routing/geometry assertions, 100% real ticks over its pre-holdout tester day, and zero orders/trades. This fixture is against the registered order-disabled native route build, not the experimental forward EA.

The admission examples are an offline deterministic test harness, not actual or simulated broker executions. That earlier review revision did not attach an EA, submit demo orders, suspend bots, change terminal/account state, or access the replacement sealed holdout. The final-preparation candidate below later adds a simulator-only sequential-entry fixture, but neither review package supplies broker-demo performance evidence. No active account-bound preset has been generated.

## 9 December 2026 final-preparation candidate

The approved holdout amendment and the 5% drawdown decision are now implemented. This latest native build is `.validation/forward-immediate-final-20261209/`. It compiled with **0 errors, 0 warnings**. The review candidate has no account login or approval digest (`review_only`, login 0, `InpForwardEnabled=false`), but its separately scoped experimental detector modes are all independently Active, as required for the eventual demo experiment. The frozen Shadow source build remains unchanged.

Current candidate hashes:

| Artifact | SHA-256 |
|---|---|
| EA source | `294c649284118690515278438c0396c59807f82d7622b570ecd848202669f049` |
| EA binary | `66db0759fbf880ab560bbb332541a915c0f0370af81b09d5261b9fb3ac68e837` |
| `TRB1_Forward.mqh` | `2df146fb4629d6d5dc0388de75d9567cce9f3fb3da9c19ee91ee077c96f0400f` |
| `TRB1_ForwardSettings.mqh` | `2b0c6dc2773cab24fb15fe610de048d9f8b61868e76731efa48aa827417e1c69` |
| Builder | `ddda880edb314e80bf66812ecec95f76fc9aa2269574741d67eb3f9375f83677` |

Preset hashes and all frozen source pins are in [the final approval packet](APPROVAL_PACKET.md) and local ignored manifest. All presets pin `InpMaxTrades=0`, `InpForwardActiveDetectors=true`, `InpV32ShadowMask=0`, `InpV32RestrictedMask=0`, risk 0.10%/0.50%/1.00%, three losses, 5% high-water drawdown protection, one per symbol, and three simultaneous positions/orders. Forward submission remains disabled until an account-bound exact plan and separate activation approval exist. Pending limits check DAY expiry support and use `ORDER_TIME_DAY`; they do not request the previously rejected specified expiration.

### Persistent risk and supervisor validation

Focused cadence, plan, report, and supervisor pytest regression passed **42 tests**; full unittest discovery passed **67 tests**. Unit cases verify high-water persistence across recovery, a latched 5% breach, three consecutive run-wide losses, missing-state fail-closed behavior, lease expiry, emergency STOP, same-run restart protection, and flat enrollment. The broker-day daily-loss rule remains native and previously passed five Strategy Tester assertions.

### Native tester cadence fixture

`tests/ORB_Forward_Cadence.mq5` was freshly compiled with zero errors and warnings and rerun in the dedicated portable Strategy Tester on 20–30 November 2026 with 100% real ticks. **17/17 assertions passed:** two sequential same-symbol fills in one session, first protected fill closed before the second fresh FVG signal, consumed setup rejected after close, minimum-volume protected DAY orders constrained to 0.10% risk across three instruments, capacity at three and fourth exposure rejected, and fixture cleanup. The simulator report recorded two closed trades; this is an execution-path fixture, not Headway demo evidence, not proof of detector frequency, and not profitability evidence. Tester binary SHA-256 is `113c251b2d5504a2c84cd1f43631bfece8f5859d87c9f5a9ffd40c3a615dcfc5`; log SHA-256 is `13d29e506e6018f0ba46329962a84b8ea3eb48962ffff4151b9874280e6513de`.

### Account and activation state

The read-only snapshot at 9 December 2026 08:47 UTC observed demo identity and flat inventory at that instant, but three existing chart EAs, four enabled tasks, and four running order-capable worker processes remained. No backup or suspension occurred. This was an earlier snapshot; the final enrollment review below supersedes its account and backup state. Live trading remains disabled.

## 9 December 2026 account-bound disarmed enrollment candidate

An exact account-bound candidate was generated from the existing Headway-Demo identity and compiled privately at `.validation/forward-account-bound-disarmed-final-20261209/`. It was not installed or attached. It has no order authority: the compiled constant is `FD_EXECUTION_AUTHORIZED=false`; all presets set `InpForwardEnabled=false` and `InpV3AllowDemo=false`. The user asked to keep local bots running and could not confirm remote access, so this is not an activation-ready build. Its calendar remains explicitly unverified.

MetaEditor result: **0 errors, 0 warnings**. The build manifest verifies 22 artifact/source hashes and ten frozen strategy-source pins. The sanitized public receipt lists the EA and five preset hashes in [ENROLLMENT_CANDIDATE.json](ENROLLMENT_CANDIDATE.json); the full account-bound settings, binary and compile receipt remain in the ignored local directory. The full inventory, backup integrity, risk calculations, metal eligibility and activation blockers are in [ENROLLMENT_REVIEW.md](ENROLLMENT_REVIEW.md).

The account-bound candidate uses the same frozen strategy baseline and risk protections, with all 21 experimental detectors independently Active, all five instruments, `InpMaxTrades=0`, the four-model V4.2 routing treatment, 0.10% per-trade risk, 0.50% aggregate open risk, 1% daily loss, persistent 5% peak-equity drawdown and three-loss stop. No strategy source or Shadow configuration was changed.
