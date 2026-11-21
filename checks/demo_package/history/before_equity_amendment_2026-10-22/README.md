# Frozen demo forward-test package

**Prepared for review; no chart attached and no EA started.** Reference EA SHA-256: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`, **140,802 bytes**, MT5/MetaEditor **6230**. The retired aa42 preflight is in `history/aa42_preflight/` and is excluded from the delivery ZIP.

Review [MANIFEST.md](MANIFEST.md) and [SETTINGS_DIFF.md](SETTINGS_DIFF.md) first. There are three presets because MT5 stores one magic per file. All 76 inputs match each corresponding validated run except magic: **26021201 / 26021202 / 26021203** for EURUSD / GBPUSD / USDJPY. No terminal settings were loaded or edited.

| File | Use |
| --- | --- |
| [SETUP_CHECKLIST.md](SETUP_CHECKLIST.md) | One-page setup and clock/commission checks, after review |
| [LOGGING_AUDIT.md](LOGGING_AUDIT.md) | L1–L4 closure and remaining silent cadence |
| [DAILY_EXPORT.md](DAILY_EXPORT.md) | Exact manual trade export instructions, field sources, automated offline Experts split |
| [COMPARE.md](COMPARE.md) | Date-matched comparison script and fresh November tester requirements |
| [PASS_FAIL.md](PASS_FAIL.md) | Mechanics rules frozen before the demo |
| [RESTART_PLAN.md](RESTART_PLAN.md) | Natural-condition restart schedule and final magics |
| `logs/PRE_START_2026-10-26_to_2026-11-01.csv` | Separate restart results; all live cases currently unexercised |
| `logs/OFFICIAL_from_2026-11-02.csv` | Official observations only, from 2 November |
| `logs/DAILY_MECHANICS_REVIEW.csv`, `logs/EQUITY_OBSERVATIONS.csv` | Evidence and equity monitoring sheets |
| `templates/daily_trades.csv` | Daily normalized trade/status ledger schema |
| `baseline/` | Saved 137-trade July–October reference plus source tables and journals |

The frozen binary reproduced **EURUSD 47 / +$50.15, GBPUSD 49 / −$27.16, USDJPY 41 / +$61.24**, total **137 / +$84.23**, and passed the **122-check retained-state restart harness**. Evidence copies are in `evidence/`. These are historical validation fingerprints, with zero commission in the tester, not forward-test results.

Daily trade extraction is a documented manual process; the included Python tools split Experts logs and compare normalized ledgers offline. They do not connect to MT5 or place orders. Missing signal/quote/exit-reference evidence remains blank and marked INVESTIGATE. Market-close execution slippage cannot be recovered from the frozen EA's close line alone.

Still to verify manually: account commission schedule and actual costs; final-magic ownership on each first natural trade; 26 October range against chart; real terminal restarts; continuous forward equity drawdown; and all November outcomes. No November same-date tester baseline exists yet. The comparison tool rejects those dates until new matching data are supplied. No crypto or XAUUSD activation belongs to this package.
