# Repository Map

| Path | Purpose | State |
|---|---|---|
| `src/mql5/` | Canonical core EA and engine modules | Frozen behavior; include-only paths were adapted |
| root `ORB_*.mq5` / `ORB_*.mqh` | Historical include/build entry points | Thin compatibility shims |
| `experiments/forward_demo/` | Forward adapter and named independent route | Experimental only; default disarmed |
| `monitoring/` | Forward supervisor, collectors and reports | Run-time data remains private |
| `tools/build/` | Canonical MetaEditor builders | Root CLI shims retained |
| `tools/` | Research, operations and shared compatibility tools | Some legacy tools remain at original paths |
| `tests/` | Offline Python tests and native fixtures | Flat paths retained where builders depend on them |
| `checks/` | Historical research, validation, and registered evidence | 6,734 files retained at original paths; no bulk moves |
| `docs/` | Current architecture, operations and developer guidance | New entry-point documentation |
| `research/` | Searchable index for registered/archived studies | Evidence remains in original `checks/` packages |
| `.github/` | Repository templates and offline CI | Never connects to MT5/account |

See [the repository audit](../REPOSITORY_AUDIT.md) and [the relocation manifest](../FILE_RELOCATION_MANIFEST.json).
