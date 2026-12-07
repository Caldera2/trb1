# TRB1 V3.1 corrective research

[Validation and published results](VALIDATION.md)

V3.1 runs all 21 detectors by default. One eligible setup can trade independently. The Windows MT5 EA version is 3.10. The pre-V3.1 implementation and research record are preserved at commit d37ea0c. The original V1.05 benchmark is preserved at 8034262. The reserved December 2026 through May 2027 holdout is outside these experiments.

## Execution and recovery

The runner overlays the published symbol preset on the previous matched-risk tester settings. USDJPY inherits inverse EURUSD from that preset. Inverse GBPUSD is available only as a separately labeled reconstruction of the frozen configuration. The corrective reruns use the frozen V3 binary to isolate the peer change from new exits.

The adaptive manager compresses the original partial and trailing ladder proportionally when the predicted take-profit is at or inside the original trailing milestone. It starts trailing by 90% of the distance to the take-profit. The ladder uses actual fill-to-stop risk and remains below the original take-profit for an ordinary protected fill. Wide targets preserve the original profile milestones. The broker stop is never widened.

An exit is durably staged before it can reach the broker. A prepared exit can resume when its condition is still present. After submission becomes possible, an unresolved partial or full exit waits for position-volume or matching broker history evidence. Exit comments carry a stage and sequence token. A known preflight failure or definitive broker refusal releases the intent. A missing response alone leaves it reserved, including the crash window immediately after recording the submission boundary. Position exits and entries use the same terminal account lock. The lock covers charts in one terminal. Each installation has its own terminal globals.

The pending journal records its broker order ticket and final state. EA-initiated cancellation reasons include invalidation, spread, session or risk deadline, and news. Broker expiry uses the order's declared expiration. The market-confirmation treatment waits for the first qualifying closed M5 rejection of an FVG, order block or OTE zone within its expiry window. M15 formations become eligible for confirmation only after formation closes. The alternate limit-price treatments apply the 25% and 75% points of those zones in trade direction. Pending-order expiry treatments halve or double the existing bar count.

## Historical experiments

Run against an idle, isolated portable MT5 terminal named trb1_v3_terminal with access to the Headway-Demo data used by the frozen experiments. Both binaries can be built with compile.ps1. Compile the frozen source in its own checkout. Portfolio and restart fixture source lives in tests/.

```powershell
python tools/run_trb1_v31.py --terminal <portable-terminal> --candidate <V31.ex5> --frozen <V30.ex5> --output .validation/v31_study
python tools/trb1_v31_results.py .validation/v31_study checks/orb_v31/results
```

- The March 2026 matrix uses MT5 complete optimization as a batch executor for 61 fixed passes per symbol. The grid contains the combined arm, every individual strategy, every leave-one-out combination, three entry and exit controls, three stagnation alternatives, five precision-entry treatments, five regime-only treatments, a lower-score observation arm and the fixed-milestone benchmark. The optimization ranking selects no deployment parameters.
- The post-fill legacy-management arm keeps the V3.1 planned stop, target, eligibility and sizing. It uses legacy break-even, time-exit and optional partial/trailing behavior. Legacy-entry arms take a fresh buffered ORB close and use the legacy stop and target calculation. The entry source and post-fill management are controlled independently. Account protections and position attribution apply in every V3.1 arm.
- The original stagnation rule, no stagnation exit, doubled time allowance and a 0.50R required-progress threshold are tested independently. The optional excursion log measures favorable and adverse movement from the confirmed exit fill over the next 60 minutes using the executable Bid for a long and Ask for a short. The original initial price risk is the denominator. A missing horizon is marked truncated. This is post-exit price behavior, with no alternate order or inferred executable P&L.
- Score comparisons use realized net expectancy in cash and R, position count and Wilson intervals for positive net outcomes. The tables keep side, pair, regime and model attribution. March isolated, March combined, March lower-score observation and August forward-in-time observation are separate samples. The observation arm relaxes the score floor alone. Scores remain heuristic and small buckets do not establish a probability or justify retuning.
- The EMA/news factorial runs on the same widened March session through 16:55 broker time. News-on uses the three verified US BLS events in the committed calendar. The earlier tape stays in the pre-holdout period. The effect is measured for these events, with the same per-trade risk and quotes in matched on/off cases. The experiment does not represent every high-impact event. [March BLS release calendar](https://www.bls.gov/schedule/2026/03_sched_list.htm)
- The fault inputs simulate suspension after saving a prepared exit and loss of a successful broker acknowledgement. The portfolio fixture runs only in Strategy Tester. It checks shared lock/intent exclusion and native pending exposure on two currency pairs. The chart-lock fixture attaches two no-order indicator workers to different symbols in one terminal and requires one owner and one blocked attempt. Put ORB_V31_Lock_Worker.ex5 in MQL5/Indicators and run ORB_V31_Chart_Lock.ex5 as a script. The restart fixture sends no orders. Run its prepare and restore phases in the same portable terminal across a process shutdown to check durable state.
