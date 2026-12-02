"""Read-only saved-report/log audit; never imports MT5 or controls a terminal."""
import datetime as dt,hashlib,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
sys.path.insert(0,str(PROJECT/'checks/risk_study'))
from analyze import parsed_report
STAMP=re.compile(r'\b(2025\.\d\d\.\d\d \d\d:\d\d:\d\d)\b')
def when(s):return dt.datetime.strptime(s,'%Y.%m.%d %H:%M:%S')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    pairs={};events=[]
    for sym in ('EURUSD','GBPUSD','USDJPY'):
        old=PROJECT/f'checks/be_review_2026-11-30/study/development/{sym}/baseline_1R'
        case=PROJECT/f'checks/runtime_session_review_2026-11-30/study/development/{sym}/control'
        p=next((case/'native_logs').glob('Tester__logs__*.txt'))
        text=p.read_text(encoding='utf-8');lines=text.splitlines()
        fields,orders,deals=parsed_report(old/'report.htm')
        entry_by_order={str(d['Order']):d for d in deals if d.get('Direction')=='in'}
        orders_by_id={str(o['Order']):o for o in orders}
        entries={};current=None;recent_deal=None;signal=None;ranges={};closes=[]
        for n,line in enumerate(lines,1):
            tm=STAMP.search(line)
            if not tm:continue
            stamp=tm.group(1)
            if ' range high=' in line:ranges[stamp[:10]]={'line':n,'text':line}
            if ' confirmed close crossing ' in line:signal={'time':stamp,'line':n,'text':line}
            m=re.search(r'deal #(\d+) (buy|sell).*?based on order #(\d+)',line)
            if m:recent_deal={'deal':m[1],'order':m[3],'time':stamp,'line':n,'text':line}
            if ' Accepted ORB|' in line:
                if recent_deal is None or recent_deal['time']!=stamp:raise RuntimeError('Cannot bind entry to native fill')
                position=recent_deal['order'];d=entry_by_order[position];o=orders_by_id[position]
                if d['Time']!=stamp:raise RuntimeError('Native/frozen entry timestamp mismatch')
                current=position
                entries[position]={'symbol':sym,'position':position,'signal':signal,'accept_time':stamp,
                    'accept_line':n,'accept_text':line,'entry_deal':d,'entry_order':o,
                    'native_fill':recent_deal,'range':ranges.get(stamp[:10]),'recovered':[],'open_notifications':[]}
            m=re.search(r'Recovered position (\d+) original risk=',line)
            if m and m[1] in entries:entries[m[1]]['recovered'].append({'time':stamp,'line':n,'text':line})
            if f'ORB {sym} OPEN ' in line and current in entries:
                entries[current]['open_notifications'].append({'time':stamp,'line':n,'text':line})
            if 'Close: ' in line and 'comment=ORB|SAFETYCLOSE' in line:
                m=re.search(r'position=(\d+)',line)
                if not m or m[1] not in entries:raise RuntimeError('Safety close without matched accepted entry')
                record=entries[m[1]];record['close']={'time':stamp,'line':n,'text':line}
                closes.append(record)
        oldtext=(old/'EA_Journal.txt').read_text(encoding='utf-8')
        old_ids=re.findall(r'Close: .*?position=(\d+) comment=ORB\|SAFETYCLOSE',oldtext)
        if sorted(old_ids)!=sorted(x['position'] for x in closes):raise RuntimeError('Old original journal safety-close IDs differ')
        histogram={};delayed_success=[];missing=[]
        closed_ids={e['position'] for e in closes}
        for record in entries.values():
            record['signal_to_accept_seconds']=(when(record['accept_time'])-when(record['signal']['time'])).total_seconds()
            label=f"lag{record['signal_to_accept_seconds']:g}s_safety{record['position'] in closed_ids}"
            histogram[label]=histogram.get(label,0)+1
            if record['position'] not in closed_ids and record['signal_to_accept_seconds']>0:delayed_success.append(record)
            if record['position'] not in closed_ids and (not record['recovered'] or not record['open_notifications']):missing.append(record)
        if len(entries)!=int(fields['Total Trades']):raise RuntimeError('Accepted count does not reconcile')
        pairs[sym]={'accepted':len(entries),'safety_closes':len(closes),'signal_accept_histogram':histogram,
            'delayed_accept_without_safety':delayed_success,'non_safety_missing_recovery_or_open':missing,
            'original_journal':str(old/'EA_Journal.txt'),'original_report':str(old/'report.htm'),
            'native_core_log':str(p),'core_log_sha256':sha(p),'events':closes}
        events+=closes
    output={'status':'read_only_observational','pairs':pairs,'safety_event_count':len(events),
        'all_safety_accepted_after_signal':all(e['signal_to_accept_seconds']>0 for e in events),
        'all_safety_missing_recovered':all(not e['recovered'] for e in events),
        'all_safety_missing_open_notification':all(not e['open_notifications'] for e in events),
        'all_safety_original_sl_positive':all(float(e['entry_order']['S / L'])>0 for e in events),
        'all_safety_range_previously_built':all(e['range'] is not None for e in events),
        'root_cause_status':'PROBABLE, not instrumented/reproduced by this read-only audit'}
    (HERE/'evidence.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in output.items() if k!='pairs'})
    for s,p in pairs.items():print(s,p['accepted'],p['safety_closes'],p['signal_accept_histogram'],'delayed_no_safety',len(p['delayed_accept_without_safety']),'missing_no_safety',len(p['non_safety_missing_recovery_or_open']))
    lines=['# Frozen-control safety-close observations','',
        'Read-only saved log/report audit. No terminal, scanner, account or source changed. The three newly saved false-flag control runs have exact frozen orders/deals parity. Safety-close position IDs were also independently matched to the original frozen baseline EA_Journal files. This audit uses complete native core logs to avoid agent-log rotation.','',
        '| Pair | Position | Signal time | Accepted | Safety close | Lag seconds | Original order SL | Recovery / OPEN logs |',
        '|---|---:|---|---|---|---:|---:|---|']
    for e in events:lines.append(f"| {e['symbol']} | {e['position']} | {e['signal']['time']} | {e['accept_time'][11:]} | {e['close']['time'][11:]} | {e['signal_to_accept_seconds']:g} | {e['entry_order']['S / L']} | {len(e['recovered'])} / {len(e['open_notifications'])} |")
    lines+=['','## Counterexample check','']
    for s,p in pairs.items():
        lines.append(f"- {s}: {p['accepted']} accepted entries, {p['safety_closes']} safety closes. Lag histogram: {p['signal_accept_histogram']}. Delayed accepts without safety close: {len(p['delayed_accept_without_safety'])}; non-safety entries missing recovery or OPEN log: {len(p['non_safety_missing_recovery_or_open'])}.")
        for e in p['delayed_accept_without_safety']:lines.append(f"  - Delayed success: position {e['position']}, signal {e['signal']['time']}, accepted {e['accept_time']}, recovery/OPEN {len(e['recovered'])}/{len(e['open_notifications'])}.")
    lines+=['','All exact records and original line numbers are in evidence.json. Timing correlation cannot show the actual callback TimeCurrent, selected deal list, RecordIndex or original_sl at the failed call. The hypothesis requires a separate instrumented/fault-injection reproduction.']
    (HERE/'OBSERVATIONS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
if __name__=='__main__':main()
