"""Score native results and audit the recorded closed-bar filter decisions."""
import importlib.util,json,re,hashlib,datetime as dt
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
PLAN=json.loads((HERE/'plan.json').read_text())
spec=importlib.util.spec_from_file_location('prior_metric_functions',PROJECT/'checks/entry_quality_2026-11-30/analyze.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)

def save(p,d):p.write_text(json.dumps(d,indent=2,default=str)+'\n',encoding='utf-8')

def journal_text(folder):
    # Agent logs can rotate at their size limit. The independent tester/core log
    # retains the complete forwarded case, including the same EA messages.
    logs=list((folder/'native_logs').glob('Tester__logs__*.txt'))
    if len(logs)!=1:raise RuntimeError(f'Expected one complete native tester log: {folder}')
    return logs[0].read_text(encoding='utf-8'),str(logs[0])

def features(folder,variant):
    text,source=journal_text(folder)
    records=[];accepted=[];latest=None;violations=[]
    for line in text.splitlines():
        if 'RESEARCH_FEATURE' in line:
            vals=dict(re.findall(r'(direction|body_fraction|close_location|candle_data|candle_pass|EMA_shift1|EMA_shift4|ema_data|slope_pass|range_width|closed_D1_ATR)=([^\s]+)',line))
            bar=re.search(r'signal_bar=(20\d\d\.\d\d\.\d\d \d\d:\d\d:\d\d)',line)
            tm=re.search(r'\b(20\d\d\.\d\d\.\d\d \d\d:\d\d:\d\d)\b',line)
            if not bar or not tm:raise RuntimeError('Feature timestamp missing')
            vals['signal_bar']=bar.group(1);vals['broker_time']=tm.group(1)
            signal=dt.datetime.strptime(vals['signal_bar'],'%Y.%m.%d %H:%M:%S')
            now=dt.datetime.strptime(vals['broker_time'],'%Y.%m.%d %H:%M:%S')
            if not 300<=(now-signal).total_seconds()<360:violations.append('signal candle not last completed M5')
            body=float(vals['body_fraction']);loc=float(vals['close_location']);direction=int(vals['direction'])
            # Reconstruct the two inclusive ratio checks from rounded diagnostic values.
            calc=vals['candle_data']=='true' and body+2e-10>=.5 and (loc+2e-10>=.75 if direction>0 else loc-2e-10<=.25)
            if calc!=(vals['candle_pass']=='true'):violations.append('candle gate diagnostic disagrees')
            delta=direction*(float(vals['EMA_shift1'])-float(vals['EMA_shift4']))
            if vals['ema_data']=='true' and abs(delta)>2e-10 and (delta>0)!=(vals['slope_pass']=='true'):violations.append('slope gate diagnostic disagrees')
            latest=vals;records.append(vals)
        elif ' Accepted ORB|' in line:
            if latest is None:violations.append('entry without prior feature');continue
            accepted.append(latest)
            if variant=='candle_quality' and latest['candle_pass']!='true':violations.append('accepted candle filter failure')
            if variant=='ema_slope' and latest['slope_pass']!='true':violations.append('accepted slope filter failure')
    errors={k:len(re.findall(p,text,re.I)) for k,p in {
        'entry_retcode_rejections':r'Entry attempt\s+\d+\s+retcode=',
        'close_failures':r'Close failed:', 'partial_close_failures':r'Partial close failed:',
        'sl_modification_skipped_or_rejected':r'SL modification skipped/rejected:',
        'explicit_invalid_stops':r'invalid stops?'}.items()}
    return {'journal_source':source,'order_error_events':errors,'order_error_total':sum(errors.values()),
            'feature_events':len(records),'accepted_features':len(accepted),
            'zero_invalid_candle_events':sum(x['candle_data']!='true' for x in records),
            'missing_closed_ema_events':sum(x['ema_data']!='true' for x in records),
            'candle_rejections':text.count('BLOCK RESEARCH CANDLE quality'),
            'slope_rejections':text.count('BLOCK RESEARCH SLOPE direction'),
            'data_rejections':text.count('BLOCK RESEARCH CANDLE DATA')+text.count('BLOCK RESEARCH SLOPE DATA'),
            'minimum_lot_rejections':text.count('risk-sized volume below broker minimum'),
            'violations':violations,'feature_records':records,'accepted_records':accepted}

def main():
    screen=json.loads((HERE/'screen_results.json').read_text());arms={}
    for name in PLAN['variants']:
        rows=[];pairs={}
        for sym in PLAN['symbols']:
            r=screen['results'][sym][name];c=screen['results'][sym]['control']
            if r['status']!='complete' or r['history_quality']!='100% real ticks' or (r['bars'],r['ticks'])!=(c['bars'],c['ticks']):raise RuntimeError('Incomplete or unmatched native data')
            a=features(Path(r['report']).parent,name)
            if a['accepted_features']!=len(r['trade_rows']):a['violations'].append('accepted-feature count differs from native trades')
            pairs[sym]={'performance':helper.metrics(r['trade_rows']),'dd_pct':r['relative_equity_dd_pct'],
                        'order_error_total':a['order_error_total'],'order_errors':a['order_error_events'],
                        'signal_attribution':helper.attribute(c['trade_rows'],r['trade_rows']),'features':a}
            rows+=r['trade_rows']
        arms[name]={'performance':helper.metrics(rows),'pairs':pairs,'max_single_pair_dd_pct':max(p['dd_pct'] for p in pairs.values())}
    control=arms['control'];cm=control['performance'];criteria=PLAN['acceptance']
    for name,a in arms.items():
        if name=='control':continue
        m=a['performance'];a['retention_pct']=100*m['native']['trades']/cm['native']['trades']
        checks={'control_sample':cm['native']['trades']>=criteria['minimum_control_trades'],
                'retention_75pct':a['retention_pct']>=criteria['retention_pct'],
                'stressed_winrate_gain_3pp':m['stress']['win_rate_pct']-cm['stress']['win_rate_pct']>=criteria['stressed_wr_gain_pp'],
                'positive_stressed_net_and_gain_25':m['stress']['net']>0 and m['stress']['net']-cm['stress']['net']>=criteria['positive_stressed_net_gain_usd'],
                'no_pair_dd_increase':all(p['dd_pct']<=control['pairs'][s]['dd_pct'] for s,p in a['pairs'].items()),
                'no_worse_average_stressed_loss':m['stress']['average_loss'] is not None and m['stress']['average_loss']>=cm['stress']['average_loss'],
                'no_order_error_increase':all(all(v<=control['pairs'][s]['order_errors'].get(k,0) for k,v in p['order_errors'].items()) for s,p in a['pairs'].items()),
                'feature_data_and_logic':all(not p['features']['violations'] and p['features']['data_rejections']==0 and p['features']['zero_invalid_candle_events']==0 and p['features']['missing_closed_ema_events']==0 for p in a['pairs'].values()),
                'exact_control_parity':all(json.loads((HERE/f'parity_{s}.json').read_text())['passed'] for s in PLAN['symbols'])}
        a['criteria']=checks;a['passed']=all(checks.values())
    if any(p['features']['violations'] for a in arms.values() for p in a['pairs'].values()):raise RuntimeError('Feature audit violation; inspect before scoring')
    out={'status':'exploratory_complete','plan_sha256':hashlib.sha256((HERE/'plan.json').read_bytes()).hexdigest(),'variants':arms}
    save(HERE/'summary.json',out)
    lines=['# Coordinated candle-quality and EMA-slope results','',
           'Frozen three-pair ORB, 1 July–31 December 2025, M5 real-tick model, fixed 250ms delay, $993 independent deposit per pair, 0.5% risk, range-edge SL, 2R TP, 1R BE. These dates were already examined; every result here is exploratory. No SL/TP or BE experiment was repeated. Control parity runs verify the new test-only gates preserve the frozen strategy when false.','',
           '## Arithmetic pooled results','',
           'The pooled statistics combine separate single-pair tester accounts. They are not a shared-account portfolio. DD is the largest single-pair native relative equity DD; no combined or stressed intraday equity DD is asserted.','',
           '| Arm | Trades W/L/F | Native WR | Native avg win / loss | Native net / expectancy | Native PF | Stressed net / expectancy | Stress PF | Largest pair DD |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    def money(v,n=2):return f'${v:.{n}f}' if v is not None else 'N/A'
    for name,a in arms.items():
        n,s=a['performance']['native'],a['performance']['stress']
        lines.append(f"| {name} | {n['trades']} ({n['wins']}/{n['losses']}/{n['flats']}) | {n['win_rate_pct']:.2f}% | {money(n['average_win'])} / {money(n['average_loss'])} | {money(n['net'])} / {money(n['expectancy'],3)} | {n['profit_factor']:.3f} | {money(s['net'])} / {money(s['expectancy'],3)} | {s['profit_factor']:.3f} | {a['max_single_pair_dd_pct']:.2f}% |")
    lines+=['','Stress subtracts an extra hypothetical $7 per round-trip standard lot after native testing; native broker commission was zero. Stressed lots do not re-compound costs. This is a sensitivity charge, not an execution guarantee or actual commission schedule. Detailed stressed W/L/zero and average gains/losses are in summary.json.','',
            '## Per-pair results','',
            '| Pair | Arm | Trades W/L/F | WR | Avg win / loss | Net / expectancy | PF | Native DD | Stress net / expectancy | Candle/slope/data skips |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for sym in PLAN['symbols']:
        for name,a in arms.items():
            p=a['pairs'][sym];n,s=p['performance']['native'],p['performance']['stress'];f=p['features']
            lines.append(f"| {sym} | {name} | {n['trades']} ({n['wins']}/{n['losses']}/{n['flats']}) | {n['win_rate_pct']:.2f}% | {money(n['average_win'])} / {money(n['average_loss'])} | {money(n['net'])} / {money(n['expectancy'],3)} | {n['profit_factor']:.3f} | {p['dd_pct']:.2f}% | {money(s['net'])} / {money(s['expectancy'],3)} | {f['candle_rejections']}/{f['slope_rejections']}/{f['data_rejections']} |")
    lines+=['','## Baseline losses avoided, wins missed, and replacements','',
            'Signals match symbol + side + exact entry timestamp. Baseline outcomes absent from a candidate are counterfactual attribution, not cash saved. A later crossing on the same day is a replacement. Native reruns include replacement trades and equity-dependent resizing.','',
            '| Pair | Candidate | Baseline losses absent | Baseline wins absent | Flats absent | Replacement entries |','|---|---|---:|---:|---:|---:|']
    for sym in PLAN['symbols']:
        for name,a in arms.items():
            if name=='control':continue
            f=a['pairs'][sym]['signal_attribution']
            lines.append(f"| {sym} | {name} | {f['baseline_native_losers_avoided']} | {f['baseline_native_winners_missed']} | {f['baseline_native_flat_omitted']} | {f['new_replacement_trades']} |")
    for name,a in arms.items():
        if name=='control':continue
        fs=[p['signal_attribution'] for p in a['pairs'].values()]
        lines.append(f"| All independent runs | {name} | {sum(f['baseline_native_losers_avoided'] for f in fs)} | {sum(f['baseline_native_winners_missed'] for f in fs)} | {sum(f['baseline_native_flat_omitted'] for f in fs)} | {sum(f['new_replacement_trades'] for f in fs)} |")
    lines+=['','## Preset decisions','']
    for name,a in arms.items():
        if name=='control':continue
        failed=', '.join(k for k,v in a['criteria'].items() if not v)
        lines.append(f"- **{name}: {'PASS' if a['passed'] else 'FAIL'}**; retained {a['retention_pct']:.2f}%, stressed WR {a['performance']['stress']['win_rate_pct']:.2f}%. Failed conditions: {failed or 'none'}.")
    lines+=['','## Closed-bar and implementation evidence','',
            'Source CopyRates is series-indexed: the candidate reads bars[1], while the original ClosedDirection requires that bar to end at the current signal-bar opening. Native feature timestamps were checked to be 300–359 seconds after signal_bar. H1 EMA is read through BufferValue at shifts 1 and 4; the original H1 price-direction check remains. No current-bar candle or EMA0 is used. The feature log was independently recalculated at rounded diagnostic precision, and every accepted candidate entry was checked against its enabled gate. Zero/invalid range and unavailable closed EMA have explicit rejection paths, counted above; they are not silently replaced. See summary.json for the actual data-availability counts.','',
            'The research source compiles with 0 errors/0 warnings and cannot initialize outside the tester. It adds only two default-false entry flags and diagnostic logs to a separate frozen source copy. Production worktree EA/README changes were preserved. [build_manifest.json](build_manifest.json) gives exact hashes; each parity_SYMBOL.json records normalized order/deal equality against the frozen reports.','',
            'Agent-log size rotation made the filtered EA_Journal incomplete for the last two slope cases. No raw file was overwritten or rerun: the complete independently captured Tester/core log retained their forwarded EA messages. Feature audits, skipped-signal counts and order-error counts were reconstructed from that complete native log for every arm. The native reports and trades already reconciled normally; the correction concerns evidence collection, not strategy outcomes.','',
            '## Interpretation and next action','',
            ('At least one candidate passed this development screen, which is only a reason for a separately locked untouched test. It does not authorize installation or establish a reliable edge.' if any(a.get('passed') for a in arms.values()) else 'Neither candidate passed the registered criteria. There is no evidence sufficient to adopt either filter from this screen. No threshold is relaxed, optimized or combined after viewing outcomes.'),
            '', 'The historical windows have been reused across several candidate families, so apparent selection gains can reflect fitting to those windows. No new genuinely out-of-sample evidence was generated. Follow the prospective data/forward plan rather than repeatedly tuning these dates; any redesign requires a defined hypothesis and untouched prospective evaluation. No account, chart, risk setting or order was changed by this task.','',
            'Related files: [PREREGISTRATION.md](PREREGISTRATION.md), [plan.json](plan.json), [summary.json](summary.json), and native reports under study/development. Coordination roles and final conclusions are recorded separately in HANDOFF.md.']
    (HERE/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(f"{k}: trades={a['performance']['native']['trades']} WR={a['performance']['native']['win_rate_pct']:.2f}% stress={a['performance']['stress']['net']:.2f} DD={a['max_single_pair_dd_pct']:.2f}% passed={a.get('passed','control')}" for k,a in arms.items()))

if __name__=='__main__':main()
