# Restart and re-attachment review

Normal restart recovery is covered by the code when the same account, symbol, magic and inputs are retained, terminal globals are preserved, and broker history is available. The dedicated tester simulation passed **68 assertions with zero failures**. It exercised the actual EA initialization, history reconstruction and manager code, with test-only memory resets and explicitly injected prior-halt latches. It does not establish behavior during a real Windows/terminal outage.

## Initialization and persistence path

1. [OnDeinit, ORB_EA.mq5:1105](../../ORB_EA.mq5:1105) flushes terminal globals, releases indicators and removes the EA's display objects. It does not remove normal live risk/session state or broker SL/TP.
2. [OnInit:1021](../../ORB_EA.mq5:1021) validates inputs/symbol increments, constructs a namespace from account/server, symbol and magic, configures trade execution, and creates indicators. Normal live initialization preserves that namespace. Tester initialization deliberately uses a separate `T` namespace and clears it for a fresh independent test.
3. [DailyReset:285](../../ORB_EA.mq5:285) loads the broker-date equity baseline (`E`), halt latch (`H`) and persisted halt cause (`HC`). If today's equity baseline is absent, it captures current account equity. A new broker day loads that day's flags rather than carrying yesterday's halt forward.
4. [RefreshHistory:217](../../ORB_EA.mq5:217) finds opening deals owned by this symbol/magic, groups stable position IDs, recovers original entry orders/session tags, and sums entry/exit volume, actual entry fills and round-trip P/L including fees. Closing deals can be broker/manual closes of an owned position. Consecutive losses are reconstructed in final-close order for the current broker day; reaching the limit latches the halt even if a later completed trade is profitable.
5. [SessionTrades:305](../../ORB_EA.mq5:305) counts opening round trips by session tag, with a time fallback for missing/truncated comments, then takes the maximum with the saved conservative trade reservation (`C`). [UpdateSessions:326](../../ORB_EA.mq5:326) restores the consumed signal bar (`A`), rebuilds the schedule/range when eligible, and assigns waiting/building/armed/in-trade/done state.
6. [OnInit:1021](../../ORB_EA.mq5:1021) sets the current signal-bar marker before returning. An attachment does not replay a confirmation that preceded the attachment.
7. [OnTick:1054](../../ORB_EA.mq5:1054) refreshes dirty history, indicators and sessions, then manages existing positions before evaluating new entries.
8. [RecoverPosition:775](../../ORB_EA.mq5:775) uses saved original risk/exit metadata when available. If missing, it uses the **original entry order's SL**, actual position entry and reconstructed session, rather than treating an already-moved break-even SL as original risk. Original volume and prior partial-close state can be recovered from deal history. Failure to recover required protection/session metadata invokes the existing safety close.

## Required cases

| Case | Code behavior | Simulation result |
|---|---|---|
| a. Position open before BE | History restores ownership/counts; original R/exit are retained; current broker SL/TP remain intact. First tick resumes management. | **PASS**, actual initialization and original-risk comparison. |
| a. Position open after BE | Saved B/R/exit state persists; SL is not loosened or treated as a zero-distance original stop. | **PASS**, existing SL/TP and BE flag preserved. |
| a. Position R/exit cache absent after BE | Original entry order and session history reconstruct R/exit. | **PASS**, the harness removed only its own test position's R/exit cache fields and recovered the original nonzero R. |
| b. Trade closed, before session end | Opening deal remains counted; saved reservation and history prevent another session entry. State stays done. | **PASS**, closed history/count and done state after re-init. |
| c. Daily halt earlier today | Saved H/HC remain latched; no new entries; owned exposure is closed through the manager with `ORB|DAILYLOSS`. | **PASS**, synthetic prior-latch restoration and actual close request/deal comment. |
| c. Consecutive-loss halt earlier today | Saved H/HC remain latched; history can reconstruct the loss sequence. A restored latch remains effective even if current recomputed streak differs. Close reason is `ORB|STREAKHALT`. | **PASS for cached-latch restoration and close tagging**. Natural threshold activation was not exercised by the production/default run. |
| c. Next broker day | Previous day's latch clears through the ordinary daily reset. | **PASS**. |
| d. Mid-range | Schedule is rebuilt; state stays building until complete M1 coverage is available at range end; no premature order. | **PASS** at 08:10 during the range. |

The production EURUSD backtest separately verified fresh confirmations, original protection, once-only BE, hard exits and session limits. Its two time-exit Deals contain `ORB|TIMEEXIT`; the harness's two injected-halt closes contain `ORB|DAILYLOSS` and `ORB|STREAKHALT`. [Tagged close deals](tests/tagged_close_deals.json).

## What the simulation does and does not prove

[ORB_Recovery_Check.mq5](tests/ORB_Recovery_Check.mq5) includes the actual current EA. It calls its deinitialization, clears its in-memory state, and calls its actual initialization again. For those simulated restarts only, the harness suppresses the tester-specific fresh-run namespace erase, modeling the normal **live** persistence path. First test startup still performs the normal clean namespace initialization. It runs only when MT5 reports Strategy Tester mode.

The daily/streak scenarios **inject a prior saved halt flag and reason**. The log explicitly identifies these as synthetic prior-latch scenarios; the test does not claim that current equity crossed 2% or that three natural losses occurred. It then uses the actual manager to close the owned simulated position and checks the real tester Deals comments. [Full harness log](tests/recovery_agent.log), [native harness report](tests/recovery_report.htm).

The default configuration permits **one trade per day** in its single active session, while the consecutive-loss threshold is three and resets each broker day. Consequently that guard is not naturally reachable in this default single-instance configuration. It matters with a separate test configuration allowing more daily trades/sessions. Its daily reset rule was not changed.

### Limits/design constraints

- Terminal globals are part of the durable state. A normal retained-data restart is different from deleting the data folder/globals, changing account/magic/symbol, or allowing state to expire. Without the daily baseline and halt latch, account-wide equity at midnight or a transient earlier equity-loss breach cannot be reliably reconstructed from this symbol's deals. The code captures current equity when the baseline is absent. **Full daily-risk recovery after loss of terminal globals is not guaranteed.** This existing constraint is documented rather than hidden behind a replacement baseline estimate.
- Broker history is required for lost position/session cache. Missing mandatory SL or unrecoverable original-risk/session data causes a protective close attempt, which can still fail if execution/connection is unavailable.
- While MT5 is offline, the EA cannot perform BE, trailing or the time exit. Broker-held SL/TP remain, and the hard exit is attempted on the first available managed tick after restart. An exact 17:00 close cannot be guaranteed while offline.
- Original-risk recovery from lost position cache was tested; every possible combination of lost optional partial/trailing flags was not. Those options were off in the production run.
- Real terminal/process restart, power loss, disconnects, broker requotes and notification delivery remain unverified. The simulation is not a substitute for these demo checks.

## Manual retained-state demo restart procedure

Use a dedicated demo account/chart with the frozen EURUSD preset. Preserve the data folder and inputs. Do not create losses merely to trip a guard.

1. **Open position, before BE:** wait for a natural entry; record position ID, fill, original SL/TP/R, lot, session tag and current baseline. Remove/re-attach the EA with identical inputs, then separately repeat by restarting MT5. Confirm the same broker position/protection remain and there is no extra entry.
2. **After BE:** on a later naturally eligible trade, record the stop at entry and original R. Restart. Confirm the stop stays in place, the original R remains nonzero, and the log does not show another successful BE move or a loosened stop.
3. **After close, before cutoff/end:** re-attach/restart after a natural close. Confirm the session counter remains one and there is no second entry despite another crossing. Check the next broker day's reset independently.
4. **During range:** re-attach/restart around 08:10 broker time. Confirm building state, completion at 08:30 with matching extrema, and no replayed/pre-range entry.
5. **Persisted risk halt:** if a guard is naturally observed on demo, save its exact threshold/reason and current H/HC state before restarting; confirm the latch remains until the next broker day. Use the provided tester harness for synthetic halt checks instead of intentionally generating account losses or altering the production preset.

Record logs, screenshots, exact times and any mismatch; stop the forward test for investigation if ownership, risk metadata or duplicate-entry behavior differs.
