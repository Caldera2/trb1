# Disarmed Build Validation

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
