"""Compare exact native trade tables; independently audit the recovery harness."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json,re,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'basket_run'))
import audit_symbol as original_audit

def csvread(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def main():
    comparisons=[];per_trade=[]
    for symbol in ['EURUSD','GBPUSD','USDJPY']:
        old=ROOT.parent/'sizing_fix'/symbol;new=ROOT/symbol
        checks={}
        for name in ['orders.csv','deals.csv']:
            checks[name]=csvread(old/name)==csvread(new/name)
            assert checks[name],(symbol,name)
        a=json.loads((old/'audit_results.json').read_text());b=json.loads((new/'audit_results.json').read_text())
        assert a['trades']==b['trades'] and a['block_counts']==b['block_counts']
        x=csvread(old/'trade_audit.csv');y=csvread(new/'trade_audit.csv');assert len(x)==len(y)
        for previous,current in zip(x,y):
            assert previous==current,(symbol,previous,current)
            per_trade.append({'symbol':symbol,'entry_order':current['entry_order'],'entry_time':current['entry_time'],'exit_time':current['exit_time'],'lots':current['lots'],'net_profit_USD':current['net_profit_USD'],'native_risk_budget_ratio':current['native_risk_budget_ratio'],'all_trade_fields_unchanged':True})
        comparisons.append({'symbol':symbol,'previous_trades':a['trades'],'current_trades':b['trades'],'orders_identical':checks['orders.csv'],'deals_identical':checks['deals.csv'],'all_audit_rows_identical':True,'previous_net_USD':a['report_fields']['Total Net Profit'],'current_net_USD':b['report_fields']['Total Net Profit'],'blocks_unchanged':True,'block_counts':b['block_counts'],'BE_changes':b['BE_changes'],'time_exits':b['time_exits'],'mechanics_status':b['mechanics_status'],'all_76_inputs_match':b['all_76_inputs_match']})
    assert len(per_trade)==137
    with (ROOT/'all_137_trade_comparison.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(per_trade[0]));w.writeheader();w.writerows(per_trade)
    (ROOT/'regression_results.json').write_text(json.dumps(comparisons,indent=2))
    # Parse the harness's native tables; these include explicitly labelled fixture trades.
    original_audit.ROOT=ROOT/'harness'
    fields,tables=original_audit.load('EURUSD')
    f=ROOT/'harness/EURUSD';log=(f/'agent.log').read_text(encoding='utf-8')
    assert 'Test passed' in log and 'RESTART_FAIL' not in log
    entries=[d for d in tables['Deals'] if d['Direction']=='in']
    fixtures=[d for d in entries if d['Comment']=='RESTART_FIXTURE']
    natural=[d for d in entries if d['Comment'].startswith('ORB|')]
    assert len(fixtures)==3 and len(entries)==len(fixtures)+len(natural)
    assert all(d['Time'].startswith('2026.09.03 07:45:') for d in fixtures)
    assert not any(d['Time'].startswith('2026.09.03') for d in natural)
    daily_entries=[d for d in natural if d['Time'].startswith('2026.09.02')];assert len(daily_entries)==1
    assert max(Counter(d['Comment'] for d in natural).values())==1
    orders={d['Order']:d for d in tables['Orders']}
    for d in entries:assert float(orders[d['Order']]['S / L'])>0 and float(orders[d['Order']]['T / P'])>0
    mods=defaultdict(list)
    pattern=r'(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+position modified \[#(\d+) (buy|sell) [\d.]+ EURUSD ([\d.]+) sl: ([\d.]+) tp: ([\d.]+)\]'
    for t,ticket,side,entry,sl,tp in re.findall(pattern,log):mods[ticket].append({'time':t,'entry':entry,'sl':sl,'tp':tp})
    assert all(len(v)==1 and float(v[0]['sl'])==float(v[0]['entry']) for v in mods.values())
    after_be=next(d for d in natural if d['Time'].startswith('2026.07.29'))
    assert len(mods[after_be['Order']])==1
    time_exit=[d for d in tables['Deals'] if d['Direction']=='out' and d['Comment']=='ORB|TIMEEXIT' and d['Time']=='2026.09.01 17:00:00']
    assert len(time_exit)==1
    daily_close=[d for d in tables['Deals'] if d['Direction']=='out' and d['Comment']=='ORB|DAILYLOSS' and d['Time'].startswith('2026.09.02')]
    assert len(daily_close)==1
    closing=[d for d in tables['Deals'] if d['Direction']=='out' and d['Comment']=='RESTART_FIXTURE']
    assert len(closing)==3 and all(float(d['Profit'])<0 for d in closing)
    audit={'native_harness_trades':len(entries),'natural_strategy_trades':len(natural),'explicit_tester_fixture_trades':len(fixtures),'fixture_net_losses_USD':[d['Profit'] for d in closing],'all_openings_have_SL_TP':True,'no_duplicate_natural_session_entries':True,'all_successful_BE_modifications_at_most_once_at_entry':True,'after_BE_restart_position_modification_count':1,'after_cutoff_restart_17_00_exit':time_exit[0],'synthetic_daily_latch_actual_tagged_close':daily_close[0],'no_new_strategy_entry_on_streak_halt_day':True,'report_history_quality':fields['History Quality'],'not_a_profitability_run':True}
    (ROOT/'harness_trade_audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps({'regression':comparisons,'harness':audit},indent=2),flush=True)

if __name__=='__main__':main()
