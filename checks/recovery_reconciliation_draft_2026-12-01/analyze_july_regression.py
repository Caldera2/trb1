from pathlib import Path
from collections import Counter
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE/'july_regression'
summary_path=ROOT/'continuation_summary.json'
if not summary_path.exists():summary_path=ROOT/'summary.json'
raw=json.loads(summary_path.read_text(encoding='utf-8'))
out={'run_status':raw['status'],'pairs':{},'log_source':'coverage-checked forwarded native Tester log; Agent byte-offset fragments may be rotated/incomplete',
     'scope':'July 2025 worktree-baseline vs isolated repair; no profitability or broad restart certification'}

for symbol in ('EURUSD','GBPUSD','USDJPY'):
    names=[symbol+'_'+arm for arm in ('baseline','candidate')]
    if any(name not in raw['cases'] for name in names):continue
    base,draft=[raw['cases'][name] for name in names]
    pair={'same_bars_ticks':(base['bars'],base['ticks'])==(draft['bars'],draft['ticks']),
          'same_inputs':base['inputs']==draft['inputs'],'native_history_quality':[base['quality'],draft['quality']],
          'reported_real_tick_gate':base['quality']==draft['quality']=='100% real ticks',
          'arms':{},'entry_differences':[],'deal_differences':[]}
    for name,case in zip(names,[base,draft]):
        log_folder=ROOT/name/'recovered_native_logs'
        if not log_folder.exists():log_folder=ROOT/name/'native_logs'
        paths=list(log_folder.glob('Tester__logs__*.txt'))
        if len(paths)!=1:raise RuntimeError('Forwarded native log not unique: '+name)
        text=paths[0].read_text(encoding='utf-8'); lines=text.splitlines()
        entries=[deal for deal in case['deals'] if deal.get('Direction')=='in']
        exits=[deal for deal in case['deals'] if deal.get('Direction') in ('out','out by')]
        accepted=sum('Accepted ORB|' in line for line in lines)
        opens=sum(' ORB '+symbol+' OPEN ' in line for line in lines)
        closes=sum(' ORB '+symbol+' CLOSE ' in line for line in lines)
        recovered=sum('Recovered position ' in line for line in lines)
        safety=[line for line in lines if 'Close: original risk/session cannot be recovered safely' in line]
        errors=[line for line in lines if any(token in line for token in (
            'missing mandatory hard SL','Order failed:','Entry rejected:','SL modification skipped/rejected:',
            'History snapshot incomplete at ','array out of range','zero divide','invalid pointer'))]
        pair['arms'][name.split('_',1)[1]]={'trades':case['trades'],'net':case['net_profit'],
            'entry_deals':len(entries),'exit_deals':len(exits),'accepted_log':accepted,
            'open_notifications':opens,'close_notifications':closes,'recoveries':recovered,
            'break_even_stop_changes':sum('SL improved to' in line for line in lines),
            'safety_closes':len(safety),'safety_events':safety,'errors':errors,
            'full_entry_log_coverage':accepted==len(entries),'recorded_test_pass':'Test passed in' in text,
            'incomplete_range_messages':sum(bool(re.search(r'M1 coverage \d+/\d+|Non-contiguous M1 range',line)) for line in lines),
            'history_clock_notes':'test clock uses simulated broker seconds; 500ms delays resolve on available simulated ticks'}
    entry_keys=('Time','Symbol','Type','Volume','Price','Comment')
    bentries=[{k:d.get(k) for k in entry_keys} for d in base['deals'] if d.get('Direction')=='in']
    dentries=[{k:d.get(k) for k in entry_keys} for d in draft['deals'] if d.get('Direction')=='in']
    for i in range(max(len(bentries),len(dentries))):
        left=bentries[i] if i<len(bentries) else None;right=dentries[i] if i<len(dentries) else None
        if left!=right:pair['entry_differences'].append({'index':i,'baseline':left,'candidate':right})
    deal_keys=('Time','Symbol','Type','Direction','Volume','Price','Commission','Swap','Profit','Comment')
    bdeals=[{k:d.get(k) for k in deal_keys} for d in base['deals'] if d.get('Symbol')]
    ddeals=[{k:d.get(k) for k in deal_keys} for d in draft['deals'] if d.get('Symbol')]
    for i in range(max(len(bdeals),len(ddeals))):
        left=bdeals[i] if i<len(bdeals) else None;right=ddeals[i] if i<len(ddeals) else None
        if left!=right:pair['deal_differences'].append({'index':i,'baseline':left,'candidate':right})
    draft_stats=pair['arms']['candidate']
    pair['screen_passed']=all((pair['same_bars_ticks'],pair['same_inputs'],pair['reported_real_tick_gate'],
        not pair['entry_differences'],not draft_stats['errors'],draft_stats['full_entry_log_coverage'],
        draft_stats['open_notifications']==draft_stats['entry_deals'],
        draft_stats['close_notifications']==draft_stats['exit_deals'],draft_stats['safety_closes']==0))
    out['pairs'][symbol]=pair

out['all_three_pairs_complete']=len(out['pairs'])==3
out['all_available_screens_passed']=all(p['screen_passed'] for p in out['pairs'].values())
(ROOT/'ANALYSIS.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print(json.dumps(out,indent=2))
