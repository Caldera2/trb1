# Retained-state demo restart tests — procedures, not executed

Use the frozen forex configuration on a dedicated demo account after reviewing the revalidation. Preserve account/server, terminal data folder, symbol (including suffix), magic number and every input. Use distinct magics for the three instances. Record times in broker-server time. Keep terminal global variables: deleting them invalidates these retained-state tests. These procedures do not authorize forward deployment by themselves.

Save the Experts/Journal output, opening Orders/Deals, position identifier, volume, entry, original SL/TP and original R, session tag, current broker date and daily equity baseline. Record the installed binary hash from `build_manifest.json`. A normal terminal exit preserves terminal globals; do not reset inputs or install another build during a case. Broker SL/TP remain while the terminal is offline; EA break-even and time exits cannot run offline.

## A. Restart with an open trade

1. Wait for a natural entry. Confirm its native pre-request SL loss is within the logged equity budget. Save the original risk and protection fields. Do not open an extra manual position.
2. Exit MT5 normally, wait for its process to finish, then reopen the same installation and reconnect to the same demo. Keep the interruption brief and away from the time exit. Do not leave a second MT5 copy managing the position.
3. On the next available tick, confirm the same position identifier and volume remain, protection is intact, and no new opening deal appears. Check that the original R and session exit are recovered. A broker SL/TP execution during the interruption is a valid close to reconcile, rather than proof of a duplicate-entry failure.
4. If the position reaches 1R after restart, confirm exactly one successful stop move to entry. On a later naturally eligible position, repeat after break-even has already moved the stop: it must remain at entry or tighter, with no second successful identical BE modification or loosened stop.
5. After the trade closes, continue through the entry cutoff and session end. Confirm its opening deal still consumes that session's one-trade slot after restart. Record every new opening deal; there must be none for that session.

Pass: ownership and original risk are retained, no duplicate entry or increased volume, correct once-only BE and the ordinary time-exit management resumes. Any unexplained missing protection, unrecoverable risk or additional entry fails this case.

## B. Restart after the daily equity-loss guard fired

1. Use a naturally observed demo guard event. Do not manufacture losses, increase sizing or lower the production guard threshold to trigger it. If it does not occur, mark this case **NOT EXERCISED**; the earlier synthetic harness is not a real-process restart test.
2. Capture `DAILY EQUITY LOSS LIMIT`, including equity, saved baseline, threshold and broker date. Confirm each relevant instance's own log: account equity is shared, but its baseline and halt latch are per symbol/magic. One instance firing does not establish that another instance latched.
3. Save that instance's matching terminal-global `E<broker-date>`, `H<broker-date>=1` and `HC<broker-date>` values read-only, under its account/server/symbol/magic namespace (F3). Preserve them. The panel should indicate a risk halt.
4. Restart MT5 normally **on the same broker date** with the identical data folder and identities. Check that the equity baseline is unchanged and the persisted halt is restored, even if equity has recovered above the threshold. Do not infer success merely from no trades: the existing one-trade session limit could independently prevent entry. Confirm the saved H/HC values and halted panel explicitly.
5. Through the rest of that broker day, confirm no new opening deals for this instance. Any remaining owned exposure should be closed through the persisted guard path when execution is available, with the logged guard reason. Confirm rejected closes are visible and no duplicate opening positions appear.
6. On the next broker day, verify the ordinary new-day baseline/reset separately. Yesterday's latch must not block a valid new day; a new breach may legitimately latch it again. A new entry is conditional on a new valid setup and all unchanged filters.

Pass: the same-day latch and baseline survive the process restart, no new entry occurs while halted, and next-day reset works. Lost terminal globals, a different magic/account or a restart across midnight make the same-day case inconclusive. The EA cannot reconstruct a transient earlier whole-account equity breach after its durable latch/baseline have been deleted.

## C. Restart midway through the range window

1. On a normal forex trading day, record the configured server window **08:00–08:30**, cutoff 12:00 and default exit 17:00. Around **08:10 broker time**, save a screenshot and the M1 bars accumulated since 08:00.
2. Exit and reopen MT5 normally with the same frozen inputs before 08:30. Confirm the session remains in its building/waiting state and opens no trade before the completed range and a later fresh closed-M5 crossing.
3. After 08:30, run the unchanged `ORB_Range_Check` for that symbol/date, `ORB_SERVER`, 08:00, 30 minutes, broker standard +120 and EU DST. Compare its high/low with all 30 M1 bars and six M5 bars in [08:00,08:30). The EA's rebuilt range must match.
4. If a minute is missing, the correct result is an explicit incomplete-range skip, not a fabricated range. If history is still downloading, wait for that to resolve and document it.
5. Confirm an old confirmation from before reattachment is not replayed. An entry after recovery must use a new qualifying closed candle, satisfy the ordinary filters and cutoff, and respect the one-trade session limit.

Pass: correct rebuilt extrema, no premature or replayed entry, and ordinary management resumes. Preserve screenshots and logs for all three cases; stop the forward exercise for investigation if a case fails.
