# Repository Rules for Agents and Contributors

- Preserve strategy baseline `5852791`, engineering baseline `036fc6c`, the original Shadow build, the replacement sealed holdout and all registered evidence.
- Never open or query reserved holdout outcomes. Keep `checks/` evidence at its registered paths unless a whole package move is proven safe and separately reviewed.
- Do not optimize, retune or claim profitability. A forward-demo package remains disarmed until separate exact-build approval.
- Never enable live trading, connect CI to MT5, install an EA into an operating terminal, or modify account/bot state during source migration.
- Use `tools/trb1_source_locations.py` for historical-to-canonical MQL5 paths. Frozen Git objects must remain referenced by their historical paths. Include-only path changes require normalization tests.
- Preserve compatibility wrappers only as thin imports/includes; do not duplicate business logic.
- Place generated files in `.validation/`; never commit credentials, private approvals, account histories, private reports or terminal profiles.
- Run the offline suite and relevant registered native builders. Do not describe a compile as behavior proof.
- Keep changes reviewable, branches separate and history linear where practical. Never force-push or merge into `main` without explicit approval.
