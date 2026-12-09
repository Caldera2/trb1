# Tools Index

Canonical high-use modules are grouped as follows:

- `tools/build/`: forward-demo, V4.1 and V4.2 builders and research-observer builder.
- `monitoring/supervisor/`: forward run supervisor and account/calendar/risk controls.
- `monitoring/collectors/`: attributable account/deal collection.
- `monitoring/reports/`: daily and cumulative forward-demo reporting.
- `tools/trb1_source_locations.py`: authoritative historical/canonical/generated source path map.
- Remaining `tools/*.py` entry points are retained in place because existing workflows import or invoke those literal paths. Seven old builder/monitor paths are wrappers with no business logic; their implementations are not duplicated.

All generated outputs belong under `.validation/` or private external paths.
