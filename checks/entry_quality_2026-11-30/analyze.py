"""Reconcile historical studies, describe fixed baseline features, and score native entry tests."""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import re
import statistics
from decimal import Decimal
from pathlib import Path

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
PLAN=json.loads((HERE/'plan.json').read_text())
BASE=PROJECT/'checks/be_review_2026-11-30/study/development'
COST=Decimal('7')

def save(path,data):
    path.write_text(json.dumps(data,indent=2,default=str)+'\n',encoding='utf-8')

def metrics(rows):
    native=[Decimal(str(x['net'])) for x in rows]
    stressed=[n-Decimal(str(x['volume']))*COST for n,x in zip(native,rows)]
    def m(ns):
        n=len(ns); w=[x for x in ns if x>0];l=[x for x in ns if x<0]
        return {'trades':n,'wins':len(w),'losses':len(l),'flats':n-len(w)-len(l),
                'win_rate_pct':100*len(w)/n if n else 0,
                'average_win':float(sum(w)/len(w)) if w else None,
                'average_loss':float(sum(l)/len(l)) if l else None,
                'net':float(sum(ns)),'expectancy':float(sum(ns)/n) if n else None,
                'profit_factor':float(sum(w)/-sum(l)) if l else None}
    return {'native':m(native),'stress':m(stressed),
            'round_trip_lots':float(sum((Decimal(str(x['volume'])) for x in rows),Decimal(0)))}

def patterns():
    output={}
    for symbol in PLAN['symbols']:
        folder=BASE/symbol/'baseline_1R'
        data=json.loads((folder/'metrics.json').read_text())
        rows=data['trade_rows']
        lines=(folder/'EA_Journal.txt').read_text().splitlines()
        ranges={}; sizing={};spread={}
        for line in lines:
            time=re.search(r'\b(20\d\d\.\d\d\.\d\d \d\d:\d\d:\d\d)\b',line)
            if not time: continue
            stamp=time.group(1)
            m=re.search(r'range high=([\d.]+) low=([\d.]+)',line)
            if m: ranges[stamp[:10]]=float(m.group(1))-float(m.group(2))
            m=re.search(r'SIZING .*?entry=([\d.]+) SL=([\d.]+)',line)
            if m: sizing[stamp]=abs(float(m.group(1))-float(m.group(2)))
            m=re.search(r'PASS spread points actual=([\d.]+)',line)
            if m:spread[stamp]=float(m.group(1))
        point=0.001 if symbol=='USDJPY' else 0.00001
        bytime={}
        for name,a,b in [('08:30-08:59','08:30','09:00'),('09:00-09:59','09:00','10:00'),
                         ('10:00-10:59','10:00','11:00'),('11:00-11:59','11:00','12:00')]:
            bytime[name]=metrics([r for r in rows if a<=r['entry_time'][11:16]<b])
        widths=[ranges[r['entry_time'][:10]] for r in rows if r['entry_time'][:10] in ranges]
        med=statistics.median(widths) if widths else None
        rangestats={}
        if med is not None:
            for name,pred in [('at_or_below_median',lambda x:x<=med),('above_median',lambda x:x>med)]:
                rangestats[name]=metrics([r for r in rows if r['entry_time'][:10] in ranges and pred(ranges[r['entry_time'][:10]])])
        joined=[]
        for r in rows:
            t=r['entry_time']
            if t in sizing and t in spread and sizing[t]>0:
                joined.append({**r,'spread_stop_ratio':spread[t]*point/sizing[t]})
        output[symbol]={'trades':len(rows),'timing_server':bytime,
                        'range_width_median_pips':med/(.01 if symbol=='USDJPY' else .0001) if med is not None else None,
                        'range_absolute_width_split':rangestats,
                        'spread_ratio_exact_timestamp_matched':len(joined),
                        'spread_ratio_at_or_below_15pct':metrics([r for r in joined if r['spread_stop_ratio']<=.15]),
                        'spread_ratio_above_15pct':metrics([r for r in joined if r['spread_stop_ratio']>.15]),
                        'skip_counts':{'ema':sum('BLOCK closed higher-timeframe EMA' in l for l in lines),
                                       'spread':sum('BLOCK spread' in l for l in lines),
                                       'minimum_lot':sum('risk-sized volume below broker minimum' in l for l in lines)}}
    save(HERE/'baseline_patterns.json',output)
    out=['# Baseline patterns: exploratory only','',
         'Data: frozen 1R BE / range SL / 2R TP, EURUSD/GBPUSD/USDJPY, 1 July–31 December 2025. Independent pair tests. The candidate thresholds were registered before generating these tables. Bins and median splits below are descriptive; they cannot validate a rule selected using these same dates.','',
         '## Entry time, broker SERVER clock','',
         '| Pair | Entry time | Trades | Win rate | Native net | Stress net | Stress expectancy |',
         '|---|---|---:|---:|---:|---:|---:|']
    for sym,d in output.items():
        for name,m in d['timing_server'].items():
            n,s=m['native'],m['stress']
            out.append(f"| {sym} | {name} | {n['trades']} | {n['win_rate_pct']:.2f}% | ${n['net']:.2f} | ${s['net']:.2f} | {s['expectancy']:.3f} |")
    out += ['','Times are SERVER times, not London-local timestamps. Earlier cutoff leaves the opening anchor unchanged. Consistency across symbols is required; a favorable bin in one pair is only a hypothesis.','',
            '## Opening range width','',
            '| Pair | Median range pips | Group | Trades | Win rate | Stress net |','|---|---:|---|---:|---:|---:|']
    for sym,d in output.items():
        for name,m in d['range_absolute_width_split'].items():
            n,s=m['native'],m['stress']
            out.append(f"| {sym} | {d['range_width_median_pips']:.2f} | {name} | {n['trades']} | {n['win_rate_pct']:.2f}% | ${s['net']:.2f} |")
    out += ['','These are absolute range widths. The saved journal does not record closed D1 ATR per signal, so a range/volatility outcome claim cannot be reconstructed reliably here. The earlier native range/D1-ATR filter test is the available direct test and already failed its profitability gate.','',
            '## Spread divided by initial stop','',
            '| Pair | Exact-time joins / total | Ratio group | Trades | Native WR | Stress net |','|---|---:|---|---:|---:|---:|']
    for sym,d in output.items():
        for key,name in [('spread_ratio_at_or_below_15pct','<=15%'),('spread_ratio_above_15pct','>15%')]:
            m=d[key];n,s=m['native'],m['stress']
            out.append(f"| {sym} | {d['spread_ratio_exact_timestamp_matched']}/{d['trades']} | {name} | {n['trades']} | {n['win_rate_pct']:.2f}% | ${s['net']:.2f} |")
    out += ['','Missing exact-time joins are excluded from this feature table, not treated as passing signals. The new native test checks the actual pre-send quote, which can differ from this earlier signal-check spread.','',
            '## Rejected and unavailable signal evidence','',
            'The baseline logs contain 145 EURUSD, 135 GBPUSD and 173 USDJPY EMA blocks. All accepted trades already passed the closed H1 EMA rule; rejected signals have no realized outcome, so they cannot be classified as avoided losers or missed winners. No spread or minimum-volume rejection occurred in this baseline. No-cross candles are not logged individually.','',
            'Signal candle bodies, close placement, and exact regime features are not persisted with every rejected signal. Their effect is unknown without a dedicated chronological bar reconstruction. Direction results change by window, and the explicitly tested GBPUSD-short filter failed; the same old direction patterns do not justify another exclusion.']
    (HERE/'BASELINE_PATTERNS.md').write_text('\n'.join(out)+'\n',encoding='utf-8')
    return output

def attribute(control,candidate):
    def key(r):return (r['entry_time'],r['side'])
    c={key(r):r for r in control};v={key(r):r for r in candidate}
    omitted=[r for k,r in c.items() if k not in v]
    new=[r for k,r in v.items() if k not in c]
    def stress(r):return Decimal(str(r['net']))-Decimal(str(r['volume']))*COST
    return {'same_signal_trades':len(c.keys()&v.keys()),'baseline_trades_absent':len(omitted),
            'baseline_native_losers_avoided':sum(float(r['net'])<0 for r in omitted),
            'baseline_native_winners_missed':sum(float(r['net'])>0 for r in omitted),
            'baseline_native_flat_omitted':sum(float(r['net'])==0 for r in omitted),
            'baseline_stressed_losers_avoided':sum(stress(r)<0 for r in omitted),
            'baseline_stressed_winners_missed':sum(stress(r)>0 for r in omitted),
            'new_replacement_trades':len(new),
            'omitted_baseline_stressed_net':float(sum((stress(r) for r in omitted),Decimal(0))),
            'omitted_baseline_signals':omitted,'new_replacement_signals':new}

def summarize():
    screen=HERE/'screen_results.json'
    if not screen.exists():return None
    raw=json.loads(screen.read_text()); result={}
    for variant in PLAN['variants']:
        rows=[];pairs={}
        for sym in PLAN['symbols']:
            d=raw['results'][sym][variant]
            c=raw['results'][sym]['control']
            rows+=d['trade_rows']
            folder=Path(d['report']).parent
            journal=(folder/'EA_Journal.txt').read_text()
            pairs[sym]={'performance':metrics(d['trade_rows']),'native_equity_dd_pct':d['relative_equity_dd_pct'],
                        'error_total':d['order_error_total'],'errors':d['order_error_events'],
                        'filter_ratio_rejections':journal.count('BLOCK RESEARCH spread/stop ratio'),
                        'minimum_lot_rejections':journal.count('risk-sized volume below broker minimum'),
                        'broker_distance_rejections':journal.count('SL/TP violates broker stops/freeze distance'),
                        'ema_rejections':journal.count('BLOCK closed higher-timeframe EMA'),
                        'signal_attribution':attribute(c['trade_rows'],d['trade_rows'])}
        result[variant]={'performance':metrics(rows),'pairs':pairs,
                         'largest_single_pair_native_dd_pct':max(p['native_equity_dd_pct'] for p in pairs.values())}
    c=result['control'];criteria=PLAN['acceptance']
    for variant,d in result.items():
        if variant=='control':continue
        m=d['performance']; cm=c['performance']
        checks={'minimum_baseline_sample':cm['native']['trades']>=criteria['minimum_control_trades'],
                'retention':m['native']['trades']>=.75*cm['native']['trades'],
                'stressed_winrate_gain_3pp':m['stress']['win_rate_pct']-cm['stress']['win_rate_pct']>=3,
                'positive_stressed_net_and_gain_25':m['stress']['net']>0 and m['stress']['net']-cm['stress']['net']>=25,
                'no_pair_native_dd_increase':all(d['pairs'][s]['native_equity_dd_pct']<=c['pairs'][s]['native_equity_dd_pct'] for s in PLAN['symbols']),
                'average_stressed_loss_not_worse':m['stress']['average_loss'] is not None and cm['stress']['average_loss'] is not None and m['stress']['average_loss']>=cm['stress']['average_loss'],
                'no_error_increase':all(all(v<=c['pairs'][s]['errors'].get(k,0) for k,v in d['pairs'][s]['errors'].items()) for s in PLAN['symbols']),
                'parity':all(json.loads((HERE/f'parity_{s}.json').read_text())['passed'] for s in PLAN['symbols'])}
        d.update(criteria=checks,passed=all(checks.values()),retention_pct=100*m['native']['trades']/cm['native']['trades'])
    save(HERE/'summary.json',{'plan_sha256':hashlib.sha256((HERE/'plan.json').read_bytes()).hexdigest(),
                              'status':'exploratory_complete','variants':result})
    out=['# Entry-quality comparison results','',
         'Previously inspected 1 July–31 December 2025; three independent $993 accounts; M5 real-tick model, 250 ms delay; all original frozen strategy inputs unchanged except the declared candidate. SL remains opposite range edge, TP 2R, BE 1R, risk 0.5%. These are exploratory results.','',
         '## Arithmetic pooled results','',
         'This combines trades from separate account simulations. It is not a shared-account portfolio. Largest pair drawdown is shown; shared-account and cost-stressed intraday equity drawdown were not reconstructed.','',
         '| Arm | Trades W/L/F | Native WR | Avg win / loss | Native net / expectancy | PF | Stressed WR | Stressed net / expectancy | Stress PF | Largest pair DD |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    def money(v,places=2):return f'${v:.{places}f}' if v is not None else 'N/A'
    for arm,d in result.items():
        n,s=d['performance']['native'],d['performance']['stress']
        out.append(f"| {arm} | {n['trades']} ({n['wins']}/{n['losses']}/{n['flats']}) | {n['win_rate_pct']:.2f}% | {money(n['average_win'])} / {money(n['average_loss'])} | {money(n['net'])} / {money(n['expectancy'],3)} | {n['profit_factor']:.3f} | {s['win_rate_pct']:.2f}% | {money(s['net'])} / {money(s['expectancy'],3)} | {s['profit_factor']:.3f} | {d['largest_single_pair_native_dd_pct']:.2f}% |")
    out+=['','Broker-reported commission was zero. Stress subtracts an additional hypothetical $7 per round-trip standard lot from each trade after the native run. Historical spreads are in tick prices; fixed delay does not guarantee live fills. Risk-sized lots compound native equity but are not recalculated for the hypothetical fees.','',
          '## Each pair','',
          '| Pair | Arm | Trades | WR | Avg win / loss | Native net / expectancy | PF | Native equity DD | Stress net / expectancy | Ratio / EMA / min-lot / stops skips |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for sym in PLAN['symbols']:
        for arm,d in result.items():
            p=d['pairs'][sym];n,s=p['performance']['native'],p['performance']['stress']
            out.append(f"| {sym} | {arm} | {n['trades']} | {n['win_rate_pct']:.2f}% | {money(n['average_win'])} / {money(n['average_loss'])} | {money(n['net'])} / {money(n['expectancy'],3)} | {n['profit_factor']:.3f} | {p['native_equity_dd_pct']:.2f}% | {money(s['net'])} / {money(s['expectancy'],3)} | {p['filter_ratio_rejections']}/{p['ema_rejections']}/{p['minimum_lot_rejections']}/{p['broker_distance_rejections']} |")
    out+=['','## Avoided baseline losers and missed baseline winners','',
          'An unchanged signal matches symbol + side + exact broker entry time. A later entry on the same day is a replacement, not a retained signal. Removed baseline outcomes are counterfactual attribution, not cash savings; changed equity can resize all later trades. Counts below use native P/L; stressed counts and exact omitted/new records are in summary.json.','',
          '| Pair | Candidate | Baseline losses absent | Baseline wins absent | Baseline flats absent | Replacement entries |',
          '|---|---|---:|---:|---:|---:|']
    for sym in PLAN['symbols']:
        for arm,d in result.items():
            if arm=='control':continue
            a=d['pairs'][sym]['signal_attribution']
            out.append(f"| {sym} | {arm} | {a['baseline_native_losers_avoided']} | {a['baseline_native_winners_missed']} | {a['baseline_native_flat_omitted']} | {a['new_replacement_trades']} |")
    for arm,d in result.items():
        if arm=='control':continue
        a=[p['signal_attribution'] for p in d['pairs'].values()]
        out.append(f"| All independent runs | {arm} | {sum(x['baseline_native_losers_avoided'] for x in a)} | {sum(x['baseline_native_winners_missed'] for x in a)} | {sum(x['baseline_native_flat_omitted'] for x in a)} | {sum(x['new_replacement_trades'] for x in a)} |")
    out+=['','A rejected opportunity does not necessarily consume the session trade slot. The ratio filter produced replacement entries, which is why a simple delete-the-losers analysis would give a misleading result. The native runs include those subsequent eligible crossings, the original daily guard and changed native equity sizing. For the early-cutoff arm, absent entries after 10:00 are determined from the baseline; not logging every quiet excluded bar prevents an exact count of all hypothetical later signals.']
    out+=['','## Preregistered decisions','']
    for arm,d in result.items():
        if arm=='control':continue
        out.append(f"- **{arm}: {'PASS' if d['passed'] else 'FAIL'}**, retention {d['retention_pct']:.2f}%. Failed conditions: "+', '.join(k for k,v in d['criteria'].items() if not v)+'.')
    out+=['','## Interpretation','',
          ('At least one candidate passed this exploratory screen. This does not establish a stable edge or authorize deployment; it needs a locked untouched evaluation and prospective operational evidence.'
           if any(d.get('passed',False) for d in result.values()) else
           'Neither candidate passed. There is no credible evidence here for adopting either rule: any isolated pair-level improvement is insufficient when the registered combined net, drawdown, or win-rate requirements fail. Earlier timing and range patterns differ by pair. No threshold is retuned after seeing these results.'),
          '', 'The next step is to keep these variants out of the running account, retain the future evaluation interval untouched for any separately locked candidate, and gather the missing signal features using the prospective observation plan. Repeatedly modifying thresholds on these dates would make apparent improvements less credible. If a properly specified redesign also fails prospective tests, the strategy may not offer a usable edge after costs.']
    out+=['','Each original input is checked from the native report. Research false-flag controls reproduced frozen normalized orders/deals and bar/tick counts on every pair before candidate interpretation. All comparisons require actual complete tick synchronization, not only the tester History Quality label. The additional input and tester-only initialization guard are isolated from the worktree EA and running terminal.','',
          'The research source compiled with 0 errors and 0 warnings; it rejects initialization outside the tester. Exact reference and research source/binary hashes are in [build_manifest.json](build_manifest.json), with the source snapshot under build/. [VERIFICATION.json](VERIFICATION.json) records all nine completed cases, same per-symbol tick/bar totals, zero order/protection errors, unchanged worktree source and README hashes, preserved installed frozen binary, and both preexisting terminal PIDs. Other project background jobs were observed and left alone; this task made no direct account order or UI action.',
          '',
          'See [PREREGISTRATION.md](PREREGISTRATION.md), [BASELINE_PATTERNS.md](BASELINE_PATTERNS.md), [PRIOR_STUDIES.md](PRIOR_STUDIES.md), [PROSPECTIVE_DEMO_PLAN.md](PROSPECTIVE_DEMO_PLAN.md), [summary.json](summary.json) and the native reports under study/development. No strategy setting has been selected for deployment by this screen.',
          '', 'Execution references: [MetaTrader tester settings](https://www.metatrader5.com/en/terminal/help/algotrading/testing) describe delays and commission options; [real and generated ticks](https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation) explains changing real-tick spreads and possible generated replacements where ticks are missing. Complete synchronization, equal tick counts and reported history quality support comparability; they are not independent proof of perfect broker tick archives.']
    (HERE/'RESULTS.md').write_text('\n'.join(out)+'\n',encoding='utf-8')
    return result

if __name__=='__main__':
    patterns()
    result=summarize()
    print('Baseline diagnostics saved; native screen '+('scored' if result else 'not yet complete'))
