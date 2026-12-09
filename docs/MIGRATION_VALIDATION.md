# Migration Validation — TRB1 Repository Architecture

**Validation date:** 2026-12-09  
**Branch:** `refactor/trb1-repository-architecture`  
**Base:** Phase 1 commit `7e8c4329380e9a08de4e784c274c3645af722990` on `codex/trb1-v42-forward-demo`  
**Frozen strategy baseline:** `5852791`  
**Engineering milestone:** `036fc6c`  
**Documentation milestone:** `2bb9300`

## Scope and preservation

This refactor changes repository organization and developer tooling. It does not change strategy math, risk values, calendar policy, account configuration, the original Shadow build or registered research results. The 6,734 `checks/` entries remain at their original paths. Their contents were not opened for this inventory; the relocation manifest captures Git tree paths and blob object IDs only. The reserved 2028-03-01 through 2028-08-31 validation interval was not inspected. No terminal/account configuration was installed or changed, and no demo or live orders were submitted.

The candidate remains explicitly disarmed. Do not treat successful build or offline fixtures as activation approval or profitability evidence.

## Repository organization result

- 11 core MQL5 files now have canonical domain paths under `src/mql5/`; root include paths are compatibility shims.
- Two forward-only MQL modules now live under `experiments/forward_demo/`; their previous include paths remain shims.
- Four builders now live under `tools/build/`; existing root CLI/import paths remain wrappers.
- The forward supervisor, collector and report implementations now live under `monitoring/`; old tool paths remain wrappers.
- `checks/`, native fixture paths, bound configuration paths and the remaining legacy tools were retained because current builders, fixtures, approval artifacts and historical manifests depend on them.
- `FILE_RELOCATION_MANIFEST.json` inventories all 6,862 baseline entries using path and Git object metadata. The audit documents exactly which paths are canonical and which are compatibility entry points.

## Automated and native validation

| Check | Result |
|---|---|
| Python compile check (`compileall` for tools, tests and monitoring) | Passed |
| Offline unit suite (`python -m unittest discover -s tests`) | 101 passed |
| Documentation-relative link checker | Passed |
| Active JSON configuration parsing | Passed |
| `git diff --check` | Passed; Git reports expected LF-to-CRLF working-copy notices on Windows |
| Canonical frozen-source comparison | All 11 core MQL files match strategy baseline `5852791` and engineering milestone `036fc6c` after reversing only documented relative-include path edits |
| Current-source MetaEditor stage | 22 MQL files compiled with 0 errors and 0 warnings |
| Supported V4.1 fixture builder | Frozen, sweep-candidate and funnel targets compiled with 0 errors and 0 warnings |
| Supported V4.2 fixture builder | Reliability, routing and monitor targets compiled with 0 errors and 0 warnings |
| Research-observer builder | Compiled with 0 errors and 0 warnings |
| Forward review-only build | EA and no-send fixture compiled with 0 errors and 0 warnings |
| Forward capital/margin native fixture | 7 checks passed; 0 failures, 0 orders, 0 deals and 0 simulated trades; 100% real ticks |
| Exact-settings, hard-disarmed parity fixture | 7 checks passed; 0 failures, 0 orders, 0 deals and 0 simulated trades; 100% real ticks |
| Direct compilation of the V4.2 routing fixture file without its overlay builder | Not a supported invocation; direct compile lacks registered generated overlays. The supported V4.2 builder passed all three targets. |

The MetaEditor work used isolated staging under ignored `.validation/`. The portable tester ran the no-send fixture only. No tests used the connected operational terminal or account.

## Frozen source and candidate artifact hashes

The Phase 1 candidate remains authoritative at `7e8c4329380e9a08de4e784c274c3645af722990` on `codex/trb1-v42-forward-demo`.

The separately regenerated exact-settings parity artifact in ignored local validation storage had:

- Manifest SHA-256: `925ac204bce458e83907416a8f0abda97d3f0b1ac1b13f71add2f587583bee2a`
- EA source SHA-256: `d2fc9ffa2489b031a488267810e62f3d1165dd06aa4e4cac71c5c9e13f63461e`
- EA binary SHA-256: `be1648189ace77b0f7d50e3d110eb72b32e35667d611261323a63cd2cd63755a`

All five preset hashes matched the Phase 1 candidate:

| Instrument | Preset SHA-256 |
|---|---|
| EURUSD | `b6b4dd337aeaaf9d7e9e8f0b92a55dcab9c88e14cdaf472f166c0207060a33a3` |
| GBPUSD | `b68e62bab031e062f52c183b1ee70ab97bc4ffc6ebcba0658b01b1b2829bcf3c` |
| USDJPY | `048befbad11f048008e5e59af65d0e4cbbc95574ee2354786820f293e605def3` |
| XAUUSD | `41fa7ee17393999627471e1ca0dde034dbcbc2cf2142b7cda8eb25584d0661e6` |
| XAGUSD | `302c34d6933747adf7e9a57bb9e4381445eba30ac666d31be7d32bcfac90caa4` |

The EA source and preset hashes are identical to Phase 1; the binary hash is different from Phase 1 binary `57e277d648200812a030ad68bdb8ce1b7fb5ddcafda865b0a2184dd8cd6691aa`. Investigation showed the private regenerated approval-binding header contains refreshed calendar and capital-policy binding hashes. The risk values, run ID, symbol settings and approval flags were unchanged; approval flags remain false. The resulting compiled binary embeds those refreshed binding values. Therefore this refactor validation does **not** claim binary identity with the published Phase 1 package, and the regenerated private binary was not installed or attached. The published Phase 1 build remains the reference candidate.

## Readiness and limits

**Repository refactor:** ready for review after this branch is pushed. Changes are on a separate branch, are not merged, and do not alter `main`.

**Demo activation:** not authorized or prepared by this refactor. Phase 1 remains hard-disarmed pending a separate final activation decision and fresh broker/calendar checks. The public Headway calendar did not provide the complete 2027 instrument holiday and DST schedule; rolling calendar checks are fail-closed. No execution or profitability claim follows from compilation or no-send fixtures.

**Research:** all 21 strategy detectors and all five supported instruments remain in source. The original Shadow build, registered protocols and sealed replacement holdout remain preserved. No strategy optimization, parameter change, promotion or holdout access occurred here.

See `REPOSITORY_AUDIT.md`, `RESTRUCTURING_PLAN.md`, `docs/` and `FILE_RELOCATION_MANIFEST.json` for the inventory, architecture, migration reasoning and usage guides.
