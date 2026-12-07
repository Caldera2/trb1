# TRB1 V4.1 architecture comparison preregistration

Frozen reference is V4 commit **83859ac**. The existing 375 comparisons, their results and the December 2026–May 2027 reserved holdout retain their original scope. This registration establishes new hypotheses for future data. The controlled fixture checks in V4.1 establish implementation behavior.

## Arms and scope

Compare the original V4 detector pipeline with a second arm that keeps the same mathematical predicates and gives four models independent routing. Use FVG, OTE, BPR and Silver Bullet across the five registered instruments, for 20 paired detector–instrument cells. All 21 detectors remain available. ORB, Momentum, Retest and Power of Three retain their opening-range definitions throughout.

- FVG, OTE and BPR use the instrument's configured A/B market hours from session start to its original cutoff. The formation and any required confirmation must close in one session. They can evaluate when that session lacks a valid opening range. Structural stops come from their existing pattern predicates, and the liquidity map uses only independently available closed-bar levels plus an opening range when one exists.
- Silver Bullet uses its original three New York windows, including DST conversion, expiry at window end, and the existing sweep, displacement and first FVG rejection rules. Formation and confirmation must occur in the same Silver Bullet window. It uses the model's own window without waiting for an unrelated ORB range or cutoff.
- Baseline and independent arms use identical quote/timeframe integrity, higher-timeframe inputs, broker stop and freeze distances, spread checks, minimum-lot sizing, permitted risk, portfolio limits and fixed V4 exits. Remove only the routing dependency described above. If an instrument lacks a required price series or eligibility check, record the missing stage.
- Keep any bug correction identified by V4.1 in named, separate fixture arms. An integrity fix may motivate a later hypothesis. It is outside the primary routing comparison.

## Outcomes and gate

Primary outcome is the per-broker-day paired difference in the rate of distinct, causally valid formations reaching Shadow eligibility per scheduled directional scan. Use the union of the arms' scheduled bars, including routing rejections in the original arm. Report formation, rejection, overlap and fixed-replay counts separately. Deduplicate by model, symbol, side and formation identity, screen overlapping replay paths within each arm, use broker-date clusters and apply Holm across the 20 cells. Compare each provider on its own clock and cost schedule. Historical Headway qualification requires Headway data.

Keep the candidate frozen until two disjoint chronological, pre-holdout Headway blocks with verified Bid/Ask are available. Eligibility needs at least 10 distinct broker dates per block with valid routing exposure and at least 20 paired nonoverlapping observations per block and 60 in total for any subsequent entry-edge test. An increase in eligibility is an architecture result only. An entry model would still need positive net expectancy under realistic stress and chronological stability, with all three V4 matched controls and uncertainty requirements. Set exact previously unscored blocks in a dated manifest before any historical comparison. No multiple profitability passes or parameter changes are permitted under this registration.

Use Shadow for both arms. Each detector may qualify independently of other detectors. The broker route remains disabled, the Restricted allowlist remains empty and the Headway operating terminal remains outside the research runs.
