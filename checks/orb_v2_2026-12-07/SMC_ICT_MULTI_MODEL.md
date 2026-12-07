# ORB + SMC + ICT parallel research engine — v1.05

Status: source candidate only. No native compilation, tester execution, profitability validation, installation or live activation has been performed. The main branch and installed EA are unchanged. This is a deterministic OHLC approximation of discretionary ICT/SMC concepts, not a certified reproduction of a complete mentorship or evidence of institutional orders.

## Enable all detectors

Set InpEntryModel=3 (ENTRY_MULTI), InpTouchEntry=false. All twelve InpMulti* toggles default true. InpICTMinAgreement=1 permits any qualifying detector; higher values require multiple distinct model bits but are NOT independent statistical confirmations. The original baseline remains the default entry model for old presets. The all-models research preset is for an isolated tester, not deployment.

| Bit | Model | Exact implementation summary |
|---:|---|---|
| 1 | ORB baseline | Fresh buffered range close |
| 2 | Momentum | Fresh close plus directional body and close location |
| 4 | Retest | Fresh breakout arms a bounded state; later boundary rejection |
| 8 | Continuation | Strong structure-breaking impulse, compact 1–3 candle consolidation, continuation close |
| 16 | FVG | Three-candle gap around displacement; first intact-zone rejection |
| 32 | Order block | Last opposing candle within 3 bars before displacement; first full-candle-zone rejection |
| 64 | OTE | 62–79% retracement of bounded impulse leg, intact first rejection |
| 128 | Sweep/MSS | Prior opposite ORB/rolling-extreme sweep and reclaim, directional displacement through prior rolling structure, FVG rejection |
| 256 | Silver Bullet-inspired | Sweep/MSS/FVG model inside NY-local 03–04, 10–11 or 14–15 windows; displacement, confirmation and execution must be in a window |
| 512 | IFVG | Opposing gap closed through by the impulse and first rejection from inverted side |
| 1024 | Breaker | Prior opposing displacement's block broken by the new impulse, then first flipped-zone rejection |
| 2048 | Power of Three | ORB accumulation, opposite boundary sweep and fresh displacement breakout |

These all require a directional close beyond the ORB buffer (retest retains its original buffer), available closed-bar history, active session and cutoff, existing spread/trend/news guards and acceptable execution quote. An advanced ICT setup must originate at a recent ORB breakout. Pure countertrend range reversals are deliberately excluded; Silver Bullet windows outside enabled ORB entry sessions cannot trade. A separate session-B NY experiment is needed to cover NY windows. Rolling extremes are liquidity proxies, not a full swing hierarchy or order-book data. ATR buffer at advanced detection is current closed ATR, not reconstructed historical buffer. No SMT divergence, cross-asset feeds, weekly/daily dealing-range narrative, full equal-high/low clustering, Judas Swing or standalone Turtle Soup model yet.

## Controls

InpICTStructureBars=8; InpICTSetupBars=12; InpICTDisplacementATR=0.8; InpICTMinGapATR=0.05; InpICTSweepATR=0.05. All are research hypotheses, not fitted settings. Optional H1 higher-high/higher-low bias (short symmetric), optional NY killzones 02–05 or 07–11. Current chart session still controls trading.

One signal direction per session/candle; model bitmask is logged and appended to broker order comment as |M<number> (e.g. 3=baseline+momentum). One position per symbol, no multiplying risk by number of models. The existing order reservation, margin, volume, hard SL, cooldown/cutoff, history and retry paths remain. Multi-mode blocks additional symbol entries while any retained session has an unresolved reservation/ambiguous send. Session/day guards still apply; no portfolio-wide cross-symbol cap added. A position can preclude later independent entries; model attribution is not an independent P&L estimate. Pending retest is memory-only and setup scans exclude impulses before attachment.

## Exits

Optional InpICTStructuralStop uses youngest matching advanced setup's invalidation extreme with ATR padding (0.10); multiple detectors at same impulse use the outermost invalidation, not automatically the tightest; no position sizing change. PO3/retest have their own structural candidates; plain ORB falls back to configured stop. Optional InpICTLiquidityTarget chooses nearest prior-day or confirmed recent pivot beyond signal close; reject target with less than InpICTMinTargetR (1.5) from current executable price after stop rounding. If no known target exists, retain configured target mode. Shared broker SL/TP, BE, partial and trailing management remain. Opt-in V2 failed breakout exit can close on 2 full post-entry closes beyond broken ORB boundary, even while losing; it does not change other hold policies. No new trailing or stagnation logic yet.

## Verification protocol

1. Compile with MetaEditor and run ORB_SelfTest in an isolated terminal; added tests cover predicates, masks, zones, OTE and NY windows. They are not yet executed. Check compilation before considering presets.
2. Exact frozen baseline regression on previous date ranges, compare trades and protection. Test each bit independently, then all enabled, then leave-one-out, with matching data and costs; retain every result, including zero-trade cases.
3. Native integration fixtures for bullish/bearish signals, formation order, first touch, pre-attachment and data gaps, NY DST and cutoff, multiple agreeing detectors, conflicting sessions, uncertain order, retry/quotes, structural stops/target RR, missing liquidity target, exit latch and restart. Verify one position per symbol and no SL widening. Confirm order comment attribution survives broker fills and history.
4. Use Headway real ticks, existing independent pair research settings (not a live recommendation). Compare all arms with net expectancy, PF, drawdown, win/loss/flat, MFE/MAE, actual cost and $7/lot round-trip sensitivity. Use paired same-date baseline, report model opportunity count as well as executed trades. Previous Dec 2026–May 2027 holdout remains reserved and incomplete; do not tune on it.
5. Freeze selected candidate before holdout and separately authorized forward demo. Do not merge/deploy until reviewed and validated.

Sources for terminology (not performance evidence): https://edgeofict.com/learn/mentorship-2022/2022-ict-mentorship-episode-6 ; https://cmcmarketsfunded.com/learn/optimal-trade-entry/ .
