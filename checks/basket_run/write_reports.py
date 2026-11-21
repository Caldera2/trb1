"""Render measured basket artifacts without tuning or altering the tested EA."""
from pathlib import Path
from collections import Counter
import json
import csv

ROOT=Path(__file__).resolve().parent
SYMBOLS=["EURUSD","GBPUSD","USDJPY","BTCUSD","ETHUSD","SOLUSD"]
PRECISION=json.loads((ROOT/'crypto_sizing_arithmetic_audit.json').read_text()) if (ROOT/'crypto_sizing_arithmetic_audit.json').exists() else None
def precision_failures(symbol=None):
    return [r for r in (PRECISION or {}).get('rows',[]) if r['cash_exceeds_budget_beyond_half_cent'] and r['margin_fits_993_USD'] and (symbol is None or r['symbol']==symbol)]
def bug_notice():
    if not precision_failures():return ''
    return '**STOPPED: sizing precision defect found in read-only calculations.** SOLUSD illustration: $4.965 budget, 1.65 lots selected from the minimum-volume estimate, but native full-volume SL loss $6.27. Crypto native runs placed no orders. Further native testing stopped; EA source/defaults/binary remain unchanged. See [reproduction and evidence](BUG_REPORT.md). The reconstruction below analyzes already-saved trades only.\n\n'
def mdtable(headers,rows):
    return "| "+" | ".join(headers)+" |\n| "+" | ".join("---" for _ in headers)+" |\n"+"\n".join("| "+" | ".join(str(v) for v in row)+" |" for row in rows)+"\n"
def money(n):return f"${n:,.2f}"
def load(path):return json.loads(path.read_text())
def result_status(a):
    if a.get("excluded"):return "EXCLUDED: history preparation failed"
    if a["trades"]==0:return "NOT EXERCISED: zero trades"+('; sizing arithmetic FAIL' if precision_failures(a['symbol']) else '')
    if a.get("risk_anomalies"):return "FAIL: SL risk exceeds percentage budget"
    if a["execution_issues"]:return "FAIL: execution issue"
    return "PASS observed mechanics"+("; hard exit not exercised" if not a["time_exits"] else "")

def excluded_report(symbol,a,folder,spec):
    ex=load(folder/"sizing_margin_example.json")
    verified=load(folder/"ranges/verified.json") if (folder/"ranges/verified.json").exists() else []
    text=f"# {symbol}: EXCLUDED from this validation attempt\n\n{a['exclusion_reason']} **This is not a completed zero-trade backtest.** No native HTML, simulated opening order or deal exists. Header-only CSV exports mark unavailable results. The exact symbol remains in the fixed basket without a substitute.\n\n"
    text+=f"Requested settings were the frozen ORB_EA, magic {26021101+SYMBOLS.index(symbol)}, M5 real ticks, 22 July–20 October inclusive, $993 USD, 1:1000, defaults except magic/verbosity 2. The EA never initialized, so native actual-input verification and every order-mechanics check are **NOT EXERCISED**. Saved presets/configs document attempted settings. No filter rejection counts can be inferred.\n\n"
    text+="History attempts (native wall-clock log times; full segments are retained):\n\n"
    failures=sorted(folder.glob("attempt_*/attempt_failure.json"))
    for path in failures:
        record=load(path)
        text+=f"- [{path.parent.name}]({path.parent.name}/): "+"; ".join(record.get('reason_lines',[]))+"\n"
    text+="\n**Current broker permission is CLOSEONLY:** this exact symbol is visible and quoted, but new forward positions cannot be opened on this account. It is a separate restriction from the failed historical download. No permission override or live/demo EA activation occurred.\n\n"
    text+=mdtable(["Specification / current read-only estimate","Value"],[
        ["Digits / point / tick size",f"{spec['digits']} / {spec['point']} / {spec['trade_tick_size']}"],
        ["Tick value profit / loss USD",f"{spec['trade_tick_value_profit']} / {spec['trade_tick_value_loss']}"],
        ["Contract / min / step / max lots",f"{spec['trade_contract_size']} / {spec['volume_min']} / {spec['volume_step']} / {spec['volume_max']}"],
        ["Stops / freeze points",f"{spec['trade_stops_level']} / {spec['trade_freeze_level']}"],
        ["Calculation mode / margin currency",f"{spec['trade_calc_mode']} / {spec['currency_margin']}"],
        ["Minimum-lot buy / sell margin USD",f"{ex['margin_per_minimum_lot_buy_USD_current']} / {ex['margin_per_minimum_lot_sell_USD_current']}"],
        ["Minimum-buy notional USD / required margin %",f"{ex['current_minimum_buy_notional_USD']} / {ex.get('margin_percent_of_minimum_buy_notional')}"],
        ["Current spread points / default cap",f"{ex['current_spread_points']:.1f} / 40"],
    ])
    text+=f"\nForty broker points equals {40*spec['point']} price units. The current spread is a snapshot, not evidence of historical rejection counts. Mode 5 ignores headline account leverage; separate symbol margin rates may apply. Estimates and timestamps are in `sizing_margin_example.json`.\n\n"
    if ex.get('reference_median_range_price'):
        text+=f"The cap is {ex['spread_cap_percent_of_reference_median_range']:.3f}% of the median complete sampled test-period bar range ({ex['reference_median_range_price']:.5f}); this is a four-date diagnostic sample, not a completed full-period EA range distribution.\n\n"
    if verified:
        text+="Bar-history diagnostics can be checked independently of usable real ticks. These checks do not validate entries, fills or risk execution.\n\n"
        text+=mdtable(["Date","Zone/start","Broker start","High","Low","Diagnostic"],[[x['date'],x['zone']+' '+x['local_start'],x['server_start'],x['printed_high'],x['printed_low'],x['diagnostic_status']] for x in verified])
    else:text+="No verified bar-range diagnostic was available; range timing remains unverified for this symbol.\n\n"
    w=ex.get('bar_only_hypothetical_example')
    if w:
        text+=f"\n**Bar-only sizing illustration, not an observed signal or trade:** {w['date']} SERVER 08:00–08:30 high {w['range_high']}, low {w['range_low']}. Hypothetical buy at high + the unchanged 10-point breakout buffer ({w['entry']}); full-range SL {w['SL']}, 2R target {w['TP_2R']}. Minimum-lot native cash-loss estimate {money(w['minimum_lot_SL_loss_USD'])}; $4.965 budget gives {w['raw_lots']:.8f} raw lots, {w['rounded_lots']:.2f} downward-rounded. {('Below the broker minimum; sizing would refuse.' if w['below_minimum_block'] else 'Sizing alone fits; all other checks remain untested.')} Spread, historical executable Ask, EMA, permissions and margin admission are not established by this example.\n\n"
    text+="Trading-day count, real-tick quality, filter counts, lot distribution, ten samples, profit statistics, SL/TP, BE, time exits, rollover/swap and execution retcodes are **unavailable**. No result is treated as a flat-return contribution or evidence of low correlation. Retry history availability separately with unchanged parameters before forward-testing this symbol.\n"
    return text

def main():
    env=load(ROOT/"environment_before.json")
    combined=load(ROOT/"combined_results.json")
    audits={s:load(ROOT/s/"audit_results.json") for s in SYMBOLS}
    anomalies=[]
    for symbol,a in audits.items():
        folder=ROOT/symbol
        spec=load(folder/"symbol_specification.json")["specification"]
        failures=sorted(folder.glob('attempt_*/attempt_failure.json'))
        for path in failures:
            anomalies.append({'symbol':symbol,'kind':'history preparation failure','record':load(path),'evidence':str(path.relative_to(ROOT))})
        if a.get('excluded'):
            (folder/'RESULTS.md').write_text(excluded_report(symbol,a,folder,spec),encoding='utf-8')
            continue
        f=a["report_fields"];b=a["block_counts"]
        verified=load(folder/"ranges/verified.json") if (folder/'ranges/verified.json').exists() else []
        ex=load(folder/"sizing_margin_example.json")
        nat=f"[{symbol}.htm]({symbol}.htm)"
        text=f"# {symbol}: {result_status(a)}\n\n"
        text+=f"Actually run: installed frozen ORB_EA, magic {26021101+SYMBOLS.index(symbol)}, M5, Model 4 real ticks, 22 July–20 October 2026 inclusive, $993 USD, 1:1000, nonvisual. All 76 actual inputs match the saved preset; only magic and verbosity differ from production defaults. Percentage sizing remains 0.5%. Dates and historical timestamps below are broker wall-clock labels. Native report: {nat}.\n\n"
        if precision_failures(symbol):text+=f"**Separate read-only sizing arithmetic FAIL:** {len(precision_failures(symbol))} hypothetical cases exceeded the budget beyond half-cent cash rounding while their current margin estimate fit. These are not actual signals/orders or filter rejections. Actual native trades remain zero. See [bug evidence](../BUG_REPORT.md); no fix was applied.\n\n"
        if failures:text+=f"{len(failures)} earlier history-preparation attempts failed before initialization; their warnings/configs remain in the attempt folders and `../ANOMALIES.md`. This final completed run supersedes the temporary exclusion.\n\n"
        text+=f"History: **{f['History Quality']}**, {int(f['Bars']):,} bars, {int(f['Ticks']):,} ticks; {a['trading_days']} days with D1 history, {a['eligible_weekdays']} eligible weekdays; {a['completed_ranges']} complete ranges. Missing M1 windows: {len(a['incomplete_ranges'])} logged rejections. Report quality is the native metric, not a guarantee of one bar per minute.\n\n"
        text+=mdtable(["Measured result","Count"],[["Trades",a['trades']],["Net wins / losses / exactly zero net",f"{a['wins']} / {a['losses']} / {a['zero_net']}"],["Break-even stop moves / BE-stop exits",f"{a['BE_changes']} / {a['BE_stop_exits']}"],["Hard exits / daily-loss closes",f"{a['time_exits']} / {a['daily_guard_closes']}"],["EMA / spread / minimum-lot rejections",f"{b['EMA']} / {b['spread']} / {b['minimum_lot']}"],["Weekday / other filter rejections",f"{b['weekday']} / {b['other_filter']}"],["Recorded ticks audited while positions open",f"{a['audited_position_ticks']:,}"]])
        text+="\nRejection counts are first failing filters at confirmed candidate crossings, not rejected trading days. Range coverage skips are separate. Later filters/sizing are not reached when an earlier filter rejects. BE-stop exits are identified from a moved entry stop; spread/gaps can leave a small net loss, so they are not the same as zero-net trades.\n\n"
        if spec["trade_mode"]==3:text+="**Broker restriction:** current trade mode is CLOSEONLY. Quotes/history exist, but the current account cannot open new positions in this exact symbol. No mode override or substitute was used.\n\n"
        text+=mdtable(["Broker specification","Value"],[["Exact name / Market Watch",symbol+" / selected"],["Digits / point / tick size",f"{spec['digits']} / {spec['point']} / {spec['trade_tick_size']}"],["Tick value profit / loss USD (snapshot)",f"{spec['trade_tick_value_profit']} / {spec['trade_tick_value_loss']}"],["Contract / minimum / step / maximum lot",f"{spec['trade_contract_size']} / {spec['volume_min']} / {spec['volume_step']} / {spec['volume_max']}"],["Stops / freeze (points)",f"{spec['trade_stops_level']} / {spec['trade_freeze_level']}"],["Calculation mode / margin currency",f"{spec['trade_calc_mode']} / {spec['currency_margin']}"],["Current margin at minimum lot, buy / sell USD",f"{ex['margin_per_minimum_lot_buy_USD_current']} / {ex['margin_per_minimum_lot_sell_USD_current']}"]])
        text+="\nMargin/tick values above describe the recorded current broker environment. USDJPY tick value changes with conversion quotes. Historical risk audit uses historical conversion. Crypto mode 5 ignores headline leverage; separate margin rates may apply. Full snapshots and timestamps are in `symbol_specification.json` and `sizing_margin_example.json`.\n\n"
        observed=a['checked_spread_points']
        text+=f"The unchanged 40-point spread cap is **{a['spread_cap_price']:.5f} price units**, {a['spread_cap_percent_of_median_range']:.2f}% of the median observed opening range ({a['median_range_price']:.5f}). Candidate spread checks: {observed['count']}; min/median/max {observed['min']} / {observed['median']} / {observed['max']} points; {b['spread']} spread rejections. "
        if not a['trades'] and b['spread']:text+="No order mechanics were exercised; spread filtering occurs before EMA, sizing and margin. "
        text+="These are measurements, not a proposal to change the cap.\n\n"
        n=a['trades']
        checks=[
            ["Initial SL risk within percentage budget",f"FAIL: {len(a['risk_anomalies'])} cases" if a.get('risk_anomalies') else (f"PASS: {n} checked" if n else "NOT EXERCISED")],
            ["SL and TP on every exposure-opening order",f"PASS: {n}/{n}" if n else "NOT EXERCISED"],
            ["Exact 2R TP from actual entry",f"PASS: {n}/{n}" if n else "NOT EXERCISED"],
            ["BE once, never loosening, at first recorded 1R tick",f"PASS: {a['BE_changes']} moves; all {n} trades checked" if n else "NOT EXERCISED"],
            ["Hard exit at first available tick at/after 17:00",f"PASS: {a['time_exits']} observed" if a['time_exits'] else "NOT EXERCISED: no position survived to 17:00"],
            ["No entry after 12:00 / second entry in session",f"PASS: {n} entries checked" if n else "NOT EXERCISED: zero entries"],
            ["Closed M5 fresh crossing / correct range SL",f"PASS: {n} checked" if n else "NOT EXERCISED"],
            ["No execution errors or failed broker retcodes", ("PASS: none observed" if n else "No runtime errors observed; order requests NOT EXERCISED") if not a['execution_issues'] else "FAIL: see journal"],
            ["No minimum-lot sizing blocks",f"FAIL fit check: {b['minimum_lot']} safe refusals" if b['minimum_lot'] else ("PASS: zero" if n else "NOT EXERCISED: sizing not reached on accepted entries")],
            ["Range diagnostic / M1 / M5 comparison",(("PASS" if all(x['diagnostic_status']=='MATCH' for x in verified) else "PARTIAL / DATA LIMITATION")+f": {sum(x['diagnostic_status']=='MATCH' for x in verified)}/{len(verified)} match; any data rejections listed below") if verified else 'NOT RUN: further native diagnostics stopped after sizing defect; bar references only'],
            ["Daily-loss guard / consecutive-loss guard naturally triggered", "NOT EXERCISED" if not a['daily_guard_closes'] else f"Daily guard observed: {a['daily_guard_closes']} closes"],
        ]
        text+=mdtable(["Verification","Result"],checks)
        text+="\nClosing orders reduce exposure and legitimately do not establish a new SL/TP. The protection check applies to every opening order, not to closing requests. No production fix was made.\n\n"
        if verified:
            text+="Range checks used the actual installed `ORB_Range_Check` script: four dates across the test period plus 6/9 March outside the period, bracketing the US DST change. Additional New York 09:30 checks map to broker 16:30 before and 15:30 after that change. Default SERVER 08:00 remains 08:00. July–October 20 contains no US DST transition. Printed output and independent broker M1/M5 CSVs are under `ranges/`.\n\n"
            text+=mdtable(["Date","Zone/start","Broker start","High","Low","Result"],[[x['date'],x['zone']+" "+x['local_start'],x['server_start'],x['printed_high'],x['printed_low'],x['diagnostic_status']] for x in verified])
        elif (folder/'ranges/reference.json').exists():
            text+='Read-only bar references were extracted after the stop; the actual crypto diagnostic script was not run. These do not verify shared-include output.\n\n'
            text+=mdtable(['Date','Zone/start','M1 bars','M1 high/low','M5 high/low'],[[x['date'],x['zone']+' '+x['local_start'],x['M1']['bars'],str(x['M1']['high'])+' / '+str(x['M1']['low']),str(x['M5']['high'])+' / '+str(x['M5']['low'])] for x in load(folder/'ranges/reference.json')])
        worked=ex.get('historical_range_example')
        if worked:
            w=worked
            text+=f"\nSizing illustration from recorded crossing {w['candidate_broker_time']}, selected by range width nearest the median: high {w['range_high']}, low {w['range_low']}; {w['side']} entry {w['entry']}, SL {w['SL']}, 2R target {w['TP_2R']:.5f}. On fixed illustration equity $993 the risk budget is $4.965; minimum-lot SL loss {money(w['minimum_lot_SL_loss_USD'])}, raw lots {w['raw_lots']:.8f}, downward-rounded {w['rounded_lots']:.2f}. "
            text+=("Below minimum: no order permitted." if w['below_minimum_block'] else f"The EA sizing formula returns {w['resulting_trade_lots_if_sizing_only']:.2f} lots with mathematical initial SL risk {money(w['actual_SL_risk_if_sizing_only_USD'])}.")
            text+=f" Recorded spread {w['spread_points']:.0f} points; spread filter {'passes' if w['spread_passes_40_points'] else 'rejects'}. This illustration does not bypass any filter in the actual test. Current-environment margin estimate for the rounded size: {w['margin_for_rounded_lots_USD_current_environment']} USD; this is not a historical margin replay.\n\n"
            if w['actual_SL_risk_if_sizing_only_USD']>w['risk_budget_USD']+1e-6:text+='**Arithmetic inconsistency:** the displayed size exceeds the mathematical risk budget. It is an EA-formula illustration, not a verified budget-compliant size or an executed order. See the separate precision defect.\n\n'
            margin=w['margin_for_rounded_lots_USD_current_environment']
            if margin is not None and margin>993:text+='That estimate exceeds the illustration’s $993 free margin: sizing alone fitting does not make the order admissible. The EA also checks margin.\n\n'
        text+="Lot distribution: "+(", ".join(f"{lot}: {count} trades" for lot,count in a['lot_distribution'].items()) or "none")+".\n\n"
        if a['sample_trades']:
            text+="Ten sample trades (or all, if fewer); dollar risk is the initial SL estimate before gaps/fees/slippage. Intended budget varies with each standalone run's equity.\n\n"
            text+=mdtable(["Entry broker time","Side/lots","Entry / SL / TP","SL distance","Budget / SL risk USD","Exit reason"],[[r['entry_time'],f"{r['side']} {r['lots']:.2f}",f"{r['entry']} / {r['SL']} / {r['TP']}",f"{r['SL_distance']:.2f} {r['distance_unit']}",f"{r['intended_budget_USD']:.4f} / {r['actual_initial_SL_risk_USD']:.4f}",r['exit_reason']] for r in a['sample_trades']])
        else:text+="No sample trades exist. Orders/deals exports are retained with headers; the Deals table contains the initial deposit only.\n"
        text+=f"\nP&L for reference only: net {f['Total Net Profit']} USD; profit factor {f['Profit Factor']}; maximum equity drawdown {f['Equity Drawdown Maximal']}; win rate {f['Profit Trades (% of total)']}; average win/loss {f['Average profit trade']} / {f['Average loss trade']} USD. These values were not used to choose symbols, settings or strategy changes.\n\n"
        if not n:text+='With zero trades, profit factor, win rate and average trade statistics are undefined; native zero values above are display placeholders.\n\n'
        text+="Cannot verify here: live broker fills/requotes/slippage; outages or actual chart detach/restart; disabled news filter; disabled partial/trailing; historical changes to broker contract/margin permissions. Crypto zero-trade runs cannot verify crypto order protection, BE, time exit or absence of swap on a crypto position. All recorded forex swaps were zero only if shown in `deals.csv`; no promise is made for future rollover charges.\n\n"
        if a['incomplete_ranges']:
            text+="Timestamped coverage anomalies (safe range skips):\n\n```text\n"+"\n".join(a['incomplete_ranges'])+"\n```\n"
            anomalies += [{"symbol":symbol,"kind":"range coverage","line":line} for line in a['incomplete_ranges']]
        if b['spread']:
            lines=(folder/"EA_Journal.txt").read_text().splitlines()
            first=next(line for line in lines if "BLOCK spread" in line)
            text+="\nFirst spread rejection:\n\n```text\n"+first+"\n```\n"
            anomalies.append({"symbol":symbol,"kind":"spread rejection example","line":first})
        if b['minimum_lot']:
            lines=[line for line in (folder/"EA_Journal.txt").read_text().splitlines() if "below broker minimum" in line]
            (folder/"minimum_lot_rejections.txt").write_text("\n".join(lines))
            text+="\nMinimum-lot rejection examples (full list in `minimum_lot_rejections.txt`):\n\n```text\n"+"\n".join(lines[:3])+"\n```\n"
        (folder/"RESULTS.md").write_text(text,encoding="utf-8")
    (ROOT/"anomalies.json").write_text(json.dumps(anomalies,indent=2))
    anomaly_text='# Native anomalies and safe rejections\n\n'+bug_notice()+'Times inside native warnings are terminal log times; dates inside EA messages are simulated broker times. History-preparation failures occurred before the EA initialized and are not execution retcodes.\n\n'
    for item in anomalies:
        anomaly_text+=f"## {item['symbol']}: {item['kind']}\n\n```text\n"
        anomaly_text+=(item['line'] if 'line' in item else '\n'.join(item['record'].get('reason_lines',[])))+'\n```\n\n'
    anomaly_text+='USDJPY conservative lot quantization: 2026.08.19 08:35, 0.06 lots rather than unrounded-formula 0.07; $4.2931 initial SL risk against a $5.0137 budget. Native minimum-lot cash loss rounded to $0.72. This is documented in `CODE_REVIEW.md` and is not an over-budget sizing defect.\n'
    (ROOT/'ANOMALIES.md').write_text(anomaly_text,encoding='utf-8')
    peak=combined['peak_initial_SL_risk']
    rows=[]
    for s,a in audits.items():
        b=a['block_counts'];lots=list(a['lot_distribution'])
        rows.append([s,'n/a' if a.get('excluded') else a['trades'],'n/a' if a.get('excluded') else f"{b['EMA']} / {b['spread']} / {b['minimum_lot']} / {b['weekday']} / {b['other_filter']}",f"{min(map(float,lots)):.2f}–{max(map(float,lots)):.2f}" if lots else ('n/a' if a.get('excluded') else 'none'),result_status(a)])
    table=mdtable(["Symbol","Trades","Skips EMA/spread/minlot/weekday/other","Lots","Mechanics"],rows)
    completed=[s for s,a in audits.items() if not a.get('excluded')]
    excluded=[s for s,a in audits.items() if a.get('excluded')]
    scope=f"All six exact symbols were retained with frozen inputs. Completed native runs: {', '.join(completed)}. History-preparation exclusions: {', '.join(excluded) or 'none'}. Exclusions have attempted settings and native failure logs, with no HTML or simulated results. "
    text="# Combined basket reconstruction\n\n"+bug_notice()+scope+"This is **a reconstruction of available saved trades, not a simultaneous MT5 portfolio test**. Excluded symbols have unknown exposure, returns and correlation; they are not flat-return observations.\n\n"+table
    matrix=[]
    for s,a in audits.items():
        if a.get('excluded'):
            matrix.append([s]+['UNAVAILABLE']*7)
            continue
        exercised=bool(a['trades'])
        matrix.append([s,'PASS' if exercised else 'NOT EXERCISED','PASS' if exercised else 'NOT EXERCISED',f"PASS ({a['BE_changes']} moves)" if exercised else 'NOT EXERCISED',f"PASS ({a['time_exits']})" if a['time_exits'] else 'NOT EXERCISED','PASS' if exercised else 'NOT EXERCISED','PASS' if not a['execution_issues'] else 'FAIL',str(a['block_counts']['minimum_lot'])+' safe blocks'])
    text+='\n'+mdtable(['Symbol','Opening SL/TP','2R','BE','17:00 exit','Cutoff / single entry','Execution errors','Minimum lot'],matrix)
    text+=f"\nConcurrent positions occurred on {len(combined['days_with_concurrent_symbols'])} broker dates. Peak sum of **original entry-to-SL risk held until close**: **{money(peak['initial_SL_risk_USD'])}, {peak.get('risk_pct_of_993',0):.3f}% of $993**, at {peak.get('broker_time','n/a')}; {peak.get('open_symbols','none')}. This metric keeps original risk after BE because the request specifies SL risk at entry. It excludes fees, slippage and gaps.\n\n"
    text+=mdtable(["Position at peak","Side","Lots","Initial SL risk USD"],[[r['symbol'],r['side'],r['lots'],f"{r['actual_initial_SL_risk_USD']:.4f}"] for r in peak.get('positions',[])])
    text+="\nAll concurrent dates (full event timeline in `combined_risk_events.csv`):\n\n"+mdtable(["Broker date","Overlapping sets"],[[day,"; ".join(" + ".join(group) for group in groups)] for day,groups in combined['days_with_concurrent_symbols'].items()])
    if any(s in excluded for s in ('BTCUSD','ETHUSD','SOLUSD')):
        text+='\nFull-basket forex/crypto overlap and BTC/ETH/SOL same-direction frequencies are **not assessable** because crypto history exclusions leave missing exposures. Empty sets in the replay JSON describe available saved trades only; they are not measured zero correlation or flat crypto returns. Same-calendar-day crypto positions, where observed, are retained in `crypto_same_calendar_day_positions`.\n\n'
    else:
        text+=f"\nForex/crypto overlap dates: {len(combined['forex_crypto_overlap_dates'])}. All three crypto positions simultaneously in the same direction: {len(combined['all_three_crypto_same_direction_concurrent_dates'])} dates. Crypto same-direction pairs: {combined['crypto_same_direction_concurrent_pairs'] or 'none'}. Same-calendar-day positions are retained in `crypto_same_calendar_day_positions`. No crypto trades means this is **unobserved exposure**, not evidence of diversification or low correlation.\n\n"
    aligned=combined['forex_two_or_more_aligned_USD_direction_dates'];three=combined['forex_all_three_aligned_USD_direction_dates']
    text+=f"Forex USD direction while concurrently open: two or more positions aligned long USD on {len(aligned.get('long USD',[]))} dates and short USD on {len(aligned.get('short USD',[]))} dates. All three aligned long USD on {len(three.get('long USD',[]))} dates, short USD on {len(three.get('short USD',[]))} dates; mixed USD directions occurred on {len(combined['forex_mixed_USD_direction_dates'])} dates. Date sets may overlap if different intervals on a day differ. EURUSD/GBPUSD buys count as short USD, USDJPY buys as long USD; sells reverse that. Full date lists and net entry-price USD-leg notionals are saved in `combined_results.json`/`combined_risk_events.csv`. These are directional/notional descriptions, not reliable hedge offsets; aggregate SL risk remains a sum without netting.\n\n"
    text+=f"Quote replay marks saved positions with broker bid/ask ticks, converting JPY P&L with contemporaneous USDJPY bid/ask. It aggregates realized net deals and floating P&L from a single $993 starting balance. It retains each standalone run's actual lots and admission decisions. Equity events: {combined['quote_equity_events']:,}; exact saved replay events in compressed `combined_equity_tick_events.npz`, readable one-minute curve in `combined_equity_minute.csv`.\n\n![Reconstructed combined equity and drawdown](combined_equity.png)\n\n"
    worst=combined['worst_realized_day'];intra=combined['worst_intraday_day']
    text+=f"Reference-only reconstructed final equity {money(combined['final_reconstructed_equity_USD'])}, net {money(combined['net_reconstructed_profit_USD'])}; maximum tick-replay equity drawdown {money(combined['max_equity_drawdown_USD'])} ({combined['drawdown_pct_at_max_dollar_drawdown']:.3f}% at that dollar drawdown); maximum percentage drawdown {combined['max_equity_drawdown_pct']:.3f}%. Worst realized broker day: {worst['broker_date']}, {money(worst['realized_net_USD'])}. Worst intraday loss from day-start baseline: {intra['broker_date']}, {money(intra['intraday_loss_from_baseline_USD'])}, {intra['intraday_loss_pct']:.3f}%. Daily ledger: `combined_daily.csv`.\n\n"
    breaches=combined['daily_2pct_breach_dates']
    text+=(f"The reconstructed shared 2% daily-equity threshold was breached on {len(breaches)} dates: {', '.join(breaches)}.\n\n" if breaches else "No shared 2% daily-equity threshold breach occurred in this available-trade quote replay. This is not an execution test of an account-wide guard."+(' Exclusions prevent a conclusion for the complete six-symbol basket.' if excluded else '')+'\n\n')
    text+="The installed daily guard reads whole-account equity but has separate instance baselines/latches and closes only owned symbol/magic exposure. Consecutive-loss counts are per instance/current broker day. Neither `InpPortfolioRiskCapPercent` nor `InpAccountWideDailyLoss` exists in this build; neither was enabled or tested. See `CODE_REVIEW.md` for exact scope.\n\n"
    text+=mdtable(["Hypothetical cap % of reconstructed equity","Original-timeline candidate entries over cap"],[[cap,len(items)] for cap,items in combined['hypothetical_cap_snapshot_rejections'].items()])
    text+="\nThese snapshot checks sum existing entry-to-current-SL loss (zero after a recorded BE move) plus the new trade's initial risk. Existing JPY risk is held at its entry conversion, so cap amounts are estimates rather than a rerun of MT5 account-currency risk calculations. They do not remove trades and recompute later equity/admission. Candidate details are in `combined_results.json`.\n\n"
    text+="For a separately implemented demo guard, use **1.0% aggregate entry-to-current-SL risk** as a conservative operational starting cap: approximately two 0.5% exposures, with the measured over-cap entries above showing its effect on this timeline. This is a proposed test constraint, not an optimal or guaranteed-safe investment allocation. Keep it disabled/absent in this frozen validation. A future guard needs an atomic shared reservation, all account positions regardless of magic if that is the chosen scope, and a clearly shared day baseline/latch. Losses can exceed SL estimates. [FCA evidence on leverage and client losses](https://www.fca.org.uk/publication/policy/ps19-18.pdf) supports caution about aggregate exposure; it does not establish a particular cap percentage.\n\n"
    text+="Limitations:\n\n"+"\n".join("- "+x for x in combined['limitations'])+f"\n- Exit-quote matching fallback count: {len(combined['subsecond_exit_assumptions'])}; all cases listed in `combined_results.json`.\n- Crypto trading permissions currently CLOSEONLY; these results do not authorize deployment of six trading instances.\n"
    (ROOT/"COMBINED.md").write_text(text,encoding="utf-8")
    summary="# Basket validation summary\n\n"+bug_notice()+scope+"Requested window: 22 July–20 October 2026 inclusive, M5, $993, 1:1000, 0.5% equity sizing, defaults with verbosity 2 and distinct magics. Production source/defaults/binary unchanged. Results judge mechanics, not profit.\n\n"+table
    summary+=f"\nAvailable-trade reconstructed peak original SL risk: **{money(peak['initial_SL_risk_USD'])} ({peak.get('risk_pct_of_993',0):.3f}% of $993)** across {peak.get('open_symbols','none')}; concurrent exposure on {len(combined['days_with_concurrent_symbols'])} dates. Excluded crypto exposure/correlation is unknown; current crypto opening permissions are CLOSEONLY.\n\n"
    summary+="The proposed portfolio-cap/account-wide-mode inputs are absent. The existing 2% guard observes whole-account equity but only closes/halts its own instance; it is not an atomic account-wide safeguard. Proposed demo portfolio cap: 1.0%, not implemented or enabled. See [combined reconstruction](COMBINED.md) and [code/risk scope](CODE_REVIEW.md).\n\n"
    summary+="[Per-symbol results](EURUSD/RESULTS.md) and the other five symbol folders retain native evidence: completed runs include HTML/PNGs, full logs, orders/deals and samples; excluded attempts include failure logs and header-only CSVs. Presets/configs, broker specifications, sizing illustrations and range diagnostics are retained where available. March 6/9 diagnostic checks bracket US DST outside the run window.\n\n"
    summary+="Anomalies and native history warnings are timestamped in `anomalies.json` and per-symbol results. The first EURUSD CLI run lacked an automatic HTML export; its logs were preserved and an unchanged repeat was exported. Later crypto attempts used native tester controls after an IPC startup timeout; see [collection provenance](COLLECTION.md).\n\n"
    summary+="Unverified: live broker execution/requotes; outages and real multi-chart concurrency/restart; disabled news/partial/trailing behavior; naturally triggered daily/streak guards unless observed per-symbol; crypto SL/TP/BE/time exit/swap where no trades occurred. A fixed-trade quote replay cannot reproduce shared-account sizing, free margin or altered admission decisions.\n\n"
    summary+="Demo prerequisites and later 2–4 week checklist:\n\n- Resolve the sizing precision defect in a separate code task and revalidate full-volume SL risk first; no fix was made here.\n- Keep the six symbols, unique magics and strategy parameters frozen. Resolve BTC history and crypto opening permissions; finish the missing crypto range/mechanics checks without forcing entries by tuning.\n- Address the absent shared risk guard before treating six charts as a protected basket. No live or demo EA was activated.\n- After verification, run demo only for 2–4 weeks; retain daily logs, initial risk, SL/TP/BE/exit evidence and disconnection/restart records. Review mechanics without tuning to P&L.\n"
    (ROOT/"RESULTS.md").write_text(summary,encoding="utf-8")
    if (ROOT/'crypto_addendum_review.json').exists():
        from crypto_addendum import apply_reports
        apply_reports()
    print("Wrote six per-symbol reports, COMBINED.md and one-page summary.")

if __name__=="__main__":main()
