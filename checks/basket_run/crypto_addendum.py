"""Document the close-only addendum from saved native evidence; no EA changes."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import csv
import json
import re

ROOT=Path(__file__).resolve().parent
START='<!-- crypto-addendum -->'
END='<!-- end-crypto-addendum -->'
def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+'\n'.join('| '+' | '.join(str(x) for x in row)+' |' for row in rows)+'\n'
def clean(line):
    m=re.search(r'\b2026\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}',line)
    return line[m.start():] if m else line
def export(path,rows,fields):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def collect():
    folder=ROOT/'diagnostic_spread_off/ETHUSD'
    agent=(folder/'agent.log').read_text(encoding='utf-8')
    lines=agent.splitlines();attempts=[]
    for line in lines:
        m=re.search(r'(2026\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}).*?Entry attempt (\d+) retcode=(\d+) (.*)',line)
        if m:
            tm,n,code,desc=m.groups();dt=datetime.strptime(tm,'%Y.%m.%d %H:%M:%S')
            attempts.append({'broker_time':tm,'attempt_index':int(n),'retcode':int(code),'EA_description':desc,'signal_bar':dt.replace(minute=dt.minute//5*5,second=0).isoformat(sep=' ')})
    assert attempts and all(x['retcode']==10044 for x in attempts)
    export(folder/'entry_attempts.csv',attempts,list(attempts[0]))
    counts=Counter(x['broker_time'][:10] for x in attempts)
    export(folder/'requests_by_broker_day.csv',[{'broker_date':d,'requests':n} for d,n in sorted(counts.items())],['broker_date','requests'])
    first=next(i for i,x in enumerate(lines) if 'Entry attempt ' in x)
    context='\n'.join(clean(x) for x in lines[max(0,first-5):first+8])
    (folder/'first_request_context.txt').write_text(context+'\n')
    fields=json.loads((folder/'report_fields.json').read_text(encoding='utf-8'))
    blocks=Counter(re.findall(r'\bBLOCK ([^\r\n]+)',agent))
    result={'only_changed_input':'InpSpreadFilter=false','all_other_75_inputs_unchanged':True,'research_only':True,
        'native_report_trades':int(fields['Total Trades']),'native_report_deals':int(fields['Total Deals']),
        'order_requests':len(attempts),'close_only_10044_rejections':len(attempts),'retcode_description_in_EA':'unknown retcode 10044',
        'native_Trades_message':'Only position closing is allowed','attempt_indices':dict(Counter(str(x['attempt_index']) for x in attempts)),
        'max_requests_per_signal_bar':max(Counter(x['signal_bar'] for x in attempts).values()),'days_with_multiple_requests':sum(n>1 for n in counts.values()),
        'max_requests_per_day':max(counts.values()),'accepted_log_lines':sum('Accepted ' in x for x in lines),'ambiguous_log_lines':sum('Ambiguous entry result:' in x for x in lines),
        'filter_blocks':dict(blocks),'SL_TP_safety_skip_lines':[clean(x) for x in lines if 'BLOCK SL/TP' in x],
        'same_session_first_two_requests':[x['broker_time'] for x in attempts if x['broker_time'].startswith(attempts[0]['broker_time'][:10])][:2],
        'tester_allowed_entries':False,'explicit_SYMBOL_TRADE_MODE_preflight_in_EA':False,'transient_retry_cap_static':{'additional_retries':2,'maximum_total_attempts_per_signal':3,'generic_transient_exhaustion_observed':False},
        'definite_rejection_slot_consumption':'No in the observed normal path; repeated requests in one session with InpMaxTrades=1 confirm the slot remained available. Source rolls the persisted reservation back after definite rejection.',
        'uncertain_outcomes_static':'TIMEOUT, PLACED or CONNECTION reserve/disable the session conservatively; not exercised.',
        'baseline':{s:json.loads((ROOT/s/'audit_results.json').read_text(encoding='utf-8'))['block_counts'] for s in ['BTCUSD','ETHUSD','SOLUSD']},
        'baseline_BTC_counts_are_unavailable':True,'source_changes':False}
    assert result['native_report_trades']==0 and result['native_report_deals']==0 and result['accepted_log_lines']==0
    (ROOT/'crypto_addendum_review.json').write_text(json.dumps(result,indent=2))
    return result,context

def apply_reports():
    a=json.loads((ROOT/'crypto_addendum_review.json').read_text(encoding='utf-8'))
    c=json.loads((ROOT/'combined_results.json').read_text(encoding='utf-8'))
    context=(ROOT/'diagnostic_spread_off/ETHUSD/first_request_context.txt').read_text(encoding='utf-8')
    intro='**Crypto classification: research only, not tradable on this account.** Current BTCUSD, ETHUSD and SOLUSD modes are CLOSEONLY. Default ETH/SOL runs stopped at spread filtering; the separately authorized ETH spread-off diagnostic reached the tester and all 120 requests were rejected with 10044. No crypto entry was allowed in that diagnostic. See [close-only review](CRYPTO_REVIEW.md).\n\n'
    review='# Crypto close-only review\n\n'+intro
    review+='The three-month frozen baseline and the optional spread-off diagnostic are separate. Production code/defaults stayed unchanged; the diagnostic changed only `InpSpreadFilter=false`, retaining the other 75 inputs, dates, $993 deposit, 1:1000, real ticks and magic 26021105. Its P&L is not used to judge the strategy. The original ETH preset was restored in the idle tester afterwards.\n\n'
    review+=table(['Symbol/run','Spread blocks','EMA blocks','Weekday blocks','Minimum-lot blocks','Order requests / outcome'],[
        ['BTCUSD baseline','unavailable','unavailable','unavailable','unavailable','No EA init; three history failures'],
        ['ETHUSD baseline',204,0,32,0,'0; spread prevented broker test'],
        ['SOLUSD baseline',167,0,30,0,'0; spread prevented broker test'],
        ['ETHUSD spread-off diagnostic',0,83,32,0,'120; all rejected 10044; 0 orders/deals'],
    ])
    review+='\nThe diagnostic also had one safe SL/TP-distance rejection before sending. Baseline range-coverage skips remain separate: ETHUSD 15 and SOLUSD 16. Counts are first failing checks at candidate crossings, not rejected trading days. Zero EMA/minimum-lot blocks in the baseline do not prove those later checks passed.\n\n'
    review+=table(['Baseline checked spreads, points','Minimum','Median','Maximum','Default cap'],[['ETHUSD',465,486,718,40],['SOLUSD',131,132,142,40]])
    review+='\nWith point 0.01, ETHUSD checked spreads were $4.65–$7.18 and SOLUSD $1.31–$1.42, against a $0.40 cap. BTCUSD has no historical candidate spread counts; its latest 6000-point quote is a current snapshot, not a backtest rejection count.\n\n'
    review+='First default candidate examples, simulated broker times:\n\n```text\n'
    for symbol in ('ETHUSD','SOLUSD'):
        lines=(ROOT/symbol/'EA_Journal.txt').read_text(encoding='utf-8').splitlines()
        i=next(i for i,x in enumerate(lines) if 'BLOCK spread' in x)
        review+='\n'.join(lines[max(0,i-2):i+1])+'\n'
    review+='```\n\nFirst diagnostic request and the next request in that same session:\n\n```text\n'+context+'```\n\n'
    review+='The native tester enforced close-only on ETHUSD in this diagnostic. [MetaQuotes identifies 10044 as TRADE_RETCODE_CLOSE_ONLY](https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes). BTCUSD never initialized and SOLUSD had no order attempts, so their rejection behavior is **not empirically tested**; they share the same EA path and current restriction. No claim is made that a tester always applies present-day permissions to every symbol.\n\n'
    review+=table(['Robustness question','Observed / source evidence'],[
        ['Checks SYMBOL_TRADE_MODE before entry?','No explicit check in ORB_EA or the installed CTrade PositionOpen path. Account/terminal permissions, order-type and filling checks exist; the tester rejects the request.'],
        ['Clear rejection log?','Numeric code retained: Entry attempt 1 retcode=10044 unknown retcode 10044. EA description is incomplete; native Trades journal spells out Only position closing is allowed.'],
        ['Retry cap / order spam?','All 120 were attempt 1; no retry for this permanent code. At most one request per M5 signal bar; maximum seven requests in one day. These are separate fresh crossings, not 120 retries.'],
        ['InpRetries=2 semantics','Two additional retries, at most three total attempts for listed transient codes. Generic transient exhaustion was not exercised.'],
        ['Does definite rejection consume session slot?','No in normal observed execution: requests at 2026.07.23 08:35:07 and 09:50:07 in the same one-trade session; 32 dates had multiple requests. Persisted reservation rolls back.'],
        ['Ambiguous outcomes','Source intentionally disables/reserves the session for TIMEOUT, PLACED or CONNECTION to avoid duplicates. No such event occurred.'],
        ['False entries / duplicate positions?','Native report: zero orders, zero trading deals, zero trades; no Accepted lines. No duplicate requests within a signal bar. Successful-fill/reconnection paths are not tested by this rejection-only run.'],
    ])
    review+='\nSource locations: `ORB_EA.mq5:561` retryable codes; `:638` entry permission checks; `:644` bounded retry loop; `:650` crash-safe reservation; `:661` numeric rejection log; `:668` rollback; `:716` one attempt per signal bar. Installed `Trade/Trade.mqh:303` checks order type/filling then sends, with `OrderTypeCheck` at line 1599 reading SYMBOL_ORDER_MODE rather than SYMBOL_TRADE_MODE. No code was changed.\n\n'
    review+='Reporting findings: the explicit symbol-mode precheck is absent, and the EA’s human-readable decoder gives “unknown retcode 10044” at 2026.07.23 08:35:07 (and subsequent rejections). Numeric diagnostics and the native Trades message are usable; retry/slot behavior for definite close-only rejection was clean. The pre-existing sizing precision defect remains unresolved.\n\n'
    review+='Current permissions allow only the three forex symbols to be considered for a future forward test. No EA was activated here. Recheck specifications immediately before starting; the current snapshot cannot establish whether the crypto restriction is temporary, permanent or account-type related. No support message was sent. Do not add crypto automatically merely because permissions reopen: retain frozen inputs and finish the missing verification and sizing correction in their own tasks.\n\n'
    review+='Diagnostic evidence: [native HTML](diagnostic_spread_off/ETHUSD/ETHUSD.htm), [full agent journal](diagnostic_spread_off/ETHUSD/agent.log), [all requests](diagnostic_spread_off/ETHUSD/entry_attempts.csv), [actual input verification](diagnostic_spread_off/ETHUSD/actual_input_verification.json), [preset restoration](diagnostic_spread_off/settings_restored.json).\n'
    (ROOT/'CRYPTO_REVIEW.md').write_text(review,encoding='utf-8')
    anomaly_path=ROOT/'ANOMALIES.md'
    anomaly_text=re.sub(re.escape(START)+'.*?'+re.escape(END)+'\n*','',anomaly_path.read_text(encoding='utf-8'),flags=re.S)
    anomaly_text+='\n'+START+'\n## Subsequent authorized close-only diagnostic\n\nETHUSD, simulated broker 2026.07.23 08:35:07: native Trades log says "Only position closing is allowed"; EA logs "Entry attempt 1 retcode=10044 unknown retcode 10044". The same definite rejection occurred 120 times at separate fresh crossings, without retry loops or accepted positions. The missing explicit symbol-mode preflight and incomplete EA description are recorded in [CRYPTO_REVIEW.md](CRYPTO_REVIEW.md). No source fix was applied.\n'+END+'\n'
    anomaly_path.write_text(anomaly_text,encoding='utf-8')
    scope=table(['Portfolio quantity','Forex-only: three pairs','All six: hypothetical'],[
        ['Saved baseline trades',137,'137 observed in available subset; BTCUSD unknown'],
        ['Measured peak original entry-SL risk',f"${c['peak_initial_SL_risk']['initial_SL_risk_USD']:.2f} / 1.500% of $993",'Not reconstructable for all six; available-subset peak is $14.90'],
        ['Maximum reconstructed equity drawdown',f"${c['max_equity_drawdown_USD']:.2f} / {c['max_equity_drawdown_pct']:.3f}%",'Unknown for complete six-symbol basket'],
        ['Worst realized broker day',f"{c['worst_realized_day']['broker_date']}: ${c['worst_realized_day']['realized_net_USD']:.2f}",'Unknown for complete six-symbol basket'],
        ['Shared 2% daily-equity breaches','None in saved-trade quote replay','Cannot determine with missing BTC history'],
        ['Nominal simultaneous 0.5% positions at fixed $993','3 × $4.965 = $14.895 (1.5%)','6 × $4.965 = $29.79 (3.0%)'],
    ])
    comparison='## Separate portfolio scopes\n\n'+scope+'\nNominal simultaneous-position arithmetic is a stress illustration, not a measured reconstruction or a hard ceiling: the sizing precision defect, changing equity, execution and costs can make actual risk differ. Diagnostic requests are excluded from both frozen-baseline analyses.\n\n'
    allsix='## All six — hypothetical, incomplete\n\nThe fixed basket remains EURUSD, GBPUSD, USDJPY, BTCUSD, ETHUSD and SOLUSD. Crypto results are **research only, not tradable on this account**. ETHUSD/SOLUSD supplied no baseline positions under the frozen spread cap; BTCUSD supplied no completed run. Consequently the observed available-subset curve equals the forex curve, but full six-symbol equity, drawdown, peak risk and daily-limit breaches are unknown. BTCUSD must not be assigned a fabricated zero return.\n\nThe nominal six-position stress assumes all six simultaneously risk exactly 0.5% of one fixed $993 equity: $29.79, or 3.0%, versus the three-forex nominal $14.895, or 1.5%. It is not what these runs produced, does not establish admissible trades, and is not an enforced bound while sizing/portfolio guards are unresolved. Crypto same-direction exposure and forex/crypto correlation cannot be estimated from unfilled/rejected requests.\n\nDo not merge the optional ETH spread-off diagnostic into the frozen portfolio. It proves close-only rejection on ETH, with zero accepted entries, and uses a different filter setting. Recheck all three crypto trade modes before a future demo starts; keep their identities and parameters fixed if permissions change. The two missing shared guard inputs remain absent. No six-chart deployment occurred.\n'
    def strip(text):return re.sub(re.escape(START)+'.*?'+re.escape(END)+'\n*','',text,flags=re.S)
    for symbol in ('BTCUSD','ETHUSD','SOLUSD'):
        p=ROOT/symbol/'RESULTS.md';text=strip(p.read_text(encoding='utf-8'));pos=text.find('\n\n')+2
        block='**Research only, not tradable on this account.** Latest trade mode: CLOSEONLY. '+('No initialized BTC test exists.' if symbol=='BTCUSD' else ('The separate ETH spread-off diagnostic had 120 close-only rejections; baseline counts below are unchanged.' if symbol=='ETHUSD' else 'No SOL order was attempted with default spread filtering; tester permission handling remains unexercised.'))+' See [crypto review](../CRYPTO_REVIEW.md).\n\n'
        p.write_text(text[:pos]+START+'\n'+block+END+'\n\n'+text[pos:],encoding='utf-8')
    p=ROOT/'RESULTS.md';text=strip(p.read_text(encoding='utf-8'));pos=text.find('\n\n')+2
    p.write_text(text[:pos]+START+'\n'+intro+END+'\n\n'+text[pos:],encoding='utf-8')
    p=ROOT/'COMBINED.md';text=strip(p.read_text(encoding='utf-8')).replace('## Forex-only saved-trade reconstruction\n\n','')
    pos=text.find('\n\n')+2;text=text[:pos]+START+'\n'+intro+comparison+END+'\n\n'+text[pos:]
    text=text.replace('Concurrent positions occurred on','## Forex-only saved-trade reconstruction\n\nConcurrent positions occurred on',1)
    text=text.replace('![Reconstructed combined equity and drawdown](combined_equity.png)','![Forex-only reconstructed equity and drawdown](forex_equity.png)')
    text+='\n'+START+'\n'+allsix+END+'\n'
    p.write_text(text,encoding='utf-8')
    fx={**c,'analysis_scope':'FOREX_ONLY','completed_symbols':['EURUSD','GBPUSD','USDJPY'],'excluded_symbols':[],
        'scope_note':'The available saved-trade replay contains forex positions only; baseline crypto orders were zero. BTC absence is not part of the forex universe. The separate spread-off diagnostic is excluded.'}
    (ROOT/'forex_results.json').write_text(json.dumps(fx,indent=2))
    (ROOT/'all_six_hypothetical.json').write_text(json.dumps({'scope':'ALL_SIX_HYPOTHETICAL_INCOMPLETE','fixed_symbols':['EURUSD','GBPUSD','USDJPY','BTCUSD','ETHUSD','SOLUSD'],'complete_reconstruction_possible':False,'missing':'BTCUSD usable real-tick backtest','complete_basket_peak_SL_risk_USD':None,'complete_basket_drawdown_USD':None,'complete_basket_2pct_daily_breach_dates':None,'nominal_fixed_993_six_times_half_percent_USD':29.79,'nominal_percent':3,'nominal_is_not_observed_or_enforced':True,'research_crypto_not_tradable':True,'diagnostic_excluded_from_baseline':True},indent=2))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import pandas as pd
    frame=pd.read_csv(ROOT/'combined_equity_minute.csv',parse_dates=['broker_time']).set_index('broker_time')
    eq=frame.iloc[:,0];dd=eq.cummax()-eq
    fig,axes=plt.subplots(2,1,figsize=(11,6.4),sharex=True,gridspec_kw={'height_ratios':[2,1]})
    axes[0].plot(eq.index,eq.values,color='#16605b',linewidth=1);axes[0].axhline(993,color='#777',linestyle='--',linewidth=.7)
    axes[0].set_title('Forex-only: fixed saved trades reconstructed from quotes');axes[0].set_ylabel('Reconstructed equity (USD)')
    axes[1].fill_between(eq.index,0,-dd.values,color='#b34842',alpha=.65);axes[1].set_ylabel('Drawdown (USD)');axes[1].set_xlabel('Broker date, 22 July–20 October 2026')
    for ax in axes:ax.grid(alpha=.18)
    fig.tight_layout();fig.savefig(ROOT/'forex_equity.png',dpi=170);plt.close(fig)

if __name__=='__main__':
    result,_=collect();apply_reports()
    print(json.dumps({k:result[k] for k in ['order_requests','close_only_10044_rejections','attempt_indices','max_requests_per_signal_bar','days_with_multiple_requests','max_requests_per_day','native_report_trades']},indent=2))
