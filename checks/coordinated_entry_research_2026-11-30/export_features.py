"""Export native control signal features, without selecting additional filter rules."""
import csv,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('quality_analysis',HERE/'analyze.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def main():
    rows=[];groups={}
    for sym in m.PLAN['symbols']:
        f=HERE/'study/development'/sym/'control'
        d=json.loads((f/'metrics.json').read_text());fe=m.features(f,'control')['accepted_records']
        if len(fe)!=len(d['trade_rows']):raise RuntimeError('Native feature/entry count differs')
        enriched=[]
        for t,x in zip(d['trade_rows'],fe):
            if t['entry_time'][:10]!=x['broker_time'][:10] or (t['side']=='BUY')!=(int(x['direction'])>0):raise RuntimeError('Feature/entry chronological alignment failed')
            atr=float(x['closed_D1_ATR']);width=float(x['range_width'])
            row={**t,'symbol':sym,**x,'range_to_closed_D1_ATR':width/atr if atr>0 else None,
                 'signed_closed_ema_slope':int(x['direction'])*(float(x['EMA_shift1'])-float(x['EMA_shift4']))}
            rows.append(row);enriched.append(row)
        groups[sym]={}
        for flag in ['candle_pass','slope_pass']:
            groups[sym][flag]={v:m.helper.metrics([r for r in enriched if r[flag]==v]) for v in ['true','false']}
    with (HERE/'baseline_signal_features.csv').open('w',newline='',encoding='utf-8-sig') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    m.save(HERE/'baseline_feature_groups.json',groups)
    out=['# Newly recorded baseline signal features','',
         'All 287 control trades were paired chronologically with the immediately preceding accepted native feature event, checked by broker date and direction. Every feature was computed at signal time from completed bars. Later outcomes are attached solely for descriptive attribution. Candidate thresholds were already locked before these groups were calculated.','',
         '| Pair | Registered feature gate | Baseline group | Trades | Native WR | Native net | Stressed net |','|---|---|---|---:|---:|---:|---:|']
    for sym,flags in groups.items():
        for flag,vs in flags.items():
            for v,d in vs.items():
                n,s=d['native'],d['stress']
                out.append(f"| {sym} | {flag} | {v} | {n['trades']} | {n['win_rate_pct']:.2f}% | ${n['net']:.2f} | ${s['net']:.2f} |")
    out+=['','These are groups of baseline trades, not candidate strategy backtests: suppressing a signal can allow a later crossing, and different realized equity changes lot sizing. The native candidate reruns are authoritative for their full path. Passing the existing price-vs-EMA filter does not imply positive EMA slope; the tests keep that original rule and examine slope as an additional condition.','',
          'baseline_signal_features.csv includes closed-D1-ATR/range ratio, signal body and close location, closed H1 EMA1/EMA4, direction, entry/exit, volume and native P/L. No extra range/ATR or time-bin thresholds were selected from this dataset. Previously blocked original signals still lack realized outcomes. The features reduce a prior evidence gap, but the dates remain examined development data.']
    (HERE/'BASELINE_FEATURES.md').write_text('\n'.join(out)+'\n',encoding='utf-8')
    print('Exported',len(rows),'baseline signal rows with closed-bar features and outcome labels')

if __name__=='__main__':main()
