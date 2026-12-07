# TRB1 V4.2 Independent Strategy Architecture and Detector Reliability

**Ready for prospective Shadow preparation. The registered historical comparison is deferred.** The native evidence available from previously unscored Headway dates falls below the two-block gate. The routing candidate is frozen for research. [Coverage and gate](DATA_COVERAGE.md) · [20 detector–instrument cells](architecture_sample_gate.csv)

The comparison binaries build against frozen commit 00d5697. The original arm uses the opening-range-gated detector pipeline. The independent arm changes routing for FVG, OTE, BPR and Silver Bullet. FVG, OTE and BPR can form inside the registered A/B hours before or without a valid opening range. Silver Bullet can form and confirm within its New York window outside the ORB hours. Both use the frozen detector predicates. The other 17 models include ORB, Momentum, Retest and Power of Three and continue through their original routes. The MMBM/MMSM sweep correction remains a separate named fixture candidate. [Registered comparison](../orb_v41/ARCHITECTURE_PREREGISTRATION.md) · [Routing source](../../tests/ORB_V42_Routing.mqh) · [Detector reliability](DETECTOR_RELIABILITY.md)

The order-disabled monitor captures all 21 models, native eligibility and geometry reasons, formation observations, spread and contract terms, and same-run millisecond Bid/Ask. The two arms use separate runs with matching instrument presets. The prospective follow-up runner reads cleanly closed captures and applies the fixed V4 replay. The historical native smoke run verifies the files and exact quote linkage on one already scored day. It does not calculate returns or compare the arms on that day. [Shadow monitor](../../tests/ORB_V42_Shadow_Monitor.mq5) · [Fixed follow-up](../../tools/trb1_v42_followup.py) · [Rejection audit](REJECTION_DIAGNOSTICS.md) · [Prospective protocol](PROSPECTIVE_PROTOCOL.md)

The monitor uses its own session state and file namespace. It neither invokes the trading events nor participates in production reservations, portfolio locks or exit management. Those protections stay in the production engine. The staging build also replaces the broker submission function with a rejecting stub. The fixture configuration requires all 21 models in Shadow and an empty Restricted allowlist. A single qualified strategy remains sufficient under the unchanged production arbitration. [Build source](../../tools/build_trb1_v42.py) · [Validation](VALIDATION.md)

## Reproduce

Use the actual MetaEditor path as $editor and the MQL5 directory with the standard trade headers as $mql5. Use fresh output directories. The build writes only into its staging folder.

~~~powershell
python tools/build_trb1_v42.py --output $build --editor $editor --mql5 $mql5
python tools/run_trb1_v41_native.py fixtures --start 2026-11-24 --end 2026-11-25 --binary "$build/reliability/tests/ORB_V42_Detector_Reliability.ex5" --output .validation/v41v42rel2 --symbols EURUSD --timeout 65
python tools/run_trb1_v41_native.py fixtures --start 2026-11-24 --end 2026-11-25 --binary "$build/routing/tests/ORB_V42_Routing_Test.ex5" --output .validation/v41v42route3 --symbols EURUSD --timeout 65
python tools/run_trb1_v42_smoke.py --binary "$build/monitor/tests/ORB_V42_Shadow_Monitor.ex5" --output .validation/v42smoke3
~~~

The operating Headway terminal is outside these steps. The monitor has no running deployment. Keep raw broker quote tapes in the local validation workspace and publish manifests and derived research evidence.
