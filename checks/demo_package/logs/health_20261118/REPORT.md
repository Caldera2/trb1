# Automatic-entry check — 18 November 2026

Observation: **09:50 Lagos**, demo account **5636781 / Headway-Demo**.

**Finding: Algo Trading is On. The logs show normal signal filtering, with no entry attempt or execution rejection recorded today through this observation.** This does not establish that every historical candle was processed during connection gaps.

## Current evidence

- MT5 PID **13000** is running. The native Algo Trading toggle was read as **On** after bringing the main window into view.
- Today's Journal confirms successful loading of EURUSD M5, GBPUSD M5, USDJPY M5 and the USDCAD equity logger. The account was authorized and trading enabled by the broker.
- All three EAs logged today's nonzero equity baseline of **$1,105.54** and completed opening ranges for **08:00–08:30 broker time**.
- The latest collected logger row is **09:49:39 Lagos / 10:49:39 broker**, connected **1**, positions **0**, margin **0**, balance and equity **$1,105.54**. It is a timestamped sample, not a promise that the account stays flat.
- The installed binary remains **140,802 bytes**, SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`.
- The current saved startup profile has **228/228 input values matching** the frozen presets: signal/chart M5, risk **0.5%**, EMA filter **On**, daily limit **2%**, entry cap **1 per session**, final magics **26021201–26021203**. This is saved-profile evidence supported by today's initialization log; no live Inputs-dialog enumeration is claimed. The foreground GBPUSD H1 window is an additional chart and does not establish that the EA's M5 signal timeframe changed.

## Why no entry is shown

| Pair | Evidence in today's Experts log |
| --- | --- |
| EURUSD | Range high **1.09828**, low **1.09777**; no subsequent filter evaluation, confirmed crossing or order attempt logged through the snapshot. |
| GBPUSD | Range high **1.31939**, low **1.31881**; no subsequent filter evaluation, confirmed crossing or order attempt logged through the snapshot. |
| USDJPY | Range high **159.365**, low **159.240**; at **09:34:59 Lagos**, weekday and spread checks passed, then **`BLOCK closed higher-timeframe EMA`**. Actual spread **10 points**, cap **40**. |

The installed source checks a fresh closed-M5 crossing, rather than entering simply because price is already outside the range. No-crossing candles can be silent. Therefore the absence of EURUSD/GBPUSD entry lines does not, by itself, prove the candles never crossed; this check did not export and independently reconstruct today's candles.

Installed source references: `ORB_EA.mq5` lines **751–798** implement fresh crossings and filters; lines **716–718** log unavailable trading permission. No `Trading permission unavailable`, sizing rejection, entry retcode, accepted entry or halt is present in today's collected Experts log. Entries require all filters to pass before **12:00 broker / 11:00 Lagos**. No entry is guaranteed before that cutoff.

## Connectivity limitation

The Journal records **six connection losses** at **09:19:04, 09:19:36, 09:20:47, 09:20:59, 09:23:28 and 09:24:57 Lagos**. The last was followed by authorization at **09:25:00** and synchronization at **09:25:01**. The recent logger row is connected. A gap could prevent timely signal processing; these logs do not identify a particular missed trade caused by those gaps. An unbroken session cannot be claimed.

Crypto instances are absent from this frozen profile. Their most recent specification check was on **16 November**, when BTCUSD, ETHUSD and SOLUSD were Close only. Their current trade modes were not rechecked in this audit.

## Actions

Restored the main MT5 window from minimized to maximized to verify the visible toggle. Collected read-only evidence into this workspace. **No Algo toggle, orders, chart inputs, profile, source, binary, preset, risk setting or Windows security setting was changed. No MT5 restart or compile was performed.** No strategy repair is justified by the collected evidence.

Evidence: [snapshot.json](snapshot.json), [Experts](experts_snapshot.log), [Journal](journal_snapshot.log), [recent equity rows](recent_equity_rows.csv). The collector reads terminal files and accessibility state and only writes into this report directory.
