# Demo activation — 16 November 2026

**Result: the frozen EURUSD, GBPUSD and USDJPY instances are enabled; the first natural EURUSD demo entry has been accepted. BTCUSD, ETHUSD and SOLUSD remain unavailable for new positions because the broker still specifies Close only.**

The user authorized fixes across the basket and continuation of demo trading. The changes applied were a USDJPY chart restoration from M15 to M5, global Algo Trading activation, and saving the resulting layout as a new dated profile. No strategy source, binary, include, preset, risk limit, filter or Windows security policy changed. MT5 remained PID **17068**; no terminal restart or manual order was issued.

## Broker permission check

All six specifications were read directly from the running Headway-Demo Symbols dialog. Full native table contents and observation times are in [symbol_specifications.json](symbol_specifications.json).

| Symbol | Current broker Trade setting | Demo action |
| --- | --- | --- |
| EURUSD | Full access | Frozen EA enabled |
| GBPUSD | Full access | Frozen EA enabled |
| USDJPY | Full access | Frozen EA enabled; chart restored to M5 |
| BTCUSD | Close only | No new instance activated; new positions unavailable |
| ETHUSD | Close only | No new instance activated; new positions unavailable |
| SOLUSD | Close only | No new instance activated; new positions unavailable |

No symbol substitution, spread-filter change or attempt to work around the broker restriction was made.

## Applied changes and verification

- **09:17:38 Lagos:** USDJPY initialized on M5 with magic **26021203** and explicit broker offset **120 / ORB_DST_EU** after the chart-period correction.
- **09:22:27.464 Lagos:** the native MT5 Algo Trading command enabled automated trading. Both Journal and Experts print `automated trading is enabled`. Earlier accessibility and keyboard attempts did not produce a verified activation; an offscreen/minimized-window readback remained Off even after the successful command. Restoring the window and obtaining a fresh readback resolved the uncertainty. At the later checks the switch was already On, so it was not toggled again.
- **09:29:50 Lagos:** saved a new profile, **ORB_Forward_Frozen_20261116_active**, containing 46 chart files and exactly **four attached programs**: three ORB EAs and the USDCAD equity logger. The earlier profiles were not overwritten or loaded.
- **09:30:25 Lagos:** inspected the newly saved native chart files. All **228/228 inputs** match the three frozen presets, with no extra inputs, all three EA charts M5 and each expert permission `expertmode=1`. [Saved profile evidence](saved_profile.json).
- **09:31:02 Lagos:** Algo Trading still **On**. The equity recorder's **09:30:34 Lagos** sample shows the account connected, **one position**, balance **1108.90**, equity **1107.82**, and used margin **6.61**. These values are a timestamped observation and will change as price moves. [Snapshot](post_activation_snapshot.json).

| Instance | Magic | Signal/chart timeframe | Risk | EMA | Daily loss limit | Session entry cap |
| --- | ---: | --- | --- | --- | --- | --- |
| EURUSD | 26021201 | M5 / M5 | 0.5% equity | H1 EMA 200 on | 2% | 1 |
| GBPUSD | 26021202 | M5 / M5 | 0.5% equity | H1 EMA 200 on | 2% | 1 |
| USDJPY | 26021203 | M5 / M5 | 0.5% equity | H1 EMA 200 on | 2% | 1 |

Loss-streak halt 3, spread cap 40 points, weekday filtering, opposite-range SL, 2R target, break-even at 1R and the 17:00 broker hard exit remain the validated values. Entry cutoff remains 12:00 broker, **11:00 Lagos**; hard exit is **16:00 Lagos**. This activation does not qualify the interrupted session for the official forward-test count.

Installed `ORB_EA.ex5` was rehashed after activation and remains **4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27**. No compile or tester run was necessary for these terminal controls. The Python connector remains blocked by Smart App Control; the native MQL5 EA does not require that connector, and it demonstrably submitted the entry below.

## First natural entry

At **09:29:59 Lagos**, the EURUSD instance logged weekday, spread and EMA passes, a closed-candle SHORT crossing, then:

```text
SIZING budget=5.54450000 final_volume=0.06000000 native_SL_loss=5.52000000 entry=1.10122 SL=1.10214 currency=USD
Accepted ORB|0|20261116 SELL entry=1.10123 SL=1.10214 TP=1.09938 lots=0.06000000
Recovered position 1476233116 original risk=0.00091
ORB EURUSD OPEN SHORT entry=1.10123 fill=1.10123 SL=1.10214 TP=1.09938 lots=0.06000000
```

The full logs are preserved in [experts_after_activation.log](experts_after_activation.log) and [terminal_after_activation.log](terminal_after_activation.log).

Planned native SL loss **5.52 USD** is below the **5.5445 USD** budget. The TP is exactly 2R from the intended pre-send quote: `1.10122 - 2 * (1.10214 - 1.10122) = 1.09938`. The accepted fill is one point better for the short than that quote. Both SL and TP are present in the EA's accepted result, and the subsequent logger sample confirms one open position. A current Python API enumeration was unavailable; Trade-tab cell text was not exposed by Windows accessibility, so no extra field-level position readback is claimed.

GBPUSD and USDJPY are enabled to evaluate fresh qualifying signals; no entry on either is claimed as of the final snapshot. No order was manufactured to increase the trade count. Break-even and exit behavior on this new EURUSD position remain to be observed.

## Reversal

With the account flat, the global switch can be disabled through MT5's Algo Trading control. Do not switch it off merely to end this audit while a position is open: the enabled EA manages break-even and time exits. The original saved profiles remain available; no automatic profile switch or terminal restart was tested here.
