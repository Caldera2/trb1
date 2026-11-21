# Clock-source observation — 26 October 2026

Read-only source check; no source, binary, input, clock or global variable was changed.

The frozen [ORB_EA source](../../ORB_EA.mq5) obtains `now=TimeCurrent()` in OnInit (line 1127) and OnTick (line 1140). OnTick passes that broker-time value to DailyReset, UpdateSessions, ManagePositions and Evaluate. ManagePositions compares it with the stored session exit time. The cutoff/retry path also calls TimeCurrent.

[MetaQuotes documents TimeCurrent](https://www.mql5.com/en/docs/dateandtime/timecurrent) as server-generated quote time, independent of the computer's time settings; inside OnTick it is the handled tick's time. Therefore PC-clock drift does **not directly move the frozen EA's 12:00 server cutoff or 17:00 server exit**. Broker connection and fresh ticks remain essential; an off or disconnected PC cannot manage exits at their due time.

The [separate equity logger](equity_logger/Equity_Logger.mq5) calls TimeGMT for its UTC column and TimeTradeServer for its broker column (line 148), and records TimeCurrent as last-quote context (line 166). Experts' printed clock is the PC's Lagos clock. Their alignment still needs independent clock evidence. Treat the approximately four-second BE difference between a broker tick and a PC-timestamped success line as a watch item, not a precise network-latency measurement while the PC is unsynchronized.

The attempted time.is comparison on 26 October is recorded as **NOT MEASURED**: navigation timed out and the browser connection ended before an offset could be read. No replacement offset or PASS was invented. Native Windows synchronization status remains a separate observation.
