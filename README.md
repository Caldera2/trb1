# TRB1

TRB1 is a multi-strategy MetaTrader 5 research and execution platform. Its strategy profitability is **unproven**. This repository does not authorize live trading.

## Current state

- Frozen strategy source: `5852791`; engineering handover: `036fc6c`; current forward-demo development is kept on `codex/trb1-v42-forward-demo`.
- The forward demo remains prepared and hard-disarmed pending a separate exact-build activation approval.
- All 21 ORB, SMC and ICT detectors and five instruments are retained. One qualified detector can route independently.
- The approved research configuration preserves 10% dynamic capital and margin ceilings, per-symbol risk caps, portfolio/daily/drawdown stops, mandatory broker protection and a rolling fail-closed calendar.
- The 1 March to 31 August 2028 replacement validation holdout remains sealed.

## Layout

- `src/mql5/`: canonical frozen engine sources, grouped by responsibility.
- `experiments/forward_demo/`: forward-only adapter and named routing treatment.
- `monitoring/`: supervisor, collectors and reports.
- `tools/`: research, compatibility entry points and remaining developer tools.
- `tests/`: offline Python tests and native MQL fixtures.
- `checks/`: preserved historical study packages and validation evidence; paths are not bulk-moved.
- `docs/`: current architecture and developer/operations guides.

See [Repository Map](docs/REPOSITORY_MAP.md) and [Architecture](docs/ARCHITECTURE.md).

## Quick start

Requirements: Windows, Python 3.11, Git history, MT5 MetaEditor and an MQL5 include library for native compilation. Install `requirements-dev.txt` for the documented local environment.

```powershell
python -m compileall -q tools tests monitoring
python -m unittest discover -s tests
```

See [Build Guide](docs/BUILD_GUIDE.md), [Testing Guide](docs/TESTING_GUIDE.md), and [Developer Guide](docs/DEVELOPER_GUIDE.md). Native compile staging is isolated under ignored `.validation/`; it does not install or attach an EA.

## Safety and research

Never enable live trading. Do not attach a candidate or submit experimental orders without a separate exact-build authorization. See [Deployment Guide](docs/DEPLOYMENT_GUIDE.md), [Risk Management](docs/RISK_MANAGEMENT.md), and [Calendar Policy](docs/CALENDAR_POLICY.md). Do not access the sealed holdout or retune strategy parameters during the forward screen.
