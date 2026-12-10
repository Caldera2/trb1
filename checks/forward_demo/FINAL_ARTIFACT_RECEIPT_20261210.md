# TRB1 V4.2 — Sanitized Final Artifact Receipt and No-Send Validation

Prepared 10 December 2026 for review. This report contains artifact fingerprints and non-identifying operational results only. It omits account identifiers, terminal paths, credentials, private approval records, and the private generation-plan fingerprint. No compiled deployment binary or preset payload is published.

## Branch and schedule

- Development branch: `codex/trb1-v42-forward-demo`.
- Artifact/tooling commit: `09dd7d82a7c8fdf6d1c0bec06b68632a9477e86f` (short `09dd7d8`), based on reviewed commit `70ec346`.
- Run ID: `trb1fd-final-20261211`.
- Intended start: `2026-12-11T00:00:00Z`; the run has not started and must not be backdated.
- Objective: 90 eligible broker trading days, with descriptive reviews after eligible days 30 and 60.
- Absolute deadline: `2027-06-09T00:00:00Z` (180 calendar days from scheduled start).
- Schedule remains valid only if activation is authorized before the start; otherwise regenerate the run binding and all affected hashes.
- Baselines preserved: strategy `5852791`, engineering `036fc6c`, documentation `2bb9300`.

## Artifact identity

- Build manifest SHA-256: `7747bf6c2b3e8b191a507d56ac02a069c653097759b2591388fbf367fcf21c11`.
- EA source SHA-256: `d2fc9ffa2489b031a488267810e62f3d1165dd06aa4e4cac71c5c9e13f63461e`.
- Compiled EA SHA-256: `f6f3fd9a8406fe9ca02fdff6aa8afbe89ecc42e93881bf60e0c24acb1e30841e` (fingerprint only; private binary not published).
- Five preset SHA-256 values:
  - EURUSD: `0c1f337b0ff85b7498ebb38d09cdb152dfe63f71b29d7b543db4091149481fac`
  - GBPUSD: `d12e5632f29b8917018ac3491227a335de8bc911b2561744b1cccdfb5f483b58`
  - USDJPY: `1763bbb1c2be6a4428dc88fa8aed1268ad7fb492ad19e895cfa670a7ef317ec5`
  - XAUUSD: `d5745338e64ce2134b7114a0eadc5f9c11778032a5fafba98f8b9397e597df3f`
  - XAGUSD: `45eea839c0f5bbe4b8c1b7799bd24d89330831598f37c9c26096b75d0c94df57`

The table below contains 42 publishable manifest-bound file/source hashes. The one omitted manifest entry is the private artifact-generation plan; its value and the private user-approval record are intentionally withheld. All 43 manifest entries, including that private entry, were separately rehashed locally and matched.

| Path | SHA-256 |
|---|---|
| `ORB_Common.mqh` | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` |
| `ORB_Forward_Capital_Margin.compile.log` | `8c547035eb4336fbbf39a026b30e309e6c2d714aacb0ccfbbd871d45ef53e950` |
| `ORB_Forward_Capital_Margin.ex5` | `7e00ae3e9f45f482f0684fc85fbec2dca4105e0edfddffc1bdb84b9a381a49b7` |
| `ORB_Forward_Capital_Margin.mq5` | `1524e4d34d63bf9d6019d845c71eda386a06bd112bfdae880a046e1bb926a291` |
| `ORB_Sizing.mqh` | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` |
| `ORB_TRB1_Forward_Demo.ex5` | `f6f3fd9a8406fe9ca02fdff6aa8afbe89ecc42e93881bf60e0c24acb1e30841e` |
| `ORB_TRB1_Forward_Demo.mq5` | `d2fc9ffa2489b031a488267810e62f3d1165dd06aa4e4cac71c5c9e13f63461e` |
| `ORB_V3.mqh` | `41f56f0e6e98a955095b3f666d84397388a7e997bc9019dd57d5c3a40da22efb` |
| `ORB_V31_Management.mqh` | `4ffae6374f6fa669941f43f04793f8ba08ec618aaefb86106d4e3104a63e09ea` |
| `ORB_V32_Evidence.mqh` | `af9bc30a4abcbe3d43b4c344e18f75ff0ba5e63f4bc85c2032d864e18b18658d` |
| `ORB_V32_Qualification.mqh` | `2ec616539d7ec3d290bf9f759e64161dff0a52ea090eb4406b9071988797a33d` |
| `ORB_V3_Execution.mqh` | `fd9821913dcbf92ec30449e6b0acfb9a75ef30745c7e7935be6eaf28fed772b6` |
| `ORB_V3_Market.mqh` | `e32290e111f4e5eca4f2d156d995eaca6307ccf70622ef156997c3127da3f228` |
| `ORB_V3_Signals.mqh` | `e116ac0f18aa3a9df10c334bd41eececac9fe10a280b1ed1f10a93ab55f28219` |
| `ORB_V42_Execution_Routing.mqh` | `db898fccf2f84f4815dc9b7cdca830ab61a2b74647b022abda6759cdee7193a4` |
| `TRB1_Forward.mqh` | `5dd8303fc7bfb1b91922278abe1124181b742e1f9690fb4c57312aaec5eb21f7` |
| `TRB1_ForwardSettings.mqh` | `686b1af9237f4973fe2ab2b1c91e6b44b893c10f6695409f1a5a9d533c3574e9` |
| `checks/forward_demo/APPROVAL_TEMPLATE.json` | `3bc79c854e5543f09d71813fdec00e8bb9f384c83fd63da9d47d10e438eb75e9` |
| `checks/forward_demo/CALENDAR_POLICY.md` | `263165ced8c39bc530469b9f0d36c179e4c464909c2f680badf4ad0f4b201a91` |
| `checks/forward_demo/CALENDAR_VALIDATION.md` | `734f0cca8177d40a3d168dffe2fcbdf58955b1bb82608c447983902302d5bdd2` |
| `checks/forward_demo/CAPITAL_ALLOCATION_POLICY.md` | `ef14abc9147ea2d9ed51ce914414035c1660580dddc8bd9e2f05834297e2c637` |
| `checks/forward_demo/CAPITAL_ALLOCATION_VALIDATION.md` | `574a4fd0ca0d64ada45f4bcd272d9e5cce12c5c2f42f6577cae125a4e04afbec` |
| `checks/forward_demo/CAPITAL_RISK_CONFIG.json` | `ab9e48d8cdf70b4350d0073d5ad587855afbcf7b4255c1f31893d08e79bcfe60` |
| `checks/forward_demo/INSTALL_RUNBOOK.md` | `b68154d2a2b52dbc92d6a7afb444f807a01677aa04c5b0c18196307150837bf6` |
| `checks/forward_demo/PROTOCOL.md` | `27d404bf13a9cb299de8fab997fcb5bee993cdb4ac931d9e6b6fb391aa2fb16d` |
| `compile.log` | `27cefd5eae67766605d15a35e4d1a0faaf248d39b6ec54f534b3cded154a82fc` |
| `forward_demo/ORB_V42_Execution_Routing.mqh` | `d3cf17778fad858a0b9cd362a02600af9d1d341ba0517f72d203978379ef2813` |
| `presets/EURUSD.set` | `0c1f337b0ff85b7498ebb38d09cdb152dfe63f71b29d7b543db4091149481fac` |
| `presets/GBPUSD.set` | `d12e5632f29b8917018ac3491227a335de8bc911b2561744b1cccdfb5f483b58` |
| `presets/USDJPY.set` | `1763bbb1c2be6a4428dc88fa8aed1268ad7fb492ad19e895cfa670a7ef317ec5` |
| `presets/XAGUSD.set` | `45eea839c0f5bbe4b8c1b7799bd24d89330831598f37c9c26096b75d0c94df57` |
| `presets/XAUUSD.set` | `d5745338e64ce2134b7114a0eadc5f9c11778032a5fafba98f8b9397e597df3f` |
| `tools/build_trb1_forward_demo.py` | `14f0688ac13300b8f010e71a05aa4dd5323aef68a68aa20f97971b4af7430697` |
| `tools/run_trb1_forward_capital_fixture.py` | `8daaaede9a1dc62d1ea5e90fa64ceb5ce1faf5afde3c913333dd27d1a012ee6d` |
| `tools/run_trb1_v3.py` | `e66ea2fd462c0bd829d3a93eac2503dd1213df8fc12fa896d4fc5264a109d21d` |
| `tools/trb1_calendar.py` | `3b8cb25bb09c77ec319730939b2759513dbc485b7a48df67a51326cd694f570e` |
| `tools/trb1_capital.py` | `d69d952bc58c335a88f06909305b8a8f3b9d1ecaa65a0aa2b0bfe1a4c4508758` |
| `tools/trb1_forward_collect.py` | `d0888bf6ff5919d3fa3fa4c7b40f97cc88d74f43f9924bfb7265223b303181e6` |
| `tools/trb1_forward_control.py` | `3cc4d4b70acb442150556c5e5df8b54a0e6dbbb9a81e0c7416bf50373cafe307` |
| `tools/trb1_forward_daily.ps1` | `f07c3904c2b703bbbd335e7a61c9b74f1286d86e06c2011f41d6da455b2bcbcc` |
| `tools/trb1_forward_plan.py` | `ad7a6edc57a9dcae27aeebd8935f0fffa5ad19ff373a6c024be1139c7fbe8635` |
| `tools/trb1_forward_report.py` | `317da1a115a8027fbb2d793970fecc0b0ce29ed42e79ac5ab91086bf08639823` |

## Frozen strategy-source pin hashes at `5852791`

All 10 pins matched the frozen strategy baseline locally.

| Source | SHA-256 |
|---|---|
| `ORB_Common.mqh` | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` |
| `ORB_EA.mq5` | `80cfa546fed50782c8d30b64b3128e680c28421f46c26581e5bf6b266d3e590d` |
| `ORB_Sizing.mqh` | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` |
| `ORB_V3.mqh` | `a9695b25bf1cf12f7fd5c9b2facb622833585983208d8c1a696ed99fc05a7a2a` |
| `ORB_V31_Management.mqh` | `26cc553f935d985437cdb760d3e62c85356d96de0761d286ad146140a103c415` |
| `ORB_V32_Evidence.mqh` | `af9bc30a4abcbe3d43b4c344e18f75ff0ba5e63f4bc85c2032d864e18b18658d` |
| `ORB_V32_Qualification.mqh` | `2ec616539d7ec3d290bf9f759e64161dff0a52ea090eb4406b9071988797a33d` |
| `ORB_V3_Execution.mqh` | `ccdc2f59c2a38c557522658faf97baa01cd7280c5cc42125f0ff711cd753f007` |
| `ORB_V3_Market.mqh` | `e32290e111f4e5eca4f2d156d995eaca6307ccf70622ef156997c3127da3f228` |
| `ORB_V3_Signals.mqh` | `25af7a8c78ad0426b00c832d007aabd94a883a63611568d7b1f862f5516853f3` |

## Effective experimental configuration

- 21 independently Active ORB, SMC and ICT detectors; EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD.
- Continuous eligible M5 scanning; `InpMaxTrades=0`; independent strategy qualification; one position/order per symbol and at most three across the portfolio.
- Independent V4.2 routing enabled for FVG, OTE, BPR and Silver Bullet; no mandatory strategy agreement. Shadow and Restricted masks are zero in the experimental copy; Restricted allowlist remains empty.
- Dynamic trading-capital allocation 10%; aggregate margin ceiling 10%. Per-trade stop-risk caps: FX 0.10%, metals 0.40%; aggregate open stop risk 0.50%; daily loss 1%; persistent peak-equity drawdown 5%; persistent halt after three consecutive losses.
- Broker-side SL and TP required; structural stops and existing spread, commission and adverse-deviation reserves retained; pending orders use broker-supported DAY expiry. No forced entries, martingale, averaging or live-account execution.
- Manifest capability flags: `execution_authorized=true` denotes compiled request path; `runtime_activation_authorized=false`, `armed=false`, and `final_activation_required=true`. No final approval plan, supervisor lease, symbol calendar lease, install, attachment, or order was created.

## Compilation and validation

- MetaEditor EA and protected capital/margin fixture: each `0 errors, 0 warnings`.
- Offline regression suite: 107/107 passed; Python syntax compilation passed.
- Manifest: 43/43 local entry hashes matched; 10/10 frozen strategy-source pins matched baseline `5852791`.
- Non-authorizing final plan template rejected by the runtime approval validator.
- No test submitted orders; this build pass did not connect to the account or access trading outcomes.

## Sanitized connected preflight (10 December 2026, 16:52 UTC)

- Read-only check matched the exact generation-bound account identity and confirmed Headway-Demo demo mode and connection. Private login and terminal path are omitted.
- Account was flat: zero positions and zero pending orders. Algo Trading was off.
- Four inventoried scheduled tasks were disabled; one chart was present with no EA attached; zero recognized order-capable worker processes were found.
- The designated backup and refreshed snapshots have previous verification evidence. Current local rehash found complete 938-entry copies at 938/938 and a refreshed 940-entry snapshot at 940/940; superseded archive copies also exist with mismatches and are not used for deployment.
- All five symbols returned fresh quotes and had full trading mode, minimum lot 0.01, DAY expiry support, and current observed spreads within configured spread caps. Current quote/specification snapshot: EURUSD 1.07999/1.08006, 7 points, 100,000 contract; GBPUSD 1.29498/1.29506, 8 points, 100,000; USDJPY 161.433/161.443, 10 points, 100,000; XAUUSD 3734.86/3735.22, 36 points, 100; XAGUSD 44.482/44.494, 12 points, 5,000. Each uses 0.01 minimum/step; stop level was reported as zero points; tick sizes/loss values were EURUSD/GBPUSD 0.00001/$1, USDJPY 0.001/about $0.61945, XAUUSD 0.01/$1, XAGUSD 0.001/$5.
- Broker clock estimate is UTC+2, inferred from the live MT5 server/quote clock against independent UTC. The installed MetaTrader5 Python module does not expose `symbol_info_session_trade` or quote-session accessors, so the five current broker session schedules could not be enumerated through the API.
- `w32tm /query /status` reported `Leap Indicator: 3 (not synchronized)`, stratum 0, with last successful synchronization at 14:06 local time. An earlier read-only NTP stripchart measured about +0.87 seconds, but the latest probe timed out (`0x800705B4`) and the Windows service still reports unsynchronized. Require a fresh successful Windows time sync before activation.
- Headway’s official Company page was fetched and hashed at 16:52 UTC (`10e12fa0005a13673f0a0d1930ffdddce00e96523f66dfd946fe14f8e42c0511`). The latest listed Company item was dated 7 December; the latest trading-hours notice shown was dated 19 November and covered 20–27 November, now expired. No current holiday schedule was established. See [Headway Company notices](https://hw.online/company-news/company/) and [the November trading-hours notice](https://hw.online/company-news/trading-hours-revised-november-20-27/).
- No run-state directory, calendar journal, supervisor lease, or per-symbol entry leases exist. This is expected for the generation-only artifact. There is therefore no current runtime journal to validate and no calendar authorization. The rolling decision is fail-closed / not activation-ready until fresh clock, session and official-notice evidence are validated and a hash-chained journal is initialized after final approval.

## Current risk snapshot (private amounts omitted)

The connected account was flat and its balance, equity, and free margin were equal; broker-reported margin use was zero. Current cash amounts and account-derived risk allowances are withheld from this published receipt. Approved percentages remain: 10% allocated trading capital and margin ceiling; 0.10% FX / 0.40% metals per-trade stop risk; 0.50% aggregate stop risk; 1% daily loss; 5% persistent peak drawdown; three consecutive losses.

## Activation requirements and limitations

**Decision: NO-GO. Mandatory pre-activation conditions have not all passed.** Do not install, attach, arm, start the supervisor, enable Algo Trading, create entry leases, or submit orders from this report.

Before any final approval, obtain a fresh successful synchronized Windows clock verification; retrieve per-symbol quote/trade sessions from the exact connected Headway terminal; fetch current official notices; confirm the account remains exact, demo, flat and isolated; recheck quotes, contract details, risk/margin and all caps; then evaluate the rolling-calendar day and initialize/validate its journal under the approved final plan. The schedule must be regenerated if its start time passes.

After separate final authorization naming the exact manifest, binary and all five presets: attended startup must recheck every gate; verify exact hashes; initialize the approved private activation record; start supervisor and read-only collector/dashboard while flat; verify identity, persistent risk state, calendar and leases; then install/attach the exact EA and presets and permit demo execution only if all controls pass. Do not force a trade. Verify first natural trade attribution, sizing, margin, broker SL/TP, deal reconciliation, dashboard and durable risk state. Do not deliberately interrupt connectivity with exposure without separate approval.

Emergency STOP for an approved active run only (not this inactive artifact):

```powershell
python tools/trb1_forward_control.py stop --common-data <exact-MT5-common-data-path> --run-id trb1fd-final-20261211
```

## Repository publication boundary

Only this sanitized receipt and source-controlled engineering changes are intended for the remote branch. The private artifact directory, account-bound plan, approval record, MT5 data, compiled EA and preset payloads remain local and ignored. `main` is unchanged; draft PR #2 remains open and unmerged. No live-trading capability is authorized.
