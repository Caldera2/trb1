# Current versus frozen EA inputs — 12 November 2026

Native input-dialog snapshots are compared with the original frozen `.set` files. Each symbol has 77 live inputs; the frozen sets have 76. `<absent>` means the frozen build did not contain that input. The full 231-row CSV is `input_comparison_2026-11-12.csv`.

| Input | EURUSD frozen | EURUSD live | GBPUSD frozen | GBPUSD live | USDJPY frozen | USDJPY live |
|---|---:|---:|---:|---:|---:|---:|
| InpATRPeriod | 14 | 14 | 14 | 14 | 14 | 14 |
| InpAlerts | false | false | false | false | false | false |
| InpBreakEven | true | true | true | true | true | true |
| InpBreakEvenR | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| InpBrokerDST | 1 | 1 | 1 | 1 | 1 | 1 |
| InpBrokerUTCMinutes | 120 | 120 | 120 | 120 | 120 | 120 |
| InpBufferATR | 0.10 | 0.1 | 0.10 | 0.1 | 0.10 | 0.1 |
| InpBufferMode | 0 | 0 | 0 | 0 | 0 | 0 |
| InpBufferPoints | 10 | 10.0 | 10 | 10.0 | 10 | 10.0 |
| InpCutoffA | 12:00 | 12:00 | 12:00 | 12:00 | 12:00 | 12:00 |
| InpCutoffB | 12:00 | 12:00 | 12:00 | 12:00 | 12:00 | 12:00 |
| InpDeviationPoints | 20 | 20 | 20 | 20 | 20 | 20 |
| InpEMAFilter | true | false | true | false | true | false |
| InpEMAPeriod | 200 | 200 | 200 | 200 | 200 | 200 |
| InpEndA | 17:00 | 17:00 | 17:00 | 17:00 | 17:00 | 17:00 |
| InpEndB | 16:00 | 16:00 | 16:00 | 16:00 | 16:00 | 16:00 |
| InpExitTime |  |  |  |  |  |  |
| InpFixedLots | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 |
| InpFriday | true | true | true | true | true | true |
| InpGapFilter | false | false | false | false | false | false |
| InpGapMaxATR | 0.50 | 0.5 | 0.50 | 0.5 | 0.50 | 0.5 |
| InpHardExit | true | true | true | true | true | true |
| InpHoldLosingToSL | <absent> | true | <absent> | true | <absent> | true |
| InpMagic | 26021201 | 26021201 | 26021202 | 26021202 | 26021203 | 26021203 |
| InpManualBlackouts |  |  |  |  |  |  |
| InpMaxConsecutiveLosses | 3 | 3 | 3 | 3 | 3 | 3 |
| InpMaxDailyLoss | 2.0 | 0.0 | 2.0 | 0.0 | 2.0 | 0.0 |
| InpMaxSpreadPoints | 40 | 40.0 | 40 | 40.0 | 40 | 40.0 |
| InpMaxTrades | 1 | 0 | 1 | 0 | 1 | 0 |
| InpMonday | true | true | true | true | true | true |
| InpNewsAfterMinutes | 30 | 30 | 30 | 30 | 30 | 30 |
| InpNewsBeforeMinutes | 30 | 30 | 30 | 30 | 30 | 30 |
| InpNewsCurrencies |  |  |  |  |  |  |
| InpNewsFilter | false | false | false | false | false | false |
| InpPanel | true | true | true | true | true | true |
| InpPartial | false | false | false | false | false | false |
| InpPartialPercent | 50.0 | 50.0 | 50.0 | 50.0 | 50.0 | 50.0 |
| InpPartialR | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| InpPush | false | false | false | false | false | false |
| InpRangeFilter | false | false | false | false | false | false |
| InpRangeMaxATR | 0.80 | 0.8 | 0.80 | 0.8 | 0.80 | 0.8 |
| InpRangeMinATR | 0.05 | 0.05 | 0.05 | 0.05 | 0.05 | 0.05 |
| InpRangeMinutes | 30 | 30 | 30 | 30 | 30 | 30 |
| InpRetries | 2 | 2 | 2 | 2 | 2 | 2 |
| InpRetryDelayMs | 200 | 200 | 200 | 200 | 200 | 200 |
| InpRiskPercent | 0.5 | 0.45 | 0.5 | 0.45 | 0.5 | 0.45 |
| InpSaturday | false | false | false | false | false | false |
| InpSessionA | true | true | true | true | true | true |
| InpSessionB | false | false | false | false | false | false |
| InpSignalTF | 5 | 5 | 5 | 5 | 5 | 5 |
| InpSizing | 0 | 0 | 0 | 0 | 0 | 0 |
| InpSpreadFilter | true | true | true | true | true | true |
| InpStartA | 08:00 | 08:00 | 08:00 | 08:00 | 08:00 | 08:00 |
| InpStartB | 09:30 | 09:30 | 09:30 | 09:30 | 09:30 | 09:30 |
| InpStopATR | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 | 1.5 |
| InpStopMode | 0 | 0 | 0 | 0 | 0 | 0 |
| InpSunday | false | false | false | false | false | false |
| InpTargetMode | 0 | 0 | 0 | 0 | 0 | 0 |
| InpTargetR | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |
| InpTargetRange | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |
| InpThursday | true | true | true | true | true | true |
| InpTouchEntry | false | false | false | false | false | false |
| InpTrailATR | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| InpTrailRange | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| InpTrailing | 0 | 0 | 0 | 0 | 0 | 0 |
| InpTrendTF | 16385 | 16385 | 16385 | 16385 | 16385 | 16385 |
| InpTuesday | true | true | true | true | true | true |
| InpVWAPFilter | false | false | false | false | false | false |
| InpVerbosity | 2 | 2 | 2 | 2 | 2 | 2 |
| InpVolatilityDays | 60 | 60 | 60 | 60 | 60 | 60 |
| InpVolatilityFilter | false | false | false | false | false | false |
| InpVolatilityHigh | 90 | 90.0 | 90 | 90.0 | 90 | 90.0 |
| InpVolatilityLow | 10 | 10.0 | 10 | 10.0 | 10 | 10.0 |
| InpWednesday | true | true | true | true | true | true |
| InpWeekdayFilter | true | true | true | true | true | true |
| InpZoneA | 0 | 0 | 0 | 0 | 0 | 0 |
| InpZoneB | 3 | 3 | 3 | 3 | 3 | 3 |
