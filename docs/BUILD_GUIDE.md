# Build Guide

## Offline Python checks

```powershell
python -m compileall -q tools tests monitoring
python -m unittest discover -s tests
```

## Isolated MQL5 staging

The single source map is `tools/trb1_source_locations.py`. It maps immutable historical Git paths to canonical repository paths. The source-tree stager copies canonical files, compatibility entry points, native fixtures and standard MetaTrader headers into a new ignored `.validation/` folder:

```powershell
python tools/stage_trb1_mql5.py --output .validation/mql5-review --mql5 'C:\path	o\MQL5'
```

Compile staged `ORB_EA.mq5`, `ORB_Range_Check.mq5` or a native fixture with MetaEditor using `/include:<stage>\MQL5`. Do not copy the build to the operating terminal. Use `tools/build_trb1_forward_demo.py` for the disarmed forward review build, `tools/build_trb1_v42.py` for registered V4.2 fixtures and `tools/build_trb1_v41_fixtures.py` for V4.1 fixtures. They use full Git history to retrieve frozen source. MetaEditor is not run in hosted CI.
