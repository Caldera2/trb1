# Frozen demo forward-test package

**28 October live-demo observation is active.** The existing three forex instances are connected with Algo Trading enabled; baseline equity is 1002.24 on all three symbols and all eight installed frozen hashes match. Crypto remains CLOSEONLY. A disconnection at the session start makes the host day **NOT CLEAN**. The read-only recorder is active through 16:05 Lagos if the PC remains running. [Today's start evidence](logs/daily/2026-10-28/START_STATUS.md), [daily report](logs/daily/2026-10-28.md). No replacement official start date or automatic reboot is selected.

**27 October after-session review completed late:** **INVESTIGATE / NOT CLEAN**, zero trades, two session-overlapping logger gaps and 142 disconnected session samples. The temporary recorder stopped with the afternoon power action; the final read-only review was completed at the evening follow-up. MT5 was already running again and connected, with no position/order. All eight frozen hashes and the three native range comparisons match. [Final report](logs/daily/2026-10-27.md), [concise reconciliation](logs/daily/2026-10-27/FINAL_RECONCILIATION.json). The next scheduled pre-start session is 28 October; no replacement official start date is selected. Earlier interim paragraphs below are historical observations.

**27 October update: host NOT CLEAN; official start NOT QUALIFIED under the four-day gate.** A 3:47:46 logger gap spans the opening range, with Windows sleep/hibernate and native MT5 disconnection evidence. The three reconstructed ranges match by zero points; no trade, position or pending order was present at the interim review. The full after-session review remains due after 16:00. [Interruption report](logs/daily/2026-10-27/host_interruption.md), [qualification status](HOST_QUALIFICATION.md). Frozen files and settings remain unchanged. No replacement official start date or VPS migration has been selected.

**26 October: interrupted PRE_START session, excluded from comparisons.** User-confirmed intentional shutdown/restart left incomplete coverage. Range, first-trade sizing/protection/BE/magic and zero native costs are recorded; six baseline lines all show 994.04. [Daily report](logs/daily/2026-10-26.md), [baseline lines](logs/daily/2026-10-26/baseline_lines.txt). The earliest official start, 2 November, is conditional on the [27–30 October host gate](HOST_QUALIFICATION.md). Frozen EA/logger files and presets are unchanged; offline reporting/comparison tools record the updated decision. The ZIP is a dated delivery snapshot, not the live observation folder.

Review [MANIFEST.md](MANIFEST.md) and [SETTINGS_DIFF.md](SETTINGS_DIFF.md) first. There are three presets because MT5 stores one magic per file. All 76 inputs match each corresponding validated run except magic: **26021201 / 26021202 / 26021203** for EURUSD / GBPUSD / USDJPY. The approved presets were loaded through native dialogs during attachment and restoration; their files remain unchanged.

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

Still to verify: actual first-trade costs; final-magic ownership on each first natural trade; 26 October range against chart; real terminal restarts; continuous forward equity drawdown; and all November outcomes. The Standard commission schedule was verified as zero on 24 October. No November same-date tester baseline exists yet. The comparison tool rejects those dates until new matching data are supplied. No crypto or XAUUSD activation belongs to this package.

**22 October preparation snapshot:** the independent [equity logger](equity_logger/README.md) compiled 0 errors/0 warnings, and eight offline equity-audit checks passed before attachment. [AMENDMENTS.md](AMENDMENTS.md) records the dated P11 and commission decisions. Later attachment and restoration evidence is linked above. ORB and presets remain frozen; first natural-trade SIZING evidence is pending.
