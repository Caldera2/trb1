# BTCUSD: EXCLUDED from this validation attempt

<!-- crypto-addendum -->
**Research only, not tradable on this account.** Latest trade mode: CLOSEONLY. No initialized BTC test exists. See [crypto review](../CRYPTO_REVIEW.md).

<!-- end-crypto-addendum -->

Native history preparation did not provide usable real-tick data after the recorded attempts; the EA never initialized. This is a data-collection exclusion for this validation attempt, not proof that the broker has no historical data. **This is not a completed zero-trade backtest.** No native HTML, simulated opening order or deal exists. Header-only CSV exports mark unavailable results. The exact symbol remains in the fixed basket without a substitute.

Requested settings were the frozen ORB_EA, magic 26021104, M5 real ticks, 22 July–20 October inclusive, $993 USD, 1:1000, defaults except magic/verbosity 2. The EA never initialized, so native actual-input verification and every order-mechanics check are **NOT EXERCISED**. Saved presets/configs document attempted settings. No filter rejection counts can be inferred.

History attempts (native wall-clock log times; full segments are retained):

- [attempt_1_preload_timeout](attempt_1_preload_timeout/): PF	0	20:33:09.036	Tester	BTCUSD: preliminary downloading of M1 history stopped due to timeout; RR	3	20:33:09.036	Tester	BTCUSD: no history data from 2026.07.22 00:00 to 2026.10.21 00:00; CQ	3	20:33:09.036	Tester	no history data, stop testing
- [attempt_2_history_failure](attempt_2_history_failure/): CR	0	20:54:42.240	Tester	BTCUSD: preliminary downloading of history ticks canceled; ND	3	20:54:42.240	Tester	no history data, stop testing
- [attempt_3_history_failure](attempt_3_history_failure/): EL	0	23:26:12.477	Tester	BTCUSD: history check timeout; HS	3	23:26:12.477	Tester	BTCUSD: no history data from 2026.07.22 00:00 to 2026.10.21 00:00; MR	3	23:26:12.477	Tester	no history data, stop testing

**Current broker permission is CLOSEONLY:** this exact symbol is visible and quoted, but new forward positions cannot be opened on this account. It is a separate restriction from the failed historical download. No permission override or live/demo EA activation occurred.

| Specification / current read-only estimate | Value |
| --- | --- |
| Digits / point / tick size | 2 / 0.01 / 0.01 |
| Tick value profit / loss USD | 0.01 / 0.01 |
| Contract / min / step / max lots | 1.0 / 0.01 / 0.01 / 100.0 |
| Stops / freeze points | 0 / 0 |
| Calculation mode / margin currency | 5 / BTC |
| Minimum-lot buy / sell margin USD | 2.54 / 2.54 |
| Minimum-buy notional USD / required margin % | 846.8531 / 0.2999339554876755 |
| Current spread points / default cap | 6000.0 / 40 |

Forty broker points equals 0.4 price units. The current spread is a snapshot, not evidence of historical rejection counts. Mode 5 ignores headline account leverage; separate symbol margin rates may apply. Estimates and timestamps are in `sizing_margin_example.json`.

The cap is 0.144% of the median complete sampled test-period bar range (277.58000); this is a four-date diagnostic sample, not a completed full-period EA range distribution.

No verified bar-range diagnostic was available; range timing remains unverified for this symbol.


**Bar-only sizing illustration, not an observed signal or trade:** 2026-07-22 SERVER 08:00–08:30 high 66365.61, low 66027.2. Hypothetical buy at high + the unchanged 10-point breakout buffer (66365.71); full-range SL 66027.2, 2R target 67042.73. Minimum-lot native cash-loss estimate $3.39; $4.965 budget gives 0.01464602 raw lots, 0.01 downward-rounded. Sizing alone fits; all other checks remain untested. Spread, historical executable Ask, EMA, permissions and margin admission are not established by this example.

Trading-day count, real-tick quality, filter counts, lot distribution, ten samples, profit statistics, SL/TP, BE, time exits, rollover/swap and execution retcodes are **unavailable**. No result is treated as a flat-return contribution or evidence of low correlation. Retry history availability separately with unchanged parameters before forward-testing this symbol.
