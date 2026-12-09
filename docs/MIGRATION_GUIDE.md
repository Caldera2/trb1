# Migration Guide

Historical top-level MQL paths still exist as small include shims. `tools/trb1_source_locations.py` is the canonical path map across historical Git objects, current source and staged MetaEditor files. The core engine is compared to both frozen commits after reversing only the documented relative-include path changes. Builders continue to load frozen source by its original Git path, then assemble the legacy MT5 staging structure.

Build and native fixture source paths are bridged by thin root Python wrappers in `tools/`. Monitoring implementations have canonical paths under `monitoring/`. Do not copy implementations back into compatibility paths. Preserved `checks/` packages, configs tied to evidence hashes, test fixture paths and some root tools remain compatibility exceptions; see the file manifest and validation report.
