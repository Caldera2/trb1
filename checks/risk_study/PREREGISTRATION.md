# Risk study registration

Registered UTC: 2026-11-12T17:58:59.221596+00:00

Research only. No demo or live changes. The user expanded the single 100% illustration to one each on EURUSD, GBPUSD and USDJPY.

12 frozen-binary cases: 0.5%, 1%, 2%, 5% x EURUSD/GBPUSD/USDJPY. Three separate ILLUSTRATION ONLY - NOT A TRADING PLAN cases use the frozen source with only its input ceiling raised from 5 to 100. Deposit $1,000 per native single-symbol run; M5; real ticks; 22 July-20 October 2026 inclusive; tester ToDate 21 October exclusive; leverage 1:1000; verbosity 2; no optimization, forward mode or tuning.

All 76 frozen inputs are retained except risk percentage. In particular daily guard remains 2%, EMA on, entry cap 1, consecutive-loss halt 3. The guard may close a position before its hard SL; it is not disabled for the illustration. Three single-symbol runs are not a native shared-account portfolio test.

Report native per-pair and per-level results, guard closures, net/profit factor/drawdown/worst day/losing streak, and distinguish evidence from unavailable measurements. Do not infer an edge. Existing audit defects are code defects, including paths in the frozen source; no fixes are authorized here.

Monte Carlo: 10,000 paths, 100 closed trades, fixed seed 20261112. Resample full calendar-week blocks of chronological trade returns with replacement. Preserve within-week ordering; truncate the last block to 100 trades. Include zero-trade weeks in the draw, but require a nonempty source set. Drawdown is measured from the running realized-equity peak including the initial $1,000, at thresholds >=25%, >=50%, and >=100%. Absorb a path at zero if an observed return is <=-100%. Report per-symbol estimates; any pooled basket estimate must be labeled hypothetical and preserve same-week cross-symbol ordering. Empirical resampling omits unseen tail events, does not replay ticks/guards under alternate capital paths, and cannot prove an edge or safety. A zero estimated ruin frequency does not establish zero real ruin probability.

Resource guard: sequential tests only; pause before a launch or terminate only the research process on a storage error or free space below 2 GiB. Do not delete user files, touch the demo process or clear logs. The older 20 GiB host reserve remains unmet; the research setup copies only 2025/2026 bars and Jul-Oct 2026 ticks rather than the full broker history.
