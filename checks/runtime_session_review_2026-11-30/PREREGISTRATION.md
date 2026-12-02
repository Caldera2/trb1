# London opening anchor: one exploratory comparison

Registered 1 December 2026 Lagos time before this candidate's runs. This follows two failed entry screens; it is a materially different session hypothesis, not another SL, TP or break-even study. No parameter optimization or additional arm is authorized by this registration.

## Exact intervention

Control: frozen SERVER 08:00–08:30 range, eligible closed M5 breakouts before SERVER 12:00, hard exit SERVER 17:00. Candidate: London-local 08:00–08:30 range, preserving those same absolute cutoff and exit deadlines. Use `InpZoneA=2`, `InpStartA=08:00`, `InpCutoffA=10:00`, `InpEndA=15:00`; empty `InpExitTime` falls back to session end. Broker standard UTC+120 minutes and EU DST, and London's EU DST, imply candidate broker 10:00–10:30 range, cutoff 12:00, exit 17:00 in both summer and winter. Verify actual native window logs across the October 2025 change.

This tests the later opening-range anchor while keeping the existing absolute deadlines. It necessarily shortens entry opportunity by two hours. It does not compare two equal-length sessions. The rationale is that a London-clock anchor may capture activity absent from the arbitrary early SERVER anchor. A volatile opening can also create wider stops, smaller lots, more minimum-volume skips and worse false breaks, and a shorter window can exclude winners. No improvement is assumed.

## Frozen baseline and research identity

Reference source `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837`, installed reference binary `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`. Use the already compiled tester-only copy from coordinated_entry_research_2026-11-30, binary `f4393fc7d2418c36b012e93135ed0fbf6b3b9d19c0af1dbc8b5483b442ca54a9`, source `014accad45e304da196de75edde61ac0bc02a471e877f39fe5a85bc9e28576b3`. Both candidate entry flags remain false. Repeat three controls solely to require exact normalized orders/deals parity with frozen reports; do not repeat BE/SL/TP variants. Preserve the source, compiled program and previous evidence.

Frozen 76-input presets in checks/demo_package/settings: EURUSD, GBPUSD, USDJPY, M5, $993 independent starting accounts, leverage 1:1000, 0.5% equity risk, opposite-range SL, 2R target, BE at 1R, EMA H1/200 on, spread cap 40 points, one entry/session, daily equity guard 2%, three-loss halt, news off. Only the four declared zone/time fields differ for the candidate. The two extra research flags are false in both arms. Position size and minimum-lot eligibility are recomputed natively from each range; no fixed-lot substitution.

## Data, execution and decision rule

Use Headway-Demo real ticks, 250ms fixed execution delay, July 1 through December 31 2025 (end-exclusive January 1 2026), identical data counts per pair. These dates have already been inspected repeatedly; ALL findings are exploratory, not out of sample. The future December 1 2026–May 31 2027 window remains reserved and is not inspected by this task. A historical pass only merits a locked prospective comparison.

Retain native Bid/Ask spreads, swap and broker commission. Native commission in the earlier controls was zero; also subtract a hypothetical additional $7 per completed round-trip standard lot after testing. This sensitivity does not resize subsequent trades or create a cost-stressed tick equity curve. Report native per-pair equity DD, not a summed portfolio DD or a cost-stressed intraday DD. Aggregate P/L combines independent accounts, not a shared equity/guard account.

Use the prior screen's criteria unchanged: at least 150 pooled control trades; at least 75% candidate trade retention; stressed win rate +3 percentage points or better; positive stressed net at least $25 above control; no pair's native equity DD increases; pooled average stressed losing trade is no worse; no increase in order/protection errors, no invalid session/range-history failures; exact parity and 100% real-tick/full synchronization gates. Missing evidence means inconclusive. Rejection does not authorize another threshold search.

Report all pair/control/candidate results, W/L/zero, win rate, average win/loss, expectancy, net/PF, native DD, spread/EMA/minimum-lot skips, and actual session mappings. Entries are rerun, not filtered from a baseline list. Signal overlap by exact time+side is descriptive only; most candidate signals naturally differ because of the new range. There is no causal claim that an unmatched loser was saved.

## Ownership and safety

This chat owns this folder and, after explicit release from the other chat, reuses its CLOSED isolated terminal at checks/coordinated_entry_research_2026-11-30/terminal. Do not touch the older shared research terminal, live terminal files, account, charts, risk, Algo Trading or orders. The other chat owns checks/signal_retry_draft_2026-11-30 and is testing a no-send transient-data retry draft. No workspace production file or earlier result may be overwritten. Keep native incomplete cases unscored. Stop if disk free falls below 2 GiB or main terminal PID changes.
