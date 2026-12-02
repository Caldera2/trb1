# Original ORB strategy — out-of-sample tester results

**Run date:** 2026-11-27  
**Strategy/build reference:** frozen ORB_EA, installed terminal binary SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` (140,802 bytes; modified 2026-10-22 13:17:01).  
**Test interval:** 2026-10-21 00:00 through 2026-11-26 00:00 server time (21 Oct–25 Nov trading dates; end is exclusive).  
**Common settings:** M5, Every tick based on real ticks, ideal/zero-latency execution, $993 USD deposit, 1:1000 leverage, original 0.5% equity sizing, EMA filter on, one entry per session, 2% daily equity guard, original remaining preset inputs, no optimization.

## Performance results

| Symbol | Net P/L | Profit factor | Trades | Winners | Win rate | Max equity DD |
|---|---:|---:|---:|---:|---:|---:|
| EURUSD | -$14.30 | 0.72 | 22 | 9 | 40.91% | about $35.54 / 3.50% |
| GBPUSD | -$28.14 | 0.54 | 21 | 5 | 23.81% | $46.54 / 4.63% |
| USDJPY | -$23.20 | 0.60 | 21 | 6 | 28.57% | $41.20 / 4.11% |
| **Three forex runs combined** | **-$65.64** | **about 0.61** | **64** | **20** | **31.25%** | Not combined; each run used its own $993 tester account |

The combined forex figure is an arithmetic sum of three separate single-symbol tests, not a simultaneous portfolio backtest. The average loss across the three separate initial deposits was about 2.20% ($65.64 / $2,979 total starting deposits). The measured window is negative on all three pairs; it does not support a claim of positive out-of-sample performance.

Additional forex report details: EURUSD gross profit $36.37 / gross loss -$50.67; GBPUSD $32.54 / -$60.68; USDJPY $34.49 / -$57.69. Average win/loss were approximately EURUSD $4.04/-$3.90, GBPUSD $6.51/-$3.79, USDJPY $5.75/-$3.85.

## Gold and crypto disposition

| Symbol | Outcome | Interpretation |
|---|---|---|
| XAUUSD | 0 trades; balance stayed $993 | The EA produced candidate signals, but the 0.5% risk budget could not support the broker minimum 0.01 lot at the required stop distance. Example journal rejection: risk budget $4.96 versus minimum-lot SL loss $16.67. This is a valid sizing/eligibility result, not a strategy P/L sample. |
| ETHUSD | Not run to completion | Tester history synchronization did not provide the required historical data for the selected interval. Do not count as zero P/L. |
| SOLUSD | Tester ended at $993 with 0 trades; 314 M5 bars and 50,019 ticks generated | Data coverage was extremely sparse: the journal reported real ticks absent for 25 of 1,567 M1 bars and fallback tick generation. Logged spreads were 132–134 points against the preset 40-point cap. This is insufficient to judge strategy performance. |
| BTCUSD | Not run to completion | On 2026-11-27, MT5 started a history/tick download, canceled the preliminary tick download, then reported “no history data, stop testing.” No backtest result was produced. |

Crypto results are research-only and do not establish tradability on this account. No crypto P/L is included in the forex total.

## Run verification and limitations

- The MT5 tester journal confirmed completed runs for EURUSD, GBPUSD, USDJPY, XAUUSD and SOLUSD. BTCUSD stopped at the history-data stage; ETHUSD history was unavailable in its attempted run.
- The tester agent journal reported `ORB_EA.ex5` loaded at 140,824 bytes, while the installed frozen terminal binary is 140,802 bytes with the hash above. The transient tester-agent copy was not available for a hash check, so byte-for-byte identity between the installed binary and the agent-loaded copy is **not verified**. Keep this caveat with the results.
- Tests used ideal execution with no added latency/slippage model. They are historical tester observations, not a live-trading guarantee.
- No source, preset, live chart, position, or Algo Trading setting was changed in this backtest pass.

## Conclusion

The original ORB settings lost money across all three forex pairs in this short out-of-sample window. Gold did not trade because minimum-lot risk exceeded the budget. BTCUSD and ETHUSD could not be tested due to missing history, and SOLUSD's data coverage is inadequate. No strategy or code changes were made.

