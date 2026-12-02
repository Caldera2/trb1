"""Score the locked London anchor experiment from native reports and full logs."""
import datetime as dt,hashlib,importlib.util,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
PLAN=json.loads((HERE/'plan.json').read_text())
spec=importlib.util.spec_from_file_location('entry_metrics',PROJECT/'checks/entry_quality_2026-11-30/analyze.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)

def audit(result,variant):
    folder=Path(result['report']).parent
    files=list((folder/'native_logs').glob('Tester__logs__*.txt'))
    if len(files)!=1:raise RuntimeError(f'Expected one full core log: {folder}')
    text=files[0].read_text(encoding='utf-8');violations=[]
    ranges=re.findall(r'range high=([\d.]+) low=([\d.]+) server \[(20\d\d\.\d\d\.\d\d \d\d:\d\d),(20\d\d\.\d\d\.\d\d \d\d:\d\d)\)',text)
    expected=('08:00','08:30') if variant=='control' else ('10:00','10:30')
    if not ranges:violations.append('no native ranges')
    for hi,lo,start,end in ranges:
        if (start[11:],end[11:])!=expected or start[:10]!=end[:10] or float(hi)<=float(lo):violations.append(f'bad range {start} {end}')
    for row in result['trade_rows']:
        clock=row['entry_time'][11:19]
        if not expected[1]+':00'<=clock<'12:00:00':violations.append(f'entry outside declared window: {clock}')
    errors={name:len(re.findall(pattern,text,re.I)) for name,pattern in {
        'entry_retcode_rejections':r'Entry attempt\s+\d+\s+retcode=',
        'close_failures':r'Close failed:', 'partial_close_failures':r'Partial close failed:',
        'sl_modification_rejections':r'SL modification skipped/rejected:',
        'invalid_stops':r'invalid stops?'}.items()}
    skips={name:len(re.findall(pattern,text,re.I)) for name,pattern in {
        'EMA':r'BLOCK closed higher-timeframe EMA', 'spread':r'BLOCK spread',
        'minimum_lot':r'risk-sized volume below broker minimum',
        'broker_distance':r'SL/TP violates broker stops/freeze distance',
        'invalid_schedule':r'invalid schedule/DST transition: skipped',
        'range_coverage':r'M1 coverage \S+ \(history unavailable or missing minutes\)',
        'range_noncontiguous':r'Non-contiguous M1 range',
        'range_zero_invalid':r'Zero/invalid range'}.items()}
    # These are consecutive weekdays either side of the 26 October 2025 EU change.
    dst={date:[{'high':hi,'low':lo,'server_start':start,'server_end':end}
        for hi,lo,start,end in ranges if start.startswith(date)] for date in ('2025.10.24','2025.10.27')}
    return {'full_native_log':str(files[0]),'range_count':len(ranges),'errors':errors,'skips':skips,
        'autumn_bracket':dst,'autumn_bracket_complete':all(dst.values()),
        'range_data_events':[line for line in text.splitlines() if any(k in line for k in ('M1 coverage ','Non-contiguous M1 range','Zero/invalid range','invalid schedule/DST transition'))],
        'violations':violations}

def main():
    screen=json.loads((HERE/'screen_results.json').read_text());arms={}
    for variant in PLAN['variants']:
        rows=[];pairs={}
        for sym in PLAN['symbols']:
            result=screen['results'][sym][variant];control=screen['results'][sym]['control']
            if result['status']!='complete' or result['history_quality']!='100% real ticks' or (result['bars'],result['ticks'])!=(control['bars'],control['ticks']):raise RuntimeError('Data gate failed')
            evidence=audit(result,variant)
            if evidence['violations']:raise RuntimeError(evidence['violations'])
            att=helper.attribute(control['trade_rows'],result['trade_rows'])
            att['unmatched_candidate_entries']=att.pop('new_replacement_trades')
            pairs[sym]={'performance':helper.metrics(result['trade_rows']),'native_dd_pct':result['relative_equity_dd_pct'],
                'audit':evidence,'signal_overlap_descriptive':att,'bars':result['bars'],'ticks':result['ticks']}
            rows+=result['trade_rows']
        arms[variant]={'performance':helper.metrics(rows),'pairs':pairs,'largest_pair_dd_pct':max(p['native_dd_pct'] for p in pairs.values())}
    c,v=arms['control'],arms['london_anchor'];cm,vm=c['performance'],v['performance'];gate=PLAN['acceptance']
    checks={
        'control_sample':cm['native']['trades']>=gate['minimum_control_trades'],
        'retention':100*vm['native']['trades']/cm['native']['trades']>=gate['retention_pct'],
        'stressed_winrate_gain':vm['stress']['win_rate_pct']-cm['stress']['win_rate_pct']>=gate['stressed_wr_gain_pp'],
        'positive_stressed_net_and_gain':vm['stress']['net']>0 and vm['stress']['net']-cm['stress']['net']>=gate['positive_stressed_net_gain_usd'],
        'no_pair_dd_increase':all(v['pairs'][s]['native_dd_pct']<=c['pairs'][s]['native_dd_pct'] for s in PLAN['symbols']),
        'no_worse_average_stressed_loss':vm['stress']['average_loss'] is not None and vm['stress']['average_loss']>=cm['stress']['average_loss'],
        'no_order_error_increase':all(all(n<=c['pairs'][s]['audit']['errors'][k] for k,n in p['audit']['errors'].items()) for s,p in v['pairs'].items()),
        'no_session_or_range_data_failure':all(all(p['audit']['skips'][k]==0 for k in ('invalid_schedule','range_coverage','range_noncontiguous','range_zero_invalid')) for a in arms.values() for p in a['pairs'].values()),
        'exact_control_parity':all(json.loads((HERE/f'parity_{s}.json').read_text())['passed'] for s in PLAN['symbols'])}
    v['criteria']=checks;v['passed']=all(checks.values())
    output={'status':'complete_exploratory','variants':arms,'plan_sha256':hashlib.sha256((HERE/'plan.json').read_bytes()).hexdigest()}
    (HERE/'summary.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
    def money(x):return 'N/A' if x is None else f'${x:.2f}'
    def pf(x):return 'N/A' if x is None else f'{x:.3f}'
    lines=['# London opening anchor results','',
        'Six native MT5 real-tick runs: three parity controls and three candidate runs; July–December 2025, fixed 250ms delay, independent $993 accounts, 0.5% risk, frozen range-edge SL/2R TP/1R BE. These dates were already examined. No out-of-sample evidence was generated.','',
        'The single candidate moves the range to London 08:00–08:30, while preserving SERVER 12:00 entry cutoff and 17:00 exit. Native range logs show SERVER 10:00–10:30, so the entry opportunity is shorter. All other strategy rules are held fixed. See PREREGISTRATION.md and plan.json for the exact inputs and gates.','',
        '## Independent-account arithmetic totals','',
        'These sums are not a shared-account portfolio. Drawdown is the largest native single-pair equity drawdown; combined and stressed intraday drawdown are unavailable. W/L/zero classify signed net cash P/L, not TP/SL reason. A tiny slipped break-even loss counts as a loss.','',
        '| Arm | Trades W/L/zero | Win rate | Average win / loss | Net / expectancy | PF | Stress net / expectancy | Stress PF | Largest pair DD |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,a in arms.items():
        n,s=a['performance']['native'],a['performance']['stress']
        lines.append(f"| {name} | {n['trades']} ({n['wins']}/{n['losses']}/{n['flats']}) | {n['win_rate_pct']:.2f}% | {money(n['average_win'])} / {money(n['average_loss'])} | {money(n['net'])} / {money(n['expectancy'])} | {pf(n['profit_factor'])} | {money(s['net'])} / {money(s['expectancy'])} | {pf(s['profit_factor'])} | {a['largest_pair_dd_pct']:.2f}% |")
    lines+=['','Native reports retain historical Bid/Ask, broker swap and commission. Stress subtracts an extra hypothetical $7 per round-trip lot after the test, without re-compounding costs or re-running guards; it is a cost sensitivity, not an account simulation. All stress W/L/zero, average win/loss and lot totals are in summary.json. Fixed tester delay cannot guarantee live fills, latency, stop gaps or fees.','',
        '## Per pair','',
        '| Pair | Arm | Trades W/L/zero | Win rate | Avg win / loss | Native net / expectancy | PF | Native equity DD | Stress net / expectancy | Stress PF |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for sym in PLAN['symbols']:
        for name,a in arms.items():
            p=a['pairs'][sym];n,s=p['performance']['native'],p['performance']['stress']
            lines.append(f"| {sym} | {name} | {n['trades']} ({n['wins']}/{n['losses']}/{n['flats']}) | {n['win_rate_pct']:.2f}% | {money(n['average_win'])} / {money(n['average_loss'])} | {money(n['net'])} / {money(n['expectancy'])} | {pf(n['profit_factor'])} | {p['native_dd_pct']:.2f}% | {money(s['net'])} / {money(s['expectancy'])} | {pf(s['profit_factor'])} |")
    lines+=['','## Skipped signals and data/operational checks','',
        '| Pair | Arm | EMA | Spread | Minimum lot | Broker distance | Session/range data | Order/protection errors |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for sym in PLAN['symbols']:
        for name,a in arms.items():
            d=a['pairs'][sym]['audit'];s=d['skips'];data=sum(s[k] for k in ('invalid_schedule','range_coverage','range_noncontiguous','range_zero_invalid'))
            lines.append(f"| {sym} | {name} | {s['EMA']} | {s['spread']} | {s['minimum_lot']} | {s['broker_distance']} | {data} | {sum(d['errors'].values())} |")
    lines+=['','Counts are logged events, not necessarily unique daily setups. Complete native Tester/core logs are used because agent logs can rotate at their size limit. Bar/tick counts match within each pair, all reports state 100% real ticks, and control orders/deals match the frozen reports. Candidate trade sizes are recomputed natively from the changed range and equity. The 100% native quality label does not establish complete M1 coverage: the recorded missing-minute skips fail the stricter data gate and remain in the scored exploratory results.','',
        'After testing, a separate project\'s background Python process reopened this portable terminal. No external task was interrupted. Inputs, native completion and parity were verified for the saved six runs, with no observed report alteration, but exclusive terminal ownership cannot be assumed for future work. See RUNTIME.md.','',
        '## Clock and signal evidence','',
        'For 24 and 27 October 2025 (either side of the EU change), all candidate native range records match SERVER 10:00–10:30. The GBPUSD control has no range on 24 October: native M1 coverage was incomplete, so that control bracket is NOT VERIFIED. No substitute date or rerun was used to erase it. Exact records and coverage errors are in summary.json. The frozen common helper maps London 08:00 to UTC 07:00 in summer and 08:00 in winter, and broker 10:00 in both under UTC+2/EU-DST settings. London cutoff 10:00 and end 15:00 map to SERVER 12:00 and 17:00. These are configured schedule rules; they do not independently prove the broker followed that clock on every historical day. No candidate entry outside [10:30,12:00) was accepted by the audit.','',
        'Exact entry timestamp and direction overlap is descriptive: a new range can produce wholly different signals, stops and sizes. Absent baseline losers are not cash saved, and unmatched candidate entries are not automatically replacement versions of a rejected baseline signal. Detailed overlap rows are retained in summary.json.','',
        '## Registered decision','']
    for k,value in checks.items():lines.append(f"- {k}: {'PASS' if value else 'FAIL'}")
    failed=', '.join(k for k,value in checks.items() if not value)
    lines+=['',f"**London anchor: {'PASS (exploratory screen only)' if v['passed'] else 'FAIL'}**. Failed gates: {failed or 'none'}. No threshold was relaxed after viewing results.",'',
        ('A development-screen pass is only grounds for a separately locked prospective test, not deployment or reliable profitability.' if v['passed'] else 'This candidate does not justify adoption. There is no credible validated improvement from this experiment. Do not select a favorable pair or modify the deadline after seeing these outcomes.'),'',
        'The broader evidence still has repeated use of the historical windows and negative stressed controls. No new variant is installed. The next action is to finish operational retry/logger verification and restore prospective equity coverage only with explicit authorization; any future strategy redesign needs a new hypothesis and genuinely unobserved evaluation. See RUNTIME.md for the live diagnosis.']
    (HERE/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    for name,a in arms.items():print(name,a['performance']['native'],a.get('criteria','control'))

if __name__=='__main__':main()
