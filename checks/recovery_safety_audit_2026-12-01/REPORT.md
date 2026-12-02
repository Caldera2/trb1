# Recovery safety-close audit — 1 December 2026

## Finding and confidence

**Verified:** 18 of 287 frozen-control accepted positions were closed with `original risk/session cannot be recovered safely` (EURUSD 7/99, GBPUSD 4/98, USDJPY 7/90). These are implementation/reconciliation exits, not normal stop, target or session exits. Their position IDs match the original frozen journals and the complete core logs from the exact-parity control runs. This is not a new backtest or a change to the reports.

Every affected position had a positive original order SL and a previously logged complete range. None has a normal `Recovered position` or `OPEN` notification in the complete reviewed log. Every one was accepted one second after its signal log; all other 269 accepted positions have both normal recovery and OPEN messages. Three GBPUSD counterexamples also cross the second boundary and recover normally. Therefore a next-second acceptance is not sufficient by itself to cause failure.

**Probable, not proven:** a successful but incomplete history refresh clears the dirty flag before the entry can be reconciled, leaving RecoverPosition without the original entry order's SL. The actual callback clock, selected history content, getter return errors and record index were not logged. Do not state that all 18 were caused by stale TimeCurrent or that a proposed patch fixes their historical outcomes until reproduced with suitable instrumentation.

## July 25 timeline and worktree difference

Frozen EURUSD position28:

- 08:30:01 broker: complete range high1.17424/low1.17373.
- 08:40:02: filters passed; LONG crossing; budget4.86775, volume0.06, planned native loss4.38, quote1.17446, SL1.17373, TP1.17592.
- 08:40:03: buy fill1.17446 and Accepted line. No recovery/OPEN line follows.
- 08:40:08: recovery failure triggers SAFETYCLOSE at1.17441, price P/L -$0.30 (0.06 lot).

The dedicated July worktree-baseline and retry-draft tests have the same entry and failure. Their current-worktree `InpHoldLosingToSL=true` default holds the protected loser at08:40:08 and closes at08:40:16 after the quote recovers, at1.17447 (+$0.06). That is why their 16-trade equality is **worktree-versus-draft parity, not frozen parity**. The signal-data retry draft did not address this recovery weakness. The current source and frozen binary differ; do not merge their validation claims.

## Source trace

Current workspace ORB_EA.mq5 (preserved):

1. `RefreshHistory`, lines220–285, selects `[0, now]`, rebuilds entry records from selected deals, then sets `g_history_ok=true; g_dirty=false`. Success of the history API does not establish that the transaction prompting refresh was included.
2. `OpenTrade`, lines738–762, reserves the trade and logs Accepted after synchronous request success. It does not save the original position risk/exit metadata there; that depends on subsequent reconciliation.
3. `OnTradeTransaction`, lines1230–1247, handles only nonzero DEAL_ADD events, marks dirty, then calls `RefreshHistory(TimeCurrent())`. If the refreshed records lack the deal's position, its `r<0` return does not restore dirty state. The handler also does not test success of the relevant property getters.
4. `OnTick`, lines1208–1220, refreshes history only when dirty. `ManagePositions` calls RecoverPosition, and a false result requests a safety-close (line1037).
5. `RecoverPosition`, lines902–948, returns cached R/E only when both exist. Otherwise its original SL comes from the entry order referenced by a ledger record. If no record exists or the order SL cannot be read, rebuilding a range/window does not repair `original_sl`; the function still returns false. The range fallback is deliberately insufficient to invent an original stop after a possible BE/trailing change.

The frozen source contains the same core path: RefreshHistory218–283, RecoverPosition853–900, ManagePositions976, OnTick1138–1150 and OnTradeTransaction1160–1177. The worktree adds protected-loser holding, which changes when a requested safety-close is actually sent.

## API evidence and an alternative failure path

TimeCurrent represents the last known quote time; inside OnTick it is the handled tick's timestamp. It is not a documented guarantee of the newest execution timestamp available during every callback. This makes an execution after the supplied history end a plausible hypothesis. [MetaQuotes TimeCurrent reference](https://www.mql5.com/en/docs/dateandtime/timecurrent).

HistorySelect builds order/deal lists for the requested server-time interval. A successful call therefore needs an application-level completeness check for the transaction being processed. Selecting one deal with HistoryDealSelect resets the deal list, so a draft using that method must rebuild/preserve the full ledger before iterating it. [MetaQuotes HistorySelect](https://www.mql5.com/en/docs/trading/historyselect), [HistoryDealSelect](https://www.mql5.com/en/docs/trading/historydealselect).

Transaction arrival order is not guaranteed, and terminal account state can continue changing while a transaction handler runs. A visible entry deal with its original order still unavailable is a separate plausible failure path: a fix checking only `RecordIndex` might miss it. [MetaQuotes OnTradeTransaction reference](https://www.mql5.com/en/docs/event_handlers/ontradetransaction). The boolean property-getter overloads allow explicit success checks rather than treating a returned numeric value as proof of availability. [HistoryOrderGetDouble](https://www.mql5.com/en/docs/trading/historyordergetdouble), [HistoryDealGetInteger](https://www.mql5.com/en/docs/trading/historydealgetinteger).

These documented API semantics support tests to run; they do not prove which state existed in these 18 historical callbacks.

## Required reproduction and limits

The peer owns an isolated fault-injection harness; this chat performs read-only analysis only. It should distinguish: selected history ending before the entry; selected history including the entry but not its original order/SL; complete history on a later tick; same-second and next-second success; getter errors; missing original SL; restart with an already moved stop; no duplicate entries; and protection retained while reconciliation is pending. Do not remove safety-close protection or blindly derive original risk from a current BE stop.

A mock can establish the code's response to a synthetic state, not prove that state caused the saved native events. A bounded, reviewed reconciliation fix needs full native regression and restart/protection checks, and another comparison of entry variants after the corrected execution behavior. The earlier entry screens remain correctly rejected under the implementation tested; they are not clean evidence about a strategy with this issue corrected. No improved profit or counterfactual trade outcome is inferred from removing these exits.

Files: OBSERVATIONS.md lists all18 and the3 counterexamples; evidence.json preserves exact lines/order/deal records; audit.py independently rebuilds them. No production source, terminal, chart, account, scanner or order changed during this audit.

## Addendum: July 25 native reproduction

The follow-up single-day comparison now directly reproduces the stale history-bound mechanism for one EURUSD case: at the 08:40:03 accepted deal, `RefreshHistory` selected only through 08:40:02; the deal lookup failed with error 4755, returned position ID 0, and yielded record index -1 even though the history refresh returned success. The logging-only build matched the uninstrumented worktree baseline's orders and deals exactly. The combined experimental draft recovered this position on the next tick, but its delayed-original-order-SL and repeated-incomplete-history paths remain unresolved. See [DETAIL_REVIEW.md](DETAIL_REVIEW.md) for test inputs, evidence, and limits. This changes confidence from a general hypothesis to a **confirmed mechanism for this one reproduced case**; it does not establish the cause of the other 17 historical events or make the draft production-ready.

A follow-on queue candidate now persists unresolved deal tickets, replays delayed notifications, builds a checked temporary ledger, defers persistent streak halts until reconciliation succeeds, and uses an explicit tester/live clock helper. The latest reviewed source is `ccc4bfbb…8861e1`; its saved compile reports zero errors and warnings. Its extracted-function MQL harness passed 16/16 assertions and its full-EA single-day July 25 test recovered and exited through broker SL without a safety close. Full callback/restart and three-symbol regression are outstanding. Earlier source findings and their corrections are recorded in [QUEUE_SOURCE_REVIEW.md](QUEUE_SOURCE_REVIEW.md). Client restoration after the authorized tests was incomplete; [RUNNER_LIFECYCLE_REVIEW.md](RUNNER_LIFECYCLE_REVIEW.md) separates the focused test passes from that operational failure.

The later [July operational review](JULY_OPERATIONAL_REVIEW.md) confirms a matched EURUSD month with the same 16 entries and only the explained July 25 exit change (-$0.12 net effect). GBPUSD fails the real-tick data gate (0%/3% and unequal ticks); USDJPY has no result after the disk guard stopped its history download. The scanner was recovered with explicit main-terminal binding, but the exited synthetic trade monitor was not rearmed. No complete three-pair validation or strategy improvement is established.
