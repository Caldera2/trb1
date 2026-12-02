# Holdout tick download was interrupted

The first Jan–June holdout attempt did **not** produce a strategy result. MT5 began a preliminary EURUSD tick-history download, reported progress through 71%, then canceled it and stopped with “no history data.” The terminal log records a brief Headway-Demo connection loss at the same time; it reauthorized immediately afterward.

The partial report displayed **54% History Quality**. MT5 defines that field as the quality of one-minute price data, including incorrect bars and gaps. It is not the percentage of real ticks. No win rate, profit, drawdown, or filter result was scored.

The failed attempt is preserved under `study/full/EURUSD/research_false/attempt_01/`. The locked Jan–June dates and strategy thresholds remain unchanged. Before retrying, request tick history in Market Watch → Symbols → Ticks → Request for EURUSD, GBPUSD, and USDJPY, or let the tester finish its download on a stable connection.

For a valid run, check both: (1) 100% MT5 History Quality for M1 price data; and (2) native Tester Journal confirmation that tick data begins on/before the test start and synchronized tick history covers the full period. The tester log must also show normal completion. A canceled download is retryable on the same dates; missing coverage after a completed download makes the study inconclusive.

References: [MT5 History Quality definition](https://www.metatrader5.com/en/terminal/help/algotrading/testing_report), [MT5 tester journal tick synchronization and quality checks](https://www.metatrader5.com/en/terminal/help/algotrading/tester_journal), [requesting tick history in Market Watch](https://www.metatrader5.com/en/terminal/help/trading/market_watch).
