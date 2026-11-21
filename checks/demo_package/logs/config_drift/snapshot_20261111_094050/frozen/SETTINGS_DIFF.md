# Frozen settings comparison

All **76 inputs per symbol** were compared with the actual accepted attempt-2 tester preset: **228 comparisons, 225 identical values, 3 approved magic changes**.

| Preset | Validated magic | Final demo magic | Other differences |
| --- | --- | --- | --- |
| settings/ORB_EURUSD_DEMO.set | 26021101 | 26021201 | None |
| settings/ORB_GBPUSD_DEMO.set | 26021102 | 26021202 | None |
| settings/ORB_USDJPY_DEMO.set | 26021103 | 26021203 | None |

MT5 has one InpMagic value per preset. These are three variants of the same frozen configuration. Load the matching symbol file. UTF-16 BOM and every other original byte are preserved.

Independent source-default comparison: all values match source defaults except the approved identity and verbosity overrides. Source defaults are magic 26021001 and verbosity 1; validated/demo verbosity is **2**. No source defaults were edited.

Sizing=0 (equity risk), RiskPercent=0.5; M5 closed candles; Session A SERVER 08:00–08:30, cutoff 12:00, end 17:00; BrokerUTCMinutes=120 standard with EU DST=1; empty ExitTime falls back to 17:00. EMA/spread/weekday filters remain on; spread maximum remains 40 points. Stops use the opposite range boundary; TP is 2R; BE is 1R; partial/trailing are off.

[Every input comparison](SETTINGS_DIFF.csv). The presets were created in this package only; no terminal input or chart was changed.
