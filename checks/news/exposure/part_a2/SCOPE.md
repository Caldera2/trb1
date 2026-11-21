# Scheduled-release overlap study — descriptive only

Requested 18 November 2026. **The 15:00-exit variant (Part B) is CANCELLED.** No new backtest, variant, EA edit, compilation or live-terminal/account change is authorized by this study.

Study population: the same frozen 137 trades, 22 July–20 October 2026, with the verified broker-clock convention and tick-matched entry/exit milliseconds from Part A. Use saved files only; no terminal launch or API connection is needed.

Release sources: BLS, BEA, Federal Reserve Board including FOMC statements; ONS and BoE MPC; Eurostat and ECB press calendar; Destatis; BoJ decisions and Statistics Bureau of Japan. Collect all listed statistical/data releases within accessible source coverage, plus named central-bank policy decisions/statements and associated announced press conferences. Do not rank impact. Exclude cancelled events, holidays and speeches from data-release flags. Preserve date-only or unspecified-time records as untimed; never invent a decision time.

For EURUSD count EUR/USD records; GBPUSD GBP/USD; USDJPY JPY/USD. Germany and euro-area releases map to EUR. Use official local clock labels and IANA zones, convert to UTC, then the frozen standard +120-minute/EU-DST broker rule. Broker-label epoch values from Part A must not be mistaken for real UTC.

Flag intervals, fixed before computing outcomes:

- Before entry: `[entry − 30 minutes, entry)`.
- Inside trade life: `[entry, exit)`.
- Before an SL exit: `[exit − 10 minutes, exit]`, applicable to broker-comment SL exits (including break-even SL exits).

Use tick-matched millisecond entry/exit times. A date-only event with a possible local-day interval intersecting a flag interval makes an otherwise unflagged result UNKNOWN. Missing or incomplete source coverage must be reported; no listed match is not a proven release-free interval.

R denominator: the original pre-send `native_SL_loss` from the frozen run's SIZING line matching the actual entry time, final volume and initial SL. Net R is the deal's realised net divided by that planned initial risk. Validate all matches. Full stop-outs and break-even stop exits are classified from broker exit comments and the configured exit SL versus the initial SL and entry price, not from the sign of profit alone.

For each flag compare YES with NO LISTED MATCH, keeping UNKNOWN separate. Explicitly qualify comparisons if source coverage is partial. Provide counts, net, win rate (strictly positive net), average R, full stops, break-even exits, worst dollars and worst R. No significance test or causal interpretation. Cells with fewer than ten observations are labelled small.

For the ten previously selected adverse windows, use the nearest currency-relevant listed release at/before the window start and at/after its end. Also identify any release inside a window. Minutes are measured from the appropriate boundary. Unknown-time records cannot be ordered as exact neighbours; preserve that limitation. Do not change the selected windows.

Hour tables use broker entry hour. Count unique listed timed records in that broker hour over the 65 weekdays; give per-pair relevant-currency counts and a combined unique-event count. Keep untimed records separate. Store snapshots, retrieval dates, source coverage and reproducible analysis under this directory and stop after the report.

Part A's profitable held trades do not establish that news helped or that a 15:00 exit would cost a particular amount. That counterfactual was not run. Within the historical sample, US 08:30 EDT was 12:30 UTC / 15:30 broker / **13:30 Lagos**; its Lagos conversion was not 14:30–15:30 during this sample.
