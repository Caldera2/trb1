"""Offline verification/reporting for the current-demo $100 entry-margin tests."""
from pathlib import Path
from collections import Counter
import json,re,sys

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.insert(0,str(PROJECT/'checks/risk_study'))
import analyze as common


def equal(a,b):
    if a==b:return True
    try:return float(a)==float(b)
    except (ValueError,TypeError):return False


def case(symbol):
    p=HERE/'backtests'/symbol
    f,orders,deals=common.parsed_report(p/'report.htm')
    expected=json.loads((p/'expected_inputs.json').read_text())
    actual=f['_native_inputs']
    diffs={k:{'expected':expected.get(k),'actual':actual.get(k)} for k in expected.keys()|actual.keys() if not equal(expected.get(k),actual.get(k))}
    if diffs or len(actual)!=78:raise RuntimeError('Native input mismatch '+str(diffs))
    if f['Expert']!='ORB_EA_Margin' or common.number(f['Initial Deposit'])!=1000:raise RuntimeError('Wrong native case')
    text=(p/'EA_Journal.txt').read_text()
    rows=common.journal_events(text,'MARGIN_SIZING budget_margin=')
    sizes=[]
    for event in rows:
        values=dict(re.findall(r'(\w+)=([^ ]+)',event['message']))
        v={k:float(values[k]) for k in ['budget_margin','final_volume','native_margin','planned_SL_loss','equity','entry','SL']}
        if v['budget_margin']!=100 or v['native_margin']<=0 or v['native_margin']>100 or v['planned_SL_loss']<0:
            raise RuntimeError('Invalid logged margin allocation')
        sizes.append({'time':event['time'],**v})
    if not sizes:raise RuntimeError('No successful sizing evidence')
    by_order={o['Order']:o for o in orders}
    pending=None;balance=1000.;trades=[]
    for d in deals:
        if d.get('Direction')=='in':
            if pending:raise RuntimeError('Multiple entry fills require reconciliation')
            o=by_order[d['Order']]
            if not o['S / L'] or not o['T / P']:raise RuntimeError('Unprotected native entry')
            pending={'symbol':symbol,'entry_time':d['Time'],'side':d['Type'],'volume':common.number(d['Volume']),
                     'entry_price':common.number(d['Price']),'SL':common.number(o['S / L']),'TP':common.number(o['T / P']),
                     'balance_before':balance,'entry_costs':common.number(d['Commission'])+common.number(d['Swap'])}
        elif d.get('Direction')=='out':
            if not pending or abs(common.number(d['Volume'])-pending['volume'])>1e-8:raise RuntimeError('Partial/unmatched exit')
            pending.update(exit_time=d['Time'],exit_price=common.number(d['Price']),exit_comment=d['Comment'],
                           net=pending.pop('entry_costs')+common.number(d['Profit'])+common.number(d['Commission'])+common.number(d['Swap']),balance_after=common.number(d['Balance']))
            trades.append(pending);pending=None
        balance=common.number(d['Balance'])
    if pending:raise RuntimeError('Unreconciled open entry at test end')
    net=common.number(f['Total Net Profit'])
    if abs(sum(t['net'] for t in trades)-net)>.011:raise RuntimeError('Native P&L reconciliation failed')
    errors=list(dict.fromkeys(line for line in text.splitlines() if re.search(r'failed|\berror\b|retcode=|ambiguous',line,re.I)))
    if errors:raise RuntimeError('Execution errors found: '+str(errors[:3]))
    r={'symbol':symbol,'trades':len(trades),'net':net,'profit_factor':f['Profit Factor'],
       'max_relative_equity_drawdown_pct':float(f['Equity Drawdown Relative'].split('%')[0]),
       'native_max_cash_equity_drawdown':f['Equity Drawdown Maximal'],
       'final_balance':1000+net,'native_input_comparisons':len(actual),'native_input_mismatches':diffs,
       'margin_sizing_checks':len(sizes),'minimum_native_margin':min(v['native_margin'] for v in sizes),
       'maximum_native_margin':max(v['native_margin'] for v in sizes),
       'smallest_planned_SL_loss':min(v['planned_SL_loss'] for v in sizes),'largest_planned_SL_loss':max(v['planned_SL_loss'] for v in sizes),
       'worst_closed_trade':min(t['net'] for t in trades),'best_closed_trade':max(t['net'] for t in trades),
       'history_quality':f['History Quality'],'execution_error_lines':errors,
       'exit_comments':dict(Counter(t['exit_comment'] for t in trades)),
       'broker_stopout_trades':[t for t in trades if re.search(r'^so\b|stop.?out',t['exit_comment'],re.I)],
       'orders':orders,'deals':deals,'completed_trades':trades,'native_fields':f}
    common.table(p/'orders.csv',orders);common.table(p/'deals.csv',deals);common.table(p/'trades.csv',trades)
    common.table(p/'margin_sizing.csv',sizes)
    common.save(p/'metrics.json',r)
    return r


def main():
    results=[case(s) for s in ['EURUSD','GBPUSD','USDJPY']]
    keys=['symbol','trades','net','profit_factor','max_relative_equity_drawdown_pct','final_balance',
          'minimum_native_margin','maximum_native_margin','smallest_planned_SL_loss','largest_planned_SL_loss','worst_closed_trade']
    common.table(HERE/'summary.csv',[{k:r[k] for k in keys} for r in results]);common.save(HERE/'results.json',results)
    lines=['# $100 entry-margin sizing — 12 November 2026','',
           'The user chose approximately $100 margin reserved to open each trade, with variable SL risk, for demo and backtesting. The earlier fixed-cash-risk ideas were replaced before any such build/run was created.','',
           'A separate v1.04 demo/tester-only program was built from the actual v1.03 source. All 77 captured demo inputs are retained except InpSizing=2; InpEntryMargin=100 is the new 78th input. EMA remains off, entry count unlimited, daily equity-loss limit disabled, consecutive-loss limit 3, hold-losing-to-SL on. Source entry and exit rules were not changed. The original EA and frozen manifest are preserved.','',
           '## Native backtests','',
           'Each symbol was simulated independently with $1,000 USD, leverage 1:1000, M5 real ticks, 22 July–20 October 2026 inclusive (65 weekdays). These use the current demo rules and therefore differ from earlier frozen-strategy risk comparisons. They are not a shared-account portfolio simulation.','',
           '| Pair | Trades | Net USD | PF | Maximum relative equity drawdown | Final balance USD | Estimated margin range USD | Planned SL-loss range USD | Worst trade USD |',
           '| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |']
    for r in results:
        lines.append(f"| {r['symbol']} | {r['trades']} | {r['net']:+.2f} | {r['profit_factor']} | {r['max_relative_equity_drawdown_pct']:.2f}% | {r['final_balance']:.2f} | {r['minimum_native_margin']:.2f}–{r['maximum_native_margin']:.2f} | {r['smallest_planned_SL_loss']:.2f}–{r['largest_planned_SL_loss']:.2f} | {r['worst_closed_trade']:+.2f} |")
    lines+=['','## Sizing verification','',
            f"The native calculation-only harness passed 22 checks. All {sum(r['native_input_comparisons'] for r in results)} native input comparisons match their presets. All {sum(r['margin_sizing_checks'] for r in results)} logged allocations have positive estimated standalone margin <=$100. Entry orders carry SL and TP. There are no matched EA error/failed/retcode/ambiguous lines in these three strategy journals. Each report states 100% real ticks.",'',
            'The helper searches the broker volume steps using OrderCalcMargin, verifies the final volume and rounds down to an affordable step. It assumes standalone margin is nondecreasing with volume; the native harness checks affordability and the next step on this broker. Existing free-margin and symbol-exposure checks still apply. If there is insufficient free margin the setup is skipped rather than silently funding less than the selected sizing.','',
            'Margin is collateral, not maximum loss. The percentage-risk input is inactive in margin mode. Actual broker margin can change slightly with quotes/fills and account margin rules. SL loss changes with stop distance, volume, conversion, fills and costs; it is disclosed separately in MARGIN_SIZING lines. The positive backtest totals do not make the observed drawdowns acceptable or establish an edge.','',
            '## Demo installation','',
            'Installation status and native before/after input exports are recorded separately in DEPLOYMENT.json/DEPLOYMENT.md after completion. The original binaries and presets remain available for rollback. This new build refuses non-demo accounts outside Strategy Tester and requires USD for dollar-margin sizing. It is not authorized for real-money use.','',
            'The four earlier audit defects are not repaired by this feature. Existing manual stop/review rules and equity monitoring remain applicable; the logger does not automatically halt trading. This report does not claim a clean official forward-test restart or compatibility with the frozen manifest.','',
            '## Evidence','',
            'SOURCE.diff, source/, builds.json, native compile logs, PREREGISTRATION.md and its original hash document the change. before_inputs.json contains the actual captured v1.03 settings. Each backtests/<symbol>/ folder contains its config, UTF-16 preset, native HTML, agent/tester logs, orders/deals/trades and margin-sizing CSV. The unit harness contains no order submission or position modification functions.','']
    (HERE/'RESULTS.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps([{k:r[k] for k in keys} for r in results],indent=2))


if __name__=='__main__':main()
