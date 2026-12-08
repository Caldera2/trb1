# System architecture

The engineering milestone is commit `036fc6c`. Strategy source and registered model rules are pinned to `5852791`. The repository contains an MT5 expert advisor, a separate order-disabled research observer, offline acquisition and analysis tools, and authorized broker-validation fixtures. The existing operating MT5 profile belongs to the operator and is outside the research deployment. [Milestone status](README.md) · [Frozen candidate and validation](../../orb_v42/README.md)

```mermaid
flowchart TD
    MT5["MT5 quotes and closed bars"] --> Context["Session clock, range and market context"]
    Context --> Detectors["21 independent detector predicates"]
    Detectors --> Gates["Setup geometry, liquidity, spread and quality gates"]
    Gates --> Shadow["Shadow signals and rejection reasons"]
    Gates --> Admission["Native qualification and arbitration"]
    Admission --> Portfolio["Broker, symbol and portfolio safeguards"]
    Portfolio --> Intent["Persist setup and entry intent"]
    Intent --> Broker["Protected market or pending request in an allowed environment"]
    Broker --> State["Reconcile broker orders, deals and position IDs"]
    State --> Exit["Durable exit intents and position management"]
    Quotes["Verified broker exports and provider archives"] --> Custody["Provider-specific tapes, clocks and manifests"]
    Shadow --> Observer["Order-disabled observer and closed segments"]
    Observer --> Journal["Local journal, integrity and operational health"]
    Custody --> Enrollment["Registered coverage and release gates"]
    Journal --> Enrollment
    Enrollment --> Analysis["Hypothetical replay, matched controls and reports"]
```

## Native expert and strategy paths

`ORB_EA.mq5` owns MT5 lifecycle events, chart symbol and magic, indicators, session state, history refresh, local safeguards and broker interaction. The 21-model engine enters through `ENTRY_V3` (`InpEntryModel=4`) on M5. The separate legacy entry modes in the shared EA source and the operator's pre-existing chart attachments have their own configuration and history. The original path builds and validates the M1 opening range and starts candidate evaluation on fresh M5 bars within the entry deadlines. The broker clock and daylight-saving convention are explicit inputs. Session clocks can use broker server, UTC, London or New York time. [Native EA](../../../ORB_EA.mq5) · [Clock and range functions](../../../ORB_Common.mqh) · [Clock evidence](../../clock/README.md)

`ORB_V3_Market.mqh` builds closed D1, H4, H1, M15, M5 and M1 context. It calculates true-range averages from closed bars and derives structure, liquidity levels and regime. History, continuity, causal close alignment, quote freshness and the attach timestamp govern availability. `ORB_V3_Signals.mqh` evaluates the named setups in their own permitted windows and directions. Each candidate carries a model, session, side, origin, trigger or reference, structural invalidation, order style, expiry and exit policy. A shared quality stage checks directional geometry, distances and reward before scoring. [Market context](../../../ORB_V3_Market.mqh) · [Detector source](../../../ORB_V3_Signals.mqh) · [All strategy rules](STRATEGIES.md)

The V4.2 independent-routing arm is a staged Shadow research candidate. It retains the original pattern predicates and changes availability for four models. FVG, OTE and BPR may evaluate within their registered A/B schedules before or without a valid opening range. Silver Bullet may evaluate independently in its own New York windows. The other 17 continue through the original route, including the opening-range-dependent ORB, Momentum, Retest and Power of Three. The separate MMBM/MMSM sweep candidate belongs to its own fixture. [Routing code](../../../tests/ORB_V42_Routing.mqh) · [Detector reliability boundaries](../../orb_v42/DETECTOR_RELIABILITY.md) · [Registered architecture comparison](../../orb_v41/ARCHITECTURE_PREREGISTRATION.md)

## Qualification, arbitration and safeguards

The engine evaluates candidates independently. `Shadow` records eligibility. `Restricted` requires an exact approved `Model/Symbol/L-or-S/Regime/A-or-B` cell. An `Active` candidate is still subject to permission and safety gates. A single independently eligible candidate is sufficient. When candidates compete for the same exposure, the system ranks score, projected reward to risk and stable tie breakers. Opposing candidates within the configured conflict tolerance cause a stand-down. These are execution selection rules. The milestone observer configures all 21 bits in `InpV32ShadowMask=2097151`, `InpV32RestrictedMask=0` and an empty `InpV32ValidatedCells`. [Qualification](../../../ORB_V32_Qualification.mqh) · [Arbitration](../../../ORB_V3.mqh)

Native submission revalidates the fresh quote under an account-scoped terminal lock. It checks symbol occupancy, session deadlines and reservations, account/expert permissions, the local and portfolio loss latches, absolute spread and spread relative to stop and reward, tick rounding, broker stop and freeze distances, order and expiry support, minimum lot and volume step, free margin and calculated loss to SL. Portfolio checks include current positions and pending orders, total initial-stop exposure, shared-currency exposure and precious-metal exposure. The centralized terminal lock coordinates cooperating charts. The broker account inventory contributes to the exposure calculation, including positions and pending orders from other origins. The configured controls are preserved with their original source and presets. The **0.10%** operational-fixture cap governs the dedicated demo checks alone. [Sizing](../../../ORB_Sizing.mqh) · [Execution and portfolio controls](../../../ORB_V3_Execution.mqh) · [Instrument presets](../../orb_v32/presets)

## Broker protection and restart recovery

The native execution code persists the plan and consumption marker before sending, writes an outstanding entry intent, and associates the broker order with its setup. An uncertain response holds further admission while local state reconciles with broker orders and deals. Valid openings include a broker SL and TP under the applicable plan; owned pending orders are monitored for invalidation, spread, expiry, news and risk events. Ownership uses chart symbol, magic and the correlated broker identity. Broker orders and deals are re-read on transaction events and after restart. [Entry persistence, pending lifecycle and revalidation](../../../ORB_V3_Execution.mqh)

Management uses the actual fill, original stop and broker position identifier to recover the stored plan and original risk. Its shared paths include session closure, protection checks and the selected exit policy. Partial and full close intents use separate durable phases and prior volume evidence. An uncertain or interrupted exit reconciles the exact position and broker deals before any eligible request can be repeated. The broker SL and TP remain broker-side during terminal or local network interruption. [Position manager](../../../ORB_V3.mqh) · [Exit intents and reconciliation](../../../ORB_V31_Management.mqh) · [Demo recovery evidence](../FINAL_DEMO_VALIDATION_20261208.md)

The operational fixture is distinct from strategy activation. It stages an isolated demo profile, backs up and restores the existing charts and workers, and reconciles only its own tagged positions and orders. The pending-only fixture uses a broker-supported DAY order to validate activation and recovery. General V3 strategy limit admission checks the capability for specified expiration and uses the plan's expiry. The outage helper uses temporary process-path-scoped Windows Filtering Platform filters, checks removal of the exact filter IDs, and preserves local IPC for observation. [Native maintenance fixture](../../../tests/ORB_Demo_Maintenance_Recovery.mq5) · [Maintenance controller](../../../tools/trb1_demo_maintenance.py) · [Outage helper](../../../tools/trb1_mt5_network_fault.ps1)

## Research observation, data and evaluation

The separate observer reuses the detector implementation, instruments native gates and scheduled exposure, and emits an order-rejecting staged build. It records signal and formation identifiers, timing, decision Bid/Ask and geometry, candidate or rejection status, coverage, health and source tape. It has its own file and session namespace. The import pipeline accepts verified closed segments, matches each signal to its same-run quote, and keeps event identities, source hashes, missing intervals and bounded storage in SQLite. Reingestion of identical artifacts is idempotent. Native tester, alternate-provider, prospective Shadow and actual maintenance evidence each retain their own identities. [Observer build](../../../tools/build_trb1_research_observer.py) · [Monitor source](../../../tests/ORB_V42_Shadow_Monitor.mq5) · [Journal and integrity](../JOURNAL.md)

Offline acquisition keeps providers, source clocks, trading calendars and broker metadata separate. Hash-verified manifests connect raw chunks and normalized tapes to the research gates. The evaluation tools consume admissible data only in the registered comparison. They measure hypothetical fills and outcomes under fixed costs and protection with nonoverlap rules, matched controls and multiple-comparison adjustments. Coverage gaps and blocked enrollment remain explicit. The research repository reports setup availability, strategy evidence and broker execution mechanics through separate source manifests. [Data and research handover](DATA_AND_RESEARCH.md) · [Offline replay](../../../tools/trb1_v4_replay.py) · [Paired routing evaluator](../../../tools/trb1_v42_pair.py) · [Strategy reporting](../../../tools/trb1_research_report.py)
