# Research download retry note — 2026-11-29

- GBPUSD Jan 5–Jun 30, 2026 stayed locked; no dates or strategy parameters changed.
- GBPUSD attempt 01: tick-history download reached 53%, then the Headway connection dropped and MT5 canceled it. No strategy metrics.
- GBPUSD attempt 02: same period and settings; the tester overall `Download history` bar reached 77% before the 15-minute runner cap closed the isolated terminal. Per-month tick archive messages have separate percentages. No strategy metrics.
- Runner-only adjustment: extend the bounded terminal process timeout from 15 to 60 minutes for slow history downloads. No EA source/binary, dates, inputs, model, delay, costs, or pass rules changed. Updated runner SHA-256: 14845AEFA220659A02693CD40B897C6B5CA88B238143E547F9A7A28DE50F93C4.
- GBPUSD retry completed: both control and research-filter variants passed at 100% real ticks with tick data beginning 2026.01.05. Control: 95 trades, 19 wins, net -$110.52, after-cost -$135.86, DD 11.56%. Filter: 42 trades, 10 wins, net -$35.24, after-cost -$45.67, DD 5.02%. No order-management errors. This is partial evidence only; USDJPY and subperiods are incomplete.
- USDJPY attempt 01: tester journal showed no Headway-Demo connection at 19:31:10, synchronized at 19:31:24, began history ticks, reached 46%, then lost the Headway-Demo connection at 19:38:32 and canceled. No USDJPY metrics.
- EURUSD and GBPUSD completed cases report 100% real ticks, tick coverage begins 2026.01.05, and synchronization spans through 2026.11.25.
- Main terminal PID observed before/after the research run: 17292. No demo orders, charts, settings, or EA inputs were changed.
- Overall filter pass/fail remains undecided until the same locked USDJPY run and both subperiods complete.

- Main-terminal network log also recorded repeated Headway-Demo disconnect/re-authorize events (terminal-log timestamps 16:01, 16:18, 16:22, 16:24, 17:12, 17:16, 17:46, 18:36, and 18:41 on 2026-11-29). This confirms the remaining blocker is feed stability, not strategy behavior or missing chart data. Hold more history retries until the connection is stable.


- User-provided MT5 Symbols > USDJPY > Ticks screenshot shows 18,797,638 ticks received from 2026.01.05 through 2026.07.01 in the main Headway-Demo terminal. This confirms broker-side history is available for the locked period. The portable research terminal still needs to synchronize its own cache; retry the identical test and verify its own journal coverage.


## Final score (2026-11-29)

The three-symbol full holdout and both subperiods completed. Preregistered outcome: FAIL. Full portfolio: 277 control trades / 224 candidate trades; after-cost net -.79 / -.60; win rate 19.13% / 19.64% (+0.51 pp). Half 1 candidate win rate was lower (18.02% vs 18.98%). The candidate was not deployed. See FINAL_RESULTS.md and summary.json.

