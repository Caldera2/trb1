# Crypto close-only review

**Crypto classification: research only, not tradable on this account.** Current BTCUSD, ETHUSD and SOLUSD modes are CLOSEONLY. Default ETH/SOL runs stopped at spread filtering; the separately authorized ETH spread-off diagnostic reached the tester and all 120 requests were rejected with 10044. No crypto entry was allowed in that diagnostic. See [close-only review](CRYPTO_REVIEW.md).

The three-month frozen baseline and the optional spread-off diagnostic are separate. Production code/defaults stayed unchanged; the diagnostic changed only `InpSpreadFilter=false`, retaining the other 75 inputs, dates, $993 deposit, 1:1000, real ticks and magic 26021105. Its P&L is not used to judge the strategy. The original ETH preset was restored in the idle tester afterwards.

| Symbol/run | Spread blocks | EMA blocks | Weekday blocks | Minimum-lot blocks | Order requests / outcome |
| --- | --- | --- | --- | --- | --- |
| BTCUSD baseline | unavailable | unavailable | unavailable | unavailable | No EA init; three history failures |
| ETHUSD baseline | 204 | 0 | 32 | 0 | 0; spread prevented broker test |
| SOLUSD baseline | 167 | 0 | 30 | 0 | 0; spread prevented broker test |
| ETHUSD spread-off diagnostic | 0 | 83 | 32 | 0 | 120; all rejected 10044; 0 orders/deals |

The diagnostic also had one safe SL/TP-distance rejection before sending. Baseline range-coverage skips remain separate: ETHUSD 15 and SOLUSD 16. Counts are first failing checks at candidate crossings, not rejected trading days. Zero EMA/minimum-lot blocks in the baseline do not prove those later checks passed.

| Baseline checked spreads, points | Minimum | Median | Maximum | Default cap |
| --- | --- | --- | --- | --- |
| ETHUSD | 465 | 486 | 718 | 40 |
| SOLUSD | 131 | 132 | 142 | 40 |

With point 0.01, ETHUSD checked spreads were $4.65–$7.18 and SOLUSD $1.31–$1.42, against a $0.40 cap. BTCUSD has no historical candidate spread counts; its latest 6000-point quote is a current snapshot, not a backtest rejection count.

First default candidate examples, simulated broker times:

```text
2026.07.22 08:30:00   ORB [ETHUSD / 26021105] ORB|0|20260722 range high=1936.63 low=1921.31 server [2026.07.22 08:00,2026.07.22 08:30)
2026.07.22 08:40:00   ORB [ETHUSD / 26021105] PASS session weekday
2026.07.22 08:40:00   ORB [ETHUSD / 26021105] BLOCK spread points actual=485.00 max=40.00
2026.07.22 08:30:00   ORB [SOLUSD / 26021106] ORB|0|20260722 range high=78.07 low=77.51 server [2026.07.22 08:00,2026.07.22 08:30)
2026.07.22 09:05:00   ORB [SOLUSD / 26021106] PASS session weekday
2026.07.22 09:05:00   ORB [SOLUSD / 26021106] BLOCK spread points actual=133.00 max=40.00
```

First diagnostic request and the next request in that same session:

```text
2026.07.23 08:35:07   ORB [ETHUSD / 26021105] PASS session weekday
2026.07.23 08:35:07   ORB [ETHUSD / 26021105] PASS closed higher-timeframe EMA
2026.07.23 08:35:07   ORB [ETHUSD / 26021105] ORB|0|20260723 confirmed close crossing LONG
2026.07.23 08:35:07   failed market buy 0.38 ETHUSD sl: 1917.98 tp: 1956.08 [Only position closing is allowed]
2026.07.23 08:35:07   CTrade::OrderSend: market buy 0.38 ETHUSD sl: 1917.98 tp: 1956.08 [unknown retcode 10044]
2026.07.23 08:35:07   ORB [ETHUSD / 26021105] Entry attempt 1 retcode=10044 unknown retcode 10044
2026.07.23 09:50:07   ORB [ETHUSD / 26021105] PASS session weekday
2026.07.23 09:50:07   ORB [ETHUSD / 26021105] PASS closed higher-timeframe EMA
2026.07.23 09:50:07   ORB [ETHUSD / 26021105] ORB|0|20260723 confirmed close crossing LONG
2026.07.23 09:50:07   failed market buy 0.38 ETHUSD sl: 1917.98 tp: 1955.60 [Only position closing is allowed]
2026.07.23 09:50:07   CTrade::OrderSend: market buy 0.38 ETHUSD sl: 1917.98 tp: 1955.60 [unknown retcode 10044]
2026.07.23 09:50:07   ORB [ETHUSD / 26021105] Entry attempt 1 retcode=10044 unknown retcode 10044
2026.07.23 10:15:10   ORB [ETHUSD / 26021105] PASS session weekday
```

The native tester enforced close-only on ETHUSD in this diagnostic. [MetaQuotes identifies 10044 as TRADE_RETCODE_CLOSE_ONLY](https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes). BTCUSD never initialized and SOLUSD had no order attempts, so their rejection behavior is **not empirically tested**; they share the same EA path and current restriction. No claim is made that a tester always applies present-day permissions to every symbol.

| Robustness question | Observed / source evidence |
| --- | --- |
| Checks SYMBOL_TRADE_MODE before entry? | No explicit check in ORB_EA or the installed CTrade PositionOpen path. Account/terminal permissions, order-type and filling checks exist; the tester rejects the request. |
| Clear rejection log? | Numeric code retained: Entry attempt 1 retcode=10044 unknown retcode 10044. EA description is incomplete; native Trades journal spells out Only position closing is allowed. |
| Retry cap / order spam? | All 120 were attempt 1; no retry for this permanent code. At most one request per M5 signal bar; maximum seven requests in one day. These are separate fresh crossings, not 120 retries. |
| InpRetries=2 semantics | Two additional retries, at most three total attempts for listed transient codes. Generic transient exhaustion was not exercised. |
| Does definite rejection consume session slot? | No in normal observed execution: requests at 2026.07.23 08:35:07 and 09:50:07 in the same one-trade session; 32 dates had multiple requests. Persisted reservation rolls back. |
| Ambiguous outcomes | Source intentionally disables/reserves the session for TIMEOUT, PLACED or CONNECTION to avoid duplicates. No such event occurred. |
| False entries / duplicate positions? | Native report: zero orders, zero trading deals, zero trades; no Accepted lines. No duplicate requests within a signal bar. Successful-fill/reconnection paths are not tested by this rejection-only run. |

Source locations: `ORB_EA.mq5:561` retryable codes; `:638` entry permission checks; `:644` bounded retry loop; `:650` crash-safe reservation; `:661` numeric rejection log; `:668` rollback; `:716` one attempt per signal bar. Installed `Trade/Trade.mqh:303` checks order type/filling then sends, with `OrderTypeCheck` at line 1599 reading SYMBOL_ORDER_MODE rather than SYMBOL_TRADE_MODE. No code was changed.

Reporting findings: the explicit symbol-mode precheck is absent, and the EA’s human-readable decoder gives “unknown retcode 10044” at 2026.07.23 08:35:07 (and subsequent rejections). Numeric diagnostics and the native Trades message are usable; retry/slot behavior for definite close-only rejection was clean. The pre-existing sizing precision defect remains unresolved.

Current permissions allow only the three forex symbols to be considered for a future forward test. No EA was activated here. Recheck specifications immediately before starting; the current snapshot cannot establish whether the crypto restriction is temporary, permanent or account-type related. No support message was sent. Do not add crypto automatically merely because permissions reopen: retain frozen inputs and finish the missing verification and sizing correction in their own tasks.

Diagnostic evidence: [native HTML](diagnostic_spread_off/ETHUSD/ETHUSD.htm), [full agent journal](diagnostic_spread_off/ETHUSD/agent.log), [all requests](diagnostic_spread_off/ETHUSD/entry_attempts.csv), [actual input verification](diagnostic_spread_off/ETHUSD/actual_input_verification.json), [preset restoration](diagnostic_spread_off/settings_restored.json).
