# Repository Audit

**Audit baseline:** `7e8c4329380e9a08de4e784c274c3645af722990` on `codex/trb1-v42-forward-demo` (the pushed Phase 1 candidate).

## Inventory (path metadata only)

| Area | Tracked files at baseline | Treatment |
|---|---:|---|
| Entire repository | 6,862 | Full Git tree inventory recorded in `FILE_RELOCATION_MANIFEST.json`. |
| `checks/` | 6,734 | Kept at original paths; no blob contents were opened. Git blob object IDs were captured from tree metadata only. |
| `tools/` | 56 | Four builders moved to `tools/build/`; supervisor, collector and reporter moved to `monitoring/`; root CLI/import shims retained. Remaining tools stay at compatible paths. |
| `tests/` | 43 | Paths retained for native-builder and protocol compatibility. Python and native roles are indexed in `tests/README.md`. |
| `forward_demo/` | 15 | The two forward-only MQL modules moved to `experiments/forward_demo/`; root includes remain as compatibility shims. Other evidence paths remain. |
| Root-level MQL | 11 | Canonical implementations moved to `src/mql5/`; original root include paths remain thin shims. |
| Existing `.github/` | 0 | Offline workflow, pull-request template and issue templates added. |

## Dependency and compatibility findings

- Frozen commits store the 11 core source files at root paths. Builders still read those exact Git object paths; `tools/trb1_source_locations.py` maps each historic path to the current canonical path and normalizes only reviewed relative-include edits. Tests compare canonical source with both `5852791` and `036fc6c`.
- MetaEditor staging must explicitly assemble dependencies for its MQL5 include layout. `tools/stage_trb1_mql5.py` creates a complete isolated tree and standard `Trade` headers under `.validation/`. Native fixtures continue to use root shims.
- V4.1/V4.2 experiment builders compile frozen Git snapshots with overlays. The registered V4.2 routing fixture must use its builder; direct compilation alone lacks the overlay.
- Current forward-demo risk/calendar configuration remains under `checks/forward_demo/` because approvals and artifacts bind those literal paths. Historical presets and evidence are not moved.
- Tests remain flat because native builder names, include paths and earlier receipts bind exact paths. Existing `tools/*.py` entry points remain thin wrappers for relocated implementations.
- Forward account approvals, terminal path, login, journals, private reports and generated binaries remain outside Git in ignored `.validation/` or operator-private storage.
- Hosted CI has no MetaEditor, terminal profile, broker credentials or trading account.

## Moved MQL source hashes

`FILE_RELOCATION_MANIFEST.json` records each baseline path and Git blob SHA-1 without opening `checks/` files. This table reports SHA-256 for moved MQL sources. Core source comparison reverses only the documented include-path edits.

| Historic path | Canonical path | Original SHA-256 | Current SHA-256 | Normalized comparison |
|---|---|---|---|---|
| `ORB_EA.mq5` | `src/mql5/experts/ORB_EA.mq5` | `80cfa546fed50782c8d30b64b3128e680c28421f46c26581e5bf6b266d3e590d` | `5fa87d1c7119d587c1203be505e85ec02ba70884dd8f0896f58efe3ac62b4c3a` | byte-equivalent |
| `ORB_V3.mqh` | `src/mql5/strategies/ORB_V3.mqh` | `a9695b25bf1cf12f7fd5c9b2facb622833585983208d8c1a696ed99fc05a7a2a` | `da6101ed40e3b184ea086218ef425fffa14162840f3ebef47f042f70619fcb7a` | byte-equivalent |
| `ORB_V3_Signals.mqh` | `src/mql5/strategies/ORB_V3_Signals.mqh` | `25af7a8c78ad0426b00c832d007aabd94a883a63611568d7b1f862f5516853f3` | `0b4e84e106338a6710aa691e9a568fcc1c3f0885f45777422a7c80590fd1dc98` | byte-equivalent |
| `ORB_V32_Qualification.mqh` | `src/mql5/strategies/ORB_V32_Qualification.mqh` | `2ec616539d7ec3d290bf9f759e64161dff0a52ea090eb4406b9071988797a33d` | `664832c5141aab9ae2b1a94be71a07092d72613d9ca9ffc9f5d932a7b11b6379` | byte-equivalent |
| `ORB_V3_Market.mqh` | `src/mql5/market/ORB_V3_Market.mqh` | `e32290e111f4e5eca4f2d156d995eaca6307ccf70622ef156997c3127da3f228` | `d12ca84bb223a87ec91ea7d7cfba74abeb85bbe23eab6b8590c4f1402d3ad45f` | byte-equivalent |
| `ORB_V3_Execution.mqh` | `src/mql5/execution/ORB_V3_Execution.mqh` | `ccdc2f59c2a38c557522658faf97baa01cd7280c5cc42125f0ff711cd753f007` | `a55b76550c38b51b6c4e144c06b70dc20767536a171294a3c8c425a4310a587f` | byte-equivalent |
| `ORB_Sizing.mqh` | `src/mql5/risk/ORB_Sizing.mqh` | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` | `341a039dc1db4a688b19e4da6069e9189aa513dde14600e0ca699f76ece6973b` | byte-equivalent |
| `ORB_V31_Management.mqh` | `src/mql5/management/ORB_V31_Management.mqh` | `26cc553f935d985437cdb760d3e62c85356d96de0761d286ad146140a103c415` | `12d9066019e42385b678266448309d66f0e70639066717538951124d106024b2` | byte-equivalent |
| `ORB_V32_Evidence.mqh` | `src/mql5/telemetry/ORB_V32_Evidence.mqh` | `af9bc30a4abcbe3d43b4c344e18f75ff0ba5e63f4bc85c2032d864e18b18658d` | `829cd777ee26fe2472a2ae4e41bee00c145d86eab0eedef5be3950d121eb2d5b` | byte-equivalent |
| `ORB_Common.mqh` | `src/mql5/common/ORB_Common.mqh` | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` | `93a7abbb05739751627c4a20c4c093b51d8c7edca94979704ee92bb1f5ef064c` | byte-equivalent |
| `ORB_Range_Check.mq5` | `src/mql5/utilities/ORB_Range_Check.mq5` | `d70db75dfe2f8c456974ce7f0937e5203c451f86aae886814c5381465571d193` | `f8a76b28bb735942f434a5998bc1282fe62e66990c8597ec27fc08c19ec5ec67` | byte-equivalent |
| `forward_demo/TRB1_Forward.mqh` | `experiments/forward_demo/TRB1_Forward.mqh` | `fd244d2b4cc9c3a645293723f87a109b69bccabc590ce01be8269766b7e77dad` | `365900c32b09388be3ebea43f2dcfd79f2b2a8250f999dc6644d646013e65c1f` | byte-equivalent |
| `forward_demo/ORB_V42_Execution_Routing.mqh` | `experiments/forward_demo/routing/ORB_V42_Execution_Routing.mqh` | `d3cf17778fad858a0b9cd362a02600af9d1d341ba0517f72d203978379ef2813` | `f63f2aa4d6c49e47ab8e1f936dd9d6adc4d8a37d1723d85e93a4977f54b2c600` | byte-equivalent |
