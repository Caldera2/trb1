# Initialization and recovery trace

References use the unchanged [ORB_EA.mq5](../../ORB_EA.mq5). The full current source is included in the delivery package. MT5 generates deinit/re-init events for chart-symbol/period and input changes; see [OnDeinit documentation](https://www.mql5.com/en/docs/event_handlers/ondeinit) and [OnInit](https://www.mql5.com/en/docs/event_handlers/oninit).

## Common entry/exit path

| Lines | What executes and its effect |
| --- | --- |
| 1109–1111 | OnDeinit flushes terminal global variables to disk; it does not delete normal live state or close the position. |
| 1112–1114 | Releases the three indicator handles. |
| 1115 | Removes this EA's chart display objects. Broker SL/TP remain on the position. The reason parameter does not select a different cleanup path. |
| 1025–1029 | OnInit validates inputs and symbol increments. Failure means initialization does not resume; broker protection remains, but EA management needs valid inputs/reconnection. |
| 1031–1037 | Builds two hashes of server, chart symbol, account login and InpMagic. The `O...` namespace is identical after a restart with the same identity. Chart timeframe is not in the namespace. |
| 1039 | Tester only: prepends T and clears that namespace for a fresh independent backtest. Normal live initialization does not clear it. The recovery harness suppresses only this erase for simulated retained-state restarts. |
| 1040–1042 | Reapplies magic, deviation, synchronous execution, margin mode and symbol filling type. No entry is submitted. |
| 1043–1046 | Recreates ATR/D1 ATR and optional EMA handles; failure prevents initialization. |
| 1047–1049 | Reads broker time and checks the supported calendar year. |
| 1050, DailyReset 285–298 | Uses broker midnight/date. Loads E<date>, H<date> and HC<date>. If E is missing, captures current whole-account equity; otherwise retains the original baseline. H/HC preserve the same-day halt and cause. New broker date selects new-day flags. |
| 1050, RefreshHistory 217–281 | Selects deal history; reconstructs positions from owned opening deals by symbol/magic, then includes closing deals of those stable position IDs even when manually/broker closed. Rebuilds entry price, original order, volume and net P/L including fees. Closed round trips are sorted by final close time for today's loss streak; reaching the threshold latches H/HC, even if a later profitable deal resets the numeric streak. Missing history blocks new entries. |
| 1050, UpdateSessions 327–371 | Rebuilds today's/previous local-date windows, reloads attempted signal bar A, derives session counts, and after range end reconstructs all M1 range bars. It identifies owned open positions and assigns session state. |
| 1051 | Seeds g_bar to the current signal-timeframe bar, preventing replay of a confirmation from before attachment. |
| 1052–1055 | Sets the current minute, draws the panel and logs initialization/clock policy. No opening request occurs inside OnInit. |
| 1058–1076 | Each tick resets/checks broker day, refreshes dirty history and indicators/sessions, then calls ManagePositions **before** evaluating new entries. A cutoff does not disable management. |
| 1080–1106 | Deal events refresh the history ledger, recover original position metadata for owned entries, and update the panel/session state. |

## What is restored in each case

**a — open position:** ManagedSelected (206) requires chart symbol and magic. RecoverPosition (779–828) uses stable POSITION_IDENTIFIER to load original R and scheduled exit E. If absent, it uses the **original entry order's SL**, actual position entry and session history, never an already-moved BE stop as original risk. It also restores range width/original volume and prior partial state where history permits. If essential protection/history cannot be recovered, the manager attempts a protective close with a reason. [MT5 distinguishes stable identifier from a ticket that may change](https://www.mql5.com/en/docs/constants/tradingconstants/positionproperties).

**b — already closed:** RefreshHistory retains its opening round trip. SessionTrades (306–316) counts matching tags/fallback session times and takes the maximum with the durable C reservation. Thus deleting only C still leaves history's consumed slot, as verified. The reservation is saved/flushed before sending (655), then confirmed or conservatively retained/released according to result (638–675). No same-session replay occurs on re-init.

**c — daily halt:** DailyReset loads the current broker day's H and HC. ManagePositions (881–897) persists a new whole-account-equity breach and closes only owned positions. A retained halt survives equity recovery, a flat account and same-day re-init. Whole-account equity is observed, but baseline/latch ownership is per namespace; this is not an account-wide atomic kill switch. If the durable daily baseline/halt is deleted, past unrealised equity paths cannot be reconstructed from this symbol's deals alone. The existing first-observed-equity fallback is preserved; no replacement baseline is fabricated by this work.

**d — loss streak:** RefreshHistory (255–281) sorts today's completed round trips and rebuilds the loss sequence, including fees/partials. It restores a halt even without H/HC when the threshold is present in actual deals. With a retained H latch it stays halted even if the current recomputed streak is lower. DailyReset selects the new broker day's state. The test's three pre-range round trips exercise history-based recovery at the unchanged threshold of three, without changing MaxTrades.

**e — during range:** UpdateSessions re-creates the window and stays BUILDING until range_end. After 08:30 it calls the strict historical M1 range function; a missing minute causes an explicit data skip/retry, not an empty/partial range. The test re-init at 08:10 and subsequent 30-bar extrema check both pass.

**f — after cutoff:** New entries use EntryDeadline (303–304, 644–651, 705), but OnTick still calls ManagePositions (1069). Existing original exit metadata survives re-init; the manager checks it at 902–905. The September 1 position was re-initialized at 13:00 and actually closed on the 17:00 first tick. While offline, the EA cannot execute BE/time exits; after reconnect it acts on the first available tick, subject to broker execution.

**g — after BE:** B is persisted before stop management (913–915). The manager retains current broker SL using Max for buys/Min for sells (916), and ImproveStop (851–868) rejects non-improving/identical candidates. Thus it never resets an existing BE stop to the original SL or repeats a successful identical move. The test removes original R/E after BE, recovers them from history, and independently confirms the position still has just one successful BE modification. Complete loss of every optional cache flag was not claimed as verified.

## Chart timeframe and changed inputs

With the frozen **InpSignalTF=M5 (5)**, changing only the chart display M5→M15 does not change the strategy signal timeframe or identity. The same initialization/cleanup path restores its state. A harmless verbosity change similarly retains identity. The harness invokes corresponding deinit reasons, while actual UI event generation and parameter-value changes remain for the manual cases.

Changing InpMagic, chart symbol or account changes ownership/namespace. The new instance does not adopt the old position; reattach the original identity to resume its BE/time management. Its broker SL/TP remain. Silently adopting other magics would alter ownership rules and is not a recovery fix. Changing signal/session/exit/risk rules is also not a neutral restart: newly selected rules can alter future decisions, and disabling hard exit can disable that check even if an old exit time is cached. Keep the trading inputs frozen during open-position recovery tests. Invalid inputs can prevent initialization.

Terminal globals are durable state, not ordinary in-memory variables. [MQL5 documents four-week retention since last access](https://www.mql5.com/en/docs/globals). Normal same-data-folder restart and arbitrary deletion/expiry/migration are therefore separate cases. No new persistence system, portfolio guard or input was added.
