"""Build review artifacts from completed native runs, without trading or retesting."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime,timezone
import csv,json,re,hashlib,shutil,zipfile
ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent.parent
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def csvread(name):return list(csv.DictReader((ROOT/name).open(encoding='utf-8-sig')))
def write(name,text):(ROOT/name).write_text(text,encoding='utf-8')
def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])+'\n'
def pct(x):return f'{float(x)*100:.4f}%'

def main():
    impact=read('STEP2_summary.json');reg=read('REGRESSION_summary.json');build=read('build_manifest.json')
    old=csvread('STEP2_all_137_trades.csv');units=csvread('UNIT_table.csv');boundary=csvread('UNIT_boundary.csv');ranges=read('range_results.json')
    assert len(old)==137 and len(units)==35 and len(boundary)==1 and len(ranges)==8
    assert all(r['check']=='PASS' for r in units+boundary)
    assert all(r['diagnostic_status']=='MATCH' for r in ranges)
    ea=build['files']['ORB_EA.ex5']
    summary_table=table(['Saved run','Trades','Mean SL loss / budget','Maximum','Above 1.00','Above 1.05'],[[s,d['trades'],pct(d['mean_ratio']),pct(d['max_ratio']),d['over_1'],d['over_1_05']] for s,d in impact.items()])
    sl_rows=[r for r in old if r['initial_SL_decomposition_applicable']=='True' and float(r['realised_loss_minus_budget_USD'])>0]
    sl_table=table(['Symbol / date','Budget $','Native original-SL loss $','Sizing delta $','Entry quote proxy delta $','Exit cash delta $','Realised loss $'],[[r['symbol']+' '+r['date'],f"{float(r['budget_exact_USD']):.5f}",f"{float(r['native_final_volume_SL_loss_USD']):.2f}",f"{float(r['sizing_delta_actual_fill_risk_minus_budget_USD']):+.5f}",f"{float(r['entry_reference_cash_delta_USD']):+.2f}",f"{float(r['original_SL_exit_cash_delta_including_conversion_rounding_USD']):+.2f}",f"{-float(r['net_profit_USD']):.2f}"] for r in sl_rows])
    write('STEP2_IMPACT.md',f'''# Step 2: all 137 saved forex trades

**No saved forex trade had native initial SL risk above its own budget.** Minimum-lot quantization did not cause the realised forex overshoots. The old sizing was occasionally conservative: the revalidation changes one USDJPY lot and reduces its recorded profit by $0.72. EURUSD and GBPUSD are unchanged. This is a small forex sizing effect, alongside a material crypto precision defect.

{summary_table}
The ratio uses **OrderCalcProfit at the actual final volume**, stored actual entry fill and original SL, divided by equity at the signal × 0.005. This is a native API calculation, not minimum-lot multiplication. See [all 137 rows and decomposition columns](STEP2_all_137_trades.csv), [summary data](STEP2_summary.json) and [reproduction code](impact.py).

These were separate, single-position tester runs. Equity before entry equals the preceding balance: there were no other open positions or entry fees. That reconstructs each signal's budget; the combined portfolio equity is not substituted. All 137 fills match the executable Ask/Bid of the first tick of the corresponding signal M5 bar, in the same logged second. The preceding closed M5 Bid close is retained separately in the CSV and is not used as an executable buy quote.

## Sizing versus slippage

The CSV reports both requested views without counting entry differences twice:

* **Sizing metric requested:** native risk using the actual entry fill minus budget. This already incorporates any entry-price change.
* **Additive decomposition for original-SL exits:** (native risk at first executable signal-bar quote − budget) + (native risk at actual entry fill − native risk at that signal quote) + (native cash loss at actual exit − native loss at original SL) + realised/native cash residual = realised loss − budget.
* The entry component is a **quote-based proxy**. Saved market Orders have `Price=0`, and no submitted request price/millisecond is stored. Exact broker execution slippage cannot be independently recovered. The proxy is $0.00 for all 137; this is not a claim that live execution slippage is zero.
* The exit cash delta includes the exit-price change and its JPY conversion/cent-quantization effect. A separate adverse price-distance column is provided. For USDJPY, USD cash conversion uses the hypothetical closing price, not today's tick value. Commission/swap and any cash rounding difference are retained in the residual.
* TP, BE-stop, guard and time exits have a different intended exit. An original-SL slippage decomposition is marked inapplicable for them, rather than treating their whole return as slippage.

These are **all five original-SL exits whose realised loss exceeded budget**:

{sl_table}
GBPUSD 22 July: budget $4.965; entry 1.33798, SL 1.33851, 0.09 lot → native initial risk **$4.77**. Buy-to-close filled at 1.33857, six points/0.6 pip beyond SL → **+$0.54** loss. Thus −$0.195 sizing headroom + $0 entry quote delta + $0.54 exit delta = **+$0.345** realised budget excess; loss $5.31. This confirms the supplied explanation.

The worst EURUSD original-SL budget difference is still below budget: 5 October, $4.96 initial risk plus $0.08 exit difference = $5.04, versus its actual **$5.06175** budget. Comparing every trade with the initial account's $4.965 would misstate later risk.

The native calculations use this terminal's current Headway symbol specifications and historic stored prices. Those are the same environment as the saved tests; historical changes in contract specifications were not independently reconstructed. Actual exit-cash calculations reconcile with saved realised deals to cent precision. [MQL5 documents OrderCalcProfit as an account-currency estimate under current market conditions](https://www.mql5.com/en/docs/trading/ordercalcprofit).
''')
    allocated=[r for r in units if r['result']=='ORB_SIZE_OK'];blocked=[r for r in units if r['result']=='ORB_SIZE_MINIMUM']
    unit_table=table(['Symbol','Side','Entry','SL','Budget $','Lots','Native SL loss $','Ratio','Result'],[[r['symbol'],r['type'].replace('ORDER_TYPE_',''),r['entry'],r['SL'],r['budget'],r['lots'] if r['result']=='ORB_SIZE_OK' else 'BLOCK',r['final_native_loss'] if r['result']=='ORB_SIZE_OK' else '—',pct(r['ratio']) if r['result']=='ORB_SIZE_OK' else '—',r['check']] for r in units])
    write('UNIT_TABLE.md',f'''# Native sizing unit table

**35 primary cases passed: {len(allocated)} allocations within budget and {len(blocked)} correct minimum-lot blocks.** EURUSD, GBPUSD, USDJPY and XAUUSD each have four stop distances in both directions. Each crypto symbol has exactly one distinct fixture; there were no crypto backtests. These are synthetic entry/SL fixtures evaluated against real broker symbol specifications, not recommendations or observed strategy signals.

The script includes the **same ORB_Sizing.mqh function called by the EA**, and independently calls OrderCalcProfit again at the returned volume. It never submits orders. Each admitted case passes native loss / budget ≤ 1.00, with **no tick or money tolerance**. A minimum-lot block passes only when native minimum-lot loss exceeds budget. A blocked row has no allocated risk or meaningful ratio.

{unit_table}
## Final-check step-down boundary

A separate USDJPY fixture exercises the new reduction loop with actual native calculations, rather than only checking cases where the first candidate fits. SELL 160.000 → SL 160.050, reference 100 lots / $3124.02 loss, budget **$2.188407**. The estimate initially floors to **0.07**, but its native loss is **$2.19**, above budget. The shared function reduces it to **0.06**, native loss **$1.87**, ratio **85.4503%**. **PASS**. This adds one forex case, for **36 distinct cases total**; no extra crypto scenario was added.

[Primary CSV](UNIT_table.csv), [actual script output](UNIT_actual_experts.log), [shared-function harness](ORB_Sizing_Units.mq5), [boundary CSV](UNIT_boundary.csv), [boundary fixture](final_check_boundary_fixture.json), [boundary harness](ORB_Sizing_Boundary.mq5). Both harnesses compiled with 0 errors/0 warnings. Their CSVs are written by native MQL5 execution in the installed terminal.

The strongest remaining limit is execution: final-volume native sizing is checked **before the request**, at its intended quote and SL. A different entry fill, stop slippage, gaps, commissions or swaps can make realised loss exceed that estimate. Fixed-lot mode deliberately does not enforce the percentage budget.
''')
    regression_table=table(['Symbol','Old → new trades','Lot changes','Old → new net $','New mean ratio','New max ratio','Over budget'],[[d['symbol'],f"{d['old_trades']} → {d['new_trades']}",d['changed_lot_trades'],f"{d['old_net']} → {d['new_net']}",pct(d['mean_new_ratio']),pct(d['max_new_ratio']),d['over_budget']] for d in reg['forex']])
    skip_table=table(['Symbol','EMA','Spread','Min lot','Weekday','Other'],[[d['symbol']]+[d['block_counts'][k] for k in ['EMA','spread','minimum_lot','weekday','other_filter']] for d in reg['forex']])
    write('REGRESSION.md',f'''# Native regression results

All four required regressions passed their sizing/mechanics checks. Actual tester presets and all 76 inputs were verified from the resulting native log. Forex tests used M5, **Every tick based on real ticks (Model 4)**, $993 USD, 1:1000, zero simulated latency, percentage sizing 0.5%, verbosity 2, original distinct magics 26021101/102/103, 22 July–20 October inclusive (ToDate 21 October, exclusive). All other inputs match the frozen defaults. Every run reports 100% real ticks. No optimisation was performed.

{regression_table}
There are **137 sizing log lines for 137 accepted entries**. Each logged budget, final volume and full-volume native loss matches the corresponding entry and independent API audit. Every entry time/direction/price, initial SL/TP, exit time/fill/reason and BE modification time/count matches the saved forex baseline. There were no entry/modify/close errors.

## Every difference

Only **USDJPY 19 August 08:35** changes volume: 0.06 → **0.07**. Entry SELL 159.211, SL 159.325, TP 158.983; equity $1002.74, budget **$5.0137**. The old minimum-lot native loss $0.72 implies $72/lot and floors the lot to 0.06. A large-volume estimate removes that conservative cent effect: the new native full-volume check is **$5.01**, ratio **99.9262%**, and permits 0.07. It closes at the same original SL/time; the loss changes −$4.29 → **−$5.01**. This is the entire $0.72 net difference.

All later USDJPY equity/budgets consequently use $0.72 less equity / $0.0036 less risk budget. No later lot-step boundary changes. [Per-trade comparison, including every later budget](REGRESSION_all_137_trades.csv). EURUSD and GBPUSD have no lot, fill or P/L difference. Summed standalone forex net becomes **+$84.23**, versus +$84.95. This sum does not replace the old tick-level portfolio drawdown reconstruction; no new combined-portfolio drawdown was computed.

Skip counts are unchanged, including pre-existing incomplete-range days (EURUSD one, GBPUSD two, USDJPY none):

{skip_table}
## Fixed-lot gold regression

The earlier 47-trade gold preset used a **$994** deposit and verbosity **1**, fixed mode `InpSizing=1`, 0.01 lot, original magic 26021001. That exact preset/deposit was reused so this is comparable with the old gold test. M5 real ticks, same inclusive dates, **37,629,891 ticks**, 17,845 bars, 65 complete ranges. All 47 opening/closing fills, initial SL/TP, volumes, per-trade P/L, BE modification times and counts match. **21** once-only BE moves, **one** 17:00 time exit, **two** daily-equity guard closes, net **−$56.93**, 52 EMA / 2 spread blocks; no execution errors. No new entry after cutoff or second entry per session.

The old gold report predates the existing forex-stage close-reason tags: the current guard/time-close comments contain `ORB|DAILYLOSS` / `ORB|TIMEEXIT`. Those tags already exist in [the frozen pre-sizing source](before/ORB_EA.mq5); they were not introduced by this fix. Mechanics and cash results match. Fixed-lot P/L is retained only as a regression fingerprint.

Native reports and complete journals: [EURUSD](EURUSD/EURUSD.htm), [GBPUSD](GBPUSD/GBPUSD.htm), [USDJPY](USDJPY/USDJPY.htm), [XAUUSD](XAUUSD/XAUUSD.htm). Each folder contains Orders, Deals, actual input preset, agent/tester logs and the independent per-trade audit. [Summary data](REGRESSION_summary.json).
''')
    range_table=table(['Symbol','2025 date','Server window','M1 / M5 bars','High','Low','Mismatch'],[[r['symbol'],r['date'],'08:00–08:30','30 / 6',r['printed_high'],r['printed_low'],'None'] for r in ranges])
    write('CLOCKS_AND_RANGES.md',f'''# Session clock and autumn range checks

`InpZoneA=0` is **ORB_SERVER**, not a city. Its 08:00 label remains 08:00 broker-server time. InpBrokerUTCMinutes=120 is the **standard** offset; InpBrokerDST=1 is **ORB_DST_EU**, adding 60 minutes during EU DST. ORB_Common.mqh uses the last Sunday in March/October at 01:00 UTC. This is an explicit rule, not inferred from the PC clock or tester TimeGMT.

| Date/season, under configured EU broker rule | Broker offset | SERVER 08:00 in UTC | In London | NY 09:30 in server time |
| --- | --- | --- | --- | --- |
| Summer / 24 October 2026 | +03:00 | 05:00 | 06:00 BST | 16:30 |
| 25–31 October 2026 | +02:00 | 06:00 | 06:00 GMT | 15:30 |
| From 1 November 2026 | +02:00 | 06:00 | 06:00 GMT | 16:30 |

The 08:00 server anchor therefore remains **06:00 London local time** in both seasons with these aligned EU/London rules. It is two hours before an 08:00 London-local anchor; it does not shift relative to London in this configuration. The US change affects New York conversion, including the disabled Session B, but does not shift the default SERVER anchor. These values were executed through the actual shared clock functions; see [CLOCK_UNIT lines](UNIT_actual_experts.log).

[Headway's published 2025 notice](https://hw.online/company-news/metatrader-server-time-changes-due-to-the-wintertime-shift/) explicitly says its server moved GMT+3 → GMT+2 on the European 26 October change, before the US change on 2 November. [GOV.UK](https://www.gov.uk/when-do-the-clocks-change) lists 25 October for the 2026 UK change; [NIST](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst) lists 1 November for the 2026 US change. The 2026 broker transitions have **not happened yet** at this validation's 22 October local date; the mapping above is the configured projection, corroborated by the broker's 2025 notice, not an observation of future server ticks.

Default schedule remains range **[08:00,08:30)**, cutoff **12:00**, session end **17:00**, all in SERVER time. Empty InpExitTime parses to the sentinel −1 and ORB_MakeWindow uses the session end, so the default hard exit is **17:00**, not 00:00. No anchor, input or time code was changed.

## Actual unchanged ORB_Range_Check execution

The installed Navigator script was run for both requested symbols on all four requested dates, ORB_SERVER, 08:00, 30 minutes, +120 standard and EU DST. Its printed results match independently exported broker M1 and M5 **chart series**. Each case has 30 contiguous M1 bars and six M5 bars; all eight highs/lows and window labels match.

{range_table}
2025 conversions: 24 October SERVER08 = 05 UTC; 27/31 October and 3 November = 06 UTC. NY09:30 maps 16:30 / 15:30 / 15:30 / 16:30 server respectively, across the EU/US mismatch week. SERVER ranges remain at 08:00 on all dates, as intended by that enum.

[Actual Experts output](diagnostic_experts.log), [machine-readable comparisons](range_results.json), [Experts screenshot](autumn_experts_screen.png). The per-symbol `ranges/` folders retain each M1/M5 CSV and reference/verified JSON. This is a numeric comparison with the chart's underlying broker bars, **not a claimed manual crosshair measurement**. The historical broker bar labels contain no independent UTC feed; agreement alone cannot prove the UTC offset. The published broker rule supplies that corroboration.
''')
    write('ROOT_CAUSE.md','''# Root cause and scope

The defect is confirmed in the frozen `before/ORB_EA.mq5`: native minimum-volume calculation at **612**, per-lot extrapolation at **616**, and final flooring at **619**. The exact original block (611–619) is:

```cpp
      double loss=0;
      if(!OrderCalcProfit(direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,_Symbol,minimum,entry,sl,loss) || loss>=0)
         return Filter(false,"OrderCalcProfit unavailable/invalid");
      minimum_loss=-loss;
      budget=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;
      lots=budget/(minimum_loss/minimum);
   }
   double raw_lots=lots;
   lots=VolumeFloor(MathMin(lots,maximum));
```

The actual native loss is quantized in account currency at the tiny reference volume. Scaling that result by lot count amplifies its relative error. This is observed native calculation behavior; it is not established that every symbol uses simple nearest-cent rounding. SOL's $0.038 → $0.03 difference is greater than half a cent, so a blanket half-cent bound would be unsupported.

Native SOL counterexample, saved from the original investigation: BUY 99.94, SL 99.56, contract 10, minimum lot 0.01. Exact linear loss at minimum = (99.94−99.56) × 10 × 0.01 = **$0.038**. Native minimum loss = **$0.03**. Old per-lot estimate $3; $4.965 / $3 → floor **1.65 lots**, whose actual full-volume native loss is **$6.27** (126.2840% of budget). The entry/SL fixture was derived from a historical SOL range; it was not a filled trade or proof of an actual breakout.

The new shared native unit fixture reproduces the $0.03 minimum calculation and returns **1.30 lots / $4.94**, ratio 99.4965%. ETH's single fixture returns 0.66 / $4.89; BTC's returns 0.04 / $4.00. Crypto symbols remain research-only/close-only in the account snapshot, with no new crypto backtests or spread changes.

## Minimal correction

`ORB_Sizing.mqh` is a new calculation-only shared helper. It obtains a valid large reference volume (the broker's step-aligned maximum), derives raw volume from native loss there, floors down, clamps max/volume limit, and calls native OrderCalcProfit at the final candidate. If that loss exceeds budget it decrements by one exact volume step until admitted or below minimum. It never steps upward. The final cash comparison is strict, with no tick tolerance. Missing/invalid calculations block sizing.

The EA calls this helper only for percentage-equity sizing and logs budget, final volume, native loss, intended entry/SL and currency at verbosity 2. The existing minimum-lot rejection text remains. Fixed-lot flooring, SL/TP, margin checks, signals, filters, daily/restart behavior, retries and all 76 input definitions are unchanged. No portfolio cap, account-wide guard inputs, crypto permission preflight or retcode-decoder change was added.

Review [the exact EA diff](source.diff), [shared helper](../../ORB_Sizing.mqh), [native unit table](UNIT_TABLE.md), [saved-trade impact](STEP2_IMPACT.md), and [regression results](REGRESSION.md). The source backup and before/after manifests preserve build provenance.
''')
    write('CHANGELOG.md','''# Sizing precision change — 22 October 2026

* Replaced minimum-lot extrapolation in percentage-equity mode with a large native reference-volume estimate.
* Added a strict native full-volume SL-loss check and downward volume-step reductions until within budget. Unaffordable minimum volume uses the existing rejection message.
* Added verbosity-2 sizing evidence: exact budget, final volume, native SL loss, intended entry/SL and currency.
* Added ORB_Sizing.mqh as a required include and calculation-only native verification harnesses.
* Preserved all 76 input definitions, fixed-lot behavior, entry/exit/BE rules, spread and other filters, clock code, daily guards, retry behavior and recovery semantics.
* Recompiled and installed the EA with 0 errors/0 warnings. Completed the three forex regressions, gold fixed-lot regression, 35 primary native sizing cases, one final-check boundary case, and eight autumn range comparisons.
* Added the 137-trade impact/slippage table and manual retained-state restart procedures. No forward EA activation was performed.
''')
    write('NOT_VERIFIED.md','''# Not verified in this revalidation

* Real terminal-process restart with an open trade, after a naturally fired daily-loss guard, or mid-range. Manual procedures are provided; the prior 68-check synthetic recovery harness remains prior evidence, not a new real restart.
* Exact entry request-to-fill slippage: saved market Orders contain no requested price. The first executable signal-bar quote is a documented proxy, matching every saved fill; millisecond EA request timing is absent.
* Real broker execution, gaps, nonzero latency/requotes, stop slippage bounds, future spread/contract changes, disconnects and notification delivery. Native pre-request cash estimates cannot guarantee realised loss stays below budget.
* Future 25 October / 1 November 2026 server behavior. The shared-rule projection, broker's published 2025 rule and eight 2025 range checks were verified; future ticks do not yet exist.
* A fresh tick-level combined-portfolio drawdown after the one USDJPY volume change. Standalone net sums change from +$84.95 to +$84.23. Old combined drawdown evidence is retained as old-build context and is not asserted as exactly revalidated.
* Manual crosshair measurements on eight historical charts. Actual diagnostic output was compared numerically with independent M1/M5 chart-series exports.
* Crypto strategy/execution revalidation: only one distinct native sizing fixture per BTC/ETH/SOL; no crypto backtests. Baseline spread blocks, close-only restrictions and BTC history failures remain prior findings. Current crypto trade modes are recorded read-only in account_after.json.
* Partial/trailing/news/netting modes, naturally reached consecutive-loss guard and other non-default features. These were not modified or enabled.
* A 2–4 week demo forward run or new profitability assessment. No portfolio cap was added. Forward pass/fail criteria and deployment remain the next review stage requested by the user.
''')
    write('README.md',f'''# Sizing fix and revalidation — 22 October 2026

**The precision defect is fixed.** All 137 saved forex trades were within their own native initial-risk budgets; the saved forex overshoots were exit-fill effects. New regressions preserve all signals and trade counts. One USDJPY trade increases 0.06 → 0.07 within budget, reducing net by $0.72. All 47 gold mechanics match. All 36 distinct native sizing cases and eight autumn range comparisons pass.

* [Step 2 impact table and explanation](STEP2_IMPACT.md) / [all 137 trades CSV](STEP2_all_137_trades.csv).
* [Full native unit table](UNIT_TABLE.md) / [35 primary rows CSV](UNIT_table.csv) / [one boundary row](UNIT_boundary.csv).
* [Regression comparisons](REGRESSION.md) / [all 137 old/new rows](REGRESSION_all_137_trades.csv).
* [Root cause, original lines and correction](ROOT_CAUSE.md), [exact diff](source.diff), [changelog](CHANGELOG.md).
* [Clock interpretation and all autumn comparisons](CLOCKS_AND_RANGES.md).
* [Manual demo restart procedures](MANUAL_RESTART_TEST.md), including restart **after the daily guard fired**.
* [Plain list of unverified items](NOT_VERIFIED.md).
* [Complete source/install package](ORB_sizing_fix_package.zip), [installation notes](package/INSTALL.md), [build identity](build_manifest.json).

The new installed EA compiled in MetaEditor with **0 errors, 0 warnings**:

* Path: `{ea['installed_path']}`
* Size: **{ea['bytes']:,} bytes**
* Modification time UTC: **{ea['mtime_UTC']}**
* SHA-256: `{ea['sha256']}`

Installed and workspace binaries are byte-identical. The old frozen binary/hash and source are in [before_manifest.json](before_manifest.json) and `before/`. The new helper **ORB_Sizing.mqh must also be copied into MQL5/Include** when moving this build to another terminal; the original three-file installation is now a four-source-file installation.

The clock finding is explicit: zone 0 is SERVER; configured 08:00 is 05 UTC in summer and 06 UTC in winter, **06:00 London local time in both seasons**. No anchor or default was changed.

The tester is restored to the EURUSD percentage-risk preset without another run. The actual demo account remains $994.04 with no positions or pending orders; no forward instance was activated. [Read-only final account/symbol snapshot](account_after.json). The user requested tables before defining forward pass/fail criteria, so this delivery stops at revalidation and manual procedures.
''')
    review=ROOT/'prompt1_review/completion.json'
    if review.exists():
        notes={
            'README.md':'**Replacement Prompt 1 review:** the installed production build remains unchanged. The latest [Prompt 1 findings](prompt1_review/README.md) extend sizing verification to [51 distinct native cases](prompt1_review/UNIT_TABLE.md), add the same-stop SOL multi-volume diagnostic, and provide [all 137 trades with explicit signal-close/exit-reference components](prompt1_review/STEP2_all_137_explicit_signal_reference.csv). Earlier 36-case counts below describe the original validation scope. Prompts 2–4 have not been started by this review.',
            'UNIT_TABLE.md':'**Latest table:** see the [51-case replacement-Prompt-1 table](prompt1_review/UNIT_TABLE.md) for multiple stop distances on every crypto symbol. The original 35 primary cases and one boundary case below remain retained evidence from the earlier scope.',
            'STEP2_IMPACT.md':'The replacement Prompt 1 also has an [explicit confirming-close reference decomposition for all 137 trades](prompt1_review/STEP2_all_137_explicit_signal_reference.csv). [Its findings](prompt1_review/README.md) distinguish Bid-close-to-fill movement, executable-quote comparison, planned TP/BE outcomes and execution differences. The native sizing ratios below remain unchanged.',
            'ROOT_CAUSE.md':'The replacement Prompt 1 has a fresh [same-stop native SOL calculation at six volumes](prompt1_review/SOL_same_stop_multiple_volumes.csv), including 0.01, 0.10, 1.00, 1.30, 1.65 and 100 lots. [Review findings](prompt1_review/README.md). No further production code change was needed.'
        }
        for name,note in notes.items():
            p=ROOT/name;head,body=p.read_text(encoding='utf-8').split('\n',1)
            p.write_text(head+'\n\n'+note+'\n'+body,encoding='utf-8')
        p=ROOT/'CHANGELOG.md';p.write_text(p.read_text(encoding='utf-8')+'\nReplacement Prompt 1 evidence review: no production code or binary change. Added a six-volume SOL diagnostic, multiple crypto stop distances (51 total distinct native cases), explicit signal-close/exit-reference decomposition for all 137 saved trades, and a fresh installed-hash/account check. Completed regressions of the identical installed build were reused. Prompts 2–4 remain separate.\n',encoding='utf-8')
        p=ROOT/'NOT_VERIFIED.md';text=p.read_text(encoding='utf-8').replace('only one distinct native sizing fixture per BTC/ETH/SOL; no crypto backtests.','the latest Prompt 1 table covers three stop distances in both directions per BTC/ETH/SOL, using read-only native calculations; no crypto backtests.')
        p.write_text(text,encoding='utf-8')
    package=ROOT/'package';package.mkdir(exist_ok=True)
    paths={'Experts':['ORB_EA.mq5','ORB_EA.ex5'],'Include':['ORB_Common.mqh','ORB_Sizing.mqh'],'Scripts':['ORB_Range_Check.mq5','ORB_Range_Check.ex5']}
    for folder,names in paths.items():
        dest=package/'MQL5'/folder;dest.mkdir(parents=True,exist_ok=True)
        for name in names:shutil.copy2(PROJECT/name,dest/name)
    for name in ['CHANGELOG.md','build_manifest.json']:shutil.copy2(ROOT/name,package/name)
    (package/'INSTALL.md').write_text('''# Install this exact build

Open the intended MT5 terminal's File > Open Data Folder. Copy the enclosed MQL5 tree into that folder:

* Experts/ORB_EA.mq5 and ORB_EA.ex5
* Include/ORB_Common.mqh **and Include/ORB_Sizing.mqh**
* Scripts/ORB_Range_Check.mq5 and ORB_Range_Check.ex5

Both includes are required because the EA uses angle-bracket includes. Recompile ORB_EA.mq5 in that terminal's MetaEditor and require 0 errors/0 warnings; recompile the diagnostic too if replacing its compiler/platform. A separately compiled binary can have a different hash, so record its own identity. For this supplied native build, build_manifest.json records the exact tested .ex5 size/time/hash. Refresh Navigator. Loading a tester preset does not authorize live-chart EA activation. Keep the frozen forex inputs and distinct magics. Crypto remains parked; do not change spread thresholds to force entries.
''',encoding='utf-8')
    with zipfile.ZipFile(ROOT/'ORB_sizing_fix_package.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in package.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(package))
    print('Wrote impact/unit/regression/clock/root-cause/changelog reports and complete install package',flush=True)

if __name__=='__main__':main()
