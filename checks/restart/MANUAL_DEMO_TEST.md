# Manual demo restart tests — a through g

These are instructions, **not claims of real-process tests already performed**. Use a dedicated demo identity and the frozen validated configuration: M5 signals, SERVER 08:00–08:30 range, cutoff 12:00, empty exit → 17:00, equity risk 0.5%, default filters and distinct symbol magics. Retain the exact account/server/symbol/magic and data folder within a case. Use the final approved demo magic once the demo package is ready; do not change it midway through an open trade. Do not clear terminal globals or broker history.

For each case, save Experts/Journal output, opening and closing Orders/Deals, broker date/time, stable position identifier and current ticket, side/lots/fill, original SL/TP/R, current SL and session count. Record the actual installed hash from build_manifest.json. Confirm the program's `Initialized: explicit broker offset...` and `Broker day ... equity baseline ...` messages after reconnect, and successful trade actions from native deal history. A stop/TP execution while offline is a valid event to reconcile, not automatically a failed restart.

### Read-only state inspection

F3 opens terminal globals. The offline helper prints the exact namespace and keys without connecting or changing MT5:

```powershell
python checks/restart/namespace.py --server Headway-Demo --symbol EURUSD --account 5636781 --magic 26021101 --date 20261022
```

Replace symbol/magic with the instance under test and date with its **broker** date. This validated example produces `O88DCB375ED062CE7.`. E<date> is the equity baseline; H<date>=1 is halted; HC=1 means daily equity loss, HC=2 consecutive losses. C plus the ORB session tag is its reserved trade count. Position R/E/B keys use stable POSITION_IDENTIFIER. Inspect values only. Tester's T-prefixed namespace is not the live instance.

**a. Own position open, before BE**

1. Wait for a natural protected entry and record its original data and volume. Remove/re-attach ORB_EA on the same chart with identical inputs. Check the same position remains, no new opening deal appears and SL/TP/volume do not change.
2. On another suitable occasion, exit MT5 normally, wait for its process to finish, then reopen the same installation/data folder and reconnect to the same demo account. Keep this brief and away from the exit boundary. Confirm initialization and resumed management on the next tick.
3. If the trade later reaches 1R, confirm exactly one successful move to entry using the correct original R. If it closes during the interruption, continue case b instead. Pass: no duplicate/orphaned position and correct resumed management.

**b. Trade already closed, before session ends**

1. Prefer a natural close before 12:00, so the entry cutoff does not independently explain a lack of re-entry. Save its opening/closing deals and session count.
2. Re-attach/restart with the same identity and preset. Check the session remains done/count one. Observe the remaining session: there must be no second opening deal even if another crossing occurs.
3. Inspect the next broker day's ordinary reset separately. Do not delete C/H/history to force this case; the tester already checks history-only count restoration.

**c. After daily guard closed and halted the instance**

1. If a daily guard is naturally observed, save `DAILY EQUITY LOSS LIMIT` with equity/baseline/threshold. Do not manufacture losses or change sizing/guard thresholds. If it never occurs, mark **NOT EXERCISED**; the tester result uses a clearly labelled synthetic prior latch.
2. Confirm its owned positions closed, and read its E/H/HC values (H=1, HC=1). Restart on the **same broker day**, preserving globals and identity.
3. Confirm baseline unchanged, H/HC retained and panel **HALTED**, including if account equity has recovered. No new opening deal may occur for that instance that day. Check each forex instance separately: one instance's halt does not prove another latched.
4. The production EA does not print a separate `restored halt` message: initialization/baseline logs plus F3 state/panel and Deals establish this case. The test-only RESTART_PASS messages are not production messages. On the next broker day, confirm the ordinary reset; a new legitimate breach may latch again.

**d. After consecutive-loss halt**

1. The default single-session/one-trade-per-day configuration cannot naturally reach three same-day strategy losses. Use the included tester harness for that history fixture; do not increase MaxTrades or create real losses just to force this demo case.
2. If a legitimate streak halt is observed in an independently approved demo scenario, save `CONSECUTIVE LOSS LIMIT`, E/H/HC (H=1, HC=2) and the completed losing deals. Restart within the same broker date with unchanged identity/data.
3. Confirm HALTED and no new opening deals through the day, then verify next-day reset. Without an observed demo event, mark real-process case **NOT EXERCISED**. Do not confuse the actual tester-deal reconstruction with a natural default-strategy loss streak.

**e. Restart midway through range**

1. Around 08:10 broker time, record the forming range's chart bars and restart with the same frozen inputs before 08:30.
2. Confirm the panel remains building until the range is complete, and no premature order appears. After 08:30 compare the EA range high/low with ORB_Range_Check and all 30 M1/six M5 bars in [08:00,08:30).
3. If data are missing, an explicit M1-coverage skip is correct; do not treat that as successful range verification. After recovery, only a fresh closed-candle crossing may enter, subject to the unchanged filters/cutoff.

**f. After cutoff, with a position still open**

1. Wait for a natural position still open after 12:00; record its original R, current SL/TP, volume and saved exit. Restart around 13:00 with the same inputs.
2. Confirm the same position is still managed despite the entry cutoff. There must be no new session entry. If BE has not yet occurred and 1R is later reached, it should still move once.
3. Remain connected through 17:00. If the position survives to then, expect `Close: session hard time exit`, threshold `server_time=...17:00:00`, and a closing deal comment `ORB|TIMEEXIT` on the first available tick. A prior normal SL/TP close leaves time exit unexercised, not failed.
4. A terminal that is offline at 17:00 cannot close exactly then. Record the first managed tick after reconnect and its exit attempt/result; broker protection remains while offline.

**g. Restart after BE already moved**

1. On a naturally eligible trade, save the successful `SL improved to` line/native position modification, original R and the stop now at entry or tighter. Restart normally.
2. Confirm the stop never returns to the old original SL, TP and volume remain, B stays set with retained state, and no second successful identical BE modification is sent. Count native successful modifications for that position; rejected/no-change checks are not additional moves.
3. Do not delete live R/E/B cache to simulate damage; the tester already removes R/E and recovers original risk after BE. A complete data-folder/global loss is a different, unguaranteed recovery case.

### Actual timeframe and input-change events

After a suitable case a/g snapshot, change only the chart display M5→M15→M5, leaving **InpSignalTF=5** and trading inputs unchanged. Confirm no extra opening deal, preserved protection and management after each actual re-init. For a parameter-value event, change only logging verbosity 2→1→2, then restore the frozen preset. Do not change magic/symbol/account or disable hard exit while testing retained-identity recovery. Trading-rule input changes are not neutral restarts.

Record PASS / FAIL / NOT EXERCISED, before/after broker times, position IDs, relevant logs and table rows for every case. Stop and review an unexplained duplicate, missing protection, changed ownership, lost same-day latch or missed managed exit. No live activation, real account order or Windows process restart was performed by the current automated verification.
