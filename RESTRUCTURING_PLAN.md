# TRB1 Repository Restructuring Plan

## Guardrails

Base the work on Phase 1 commit `7e8c4329380e9a08de4e784c274c3645af722990` in its separate `refactor/trb1-repository-architecture` worktree. Preserve `checks/` paths and contents, the frozen baselines, registered dates, Shadow configuration, main branch and all account/terminal state. Do not submit an order or connect CI to MT5.

## Implemented organization

1. Move the 11 core EA, strategy, market, execution, risk, management, telemetry, common and utility MQL5 sources into `src/mql5/` domains. Keep the historical root filenames as minimal include shims.
2. Move the two forward-only adapter MQL modules to `experiments/forward_demo/`, with historical include shims in `forward_demo/`.
3. Centralize historical Git paths, canonical paths and allowed include-only normalization in `tools/trb1_source_locations.py`. Frozen builders still load original Git object paths and output deterministic compatible staging.
4. Add isolated current-source staging with standard headers under ignored `.validation/`.
5. Relocate high-use forward builders to `tools/build/` and supervisor/collector/reporter implementations to `monitoring/`; preserve old Python commands/imports with thin wrappers.
6. Keep 6,734 historical research/validation files, bound configs and native test paths at their original locations. Record this as a compatibility policy rather than bulk-move registered evidence.
7. Add current architecture, strategy, risk/calendar, build/test/deployment/monitoring/recovery docs, governance templates, pinned Python dependencies, offline CI and updated ignore rules.

## Deferred by compatibility contract

Do not move `checks/`, forward approvals/risk JSON, flat native fixtures or the remaining 49 root tools in this migration. Existing evidence hashes, literal builder paths, import relationships and root-relative assumptions bind those locations. Their original content/object identities are listed in `FILE_RELOCATION_MANIFEST.json`; each can be moved only with its own path migration, compatibility fixtures and historical-evidence validation. No implementation is duplicated in the wrappers.

## Completion criteria

- Inventory all paths and original Git object IDs without reading sealed holdout contents.
- Compare all 11 canonical engine files with both frozen commits after reversing only the explicit relative-include edits.
- Compile current source and all registered builder overlays in isolated staging.
- Pass the full offline suite, config/link checks, and no-send native margin fixture.
- Verify actual configuration and preset parity with the Phase 1 disarmed candidate.
- Push the refactor branch separately. Do not merge it or replace the Phase 1 deployment package.
