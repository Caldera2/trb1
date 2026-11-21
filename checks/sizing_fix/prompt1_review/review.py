"""Prompt 1 evidence supplement. Read-only native calculations; no order API."""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal
from collections import Counter
import csv,hashlib,json,statistics
import MetaTrader5 as m

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent

def load(name):return list(csv.DictReader((BASE/name).open(encoding='utf-8-sig')))
def export(path,rows):
    with path.open('w',newline='',encoding='utf-8') as file:
        w=csv.DictWriter(file,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        w.writeheader();w.writerows(rows)
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join('---' for _ in headers)+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])+'\n'
def pct(value):return f'{float(value)*100:.4f}%'

def main():
    manifest=json.loads((BASE/'build_manifest.json').read_text(encoding='utf-8'))
    for name,record in manifest['files'].items():
        installed=Path(record['installed_path']).read_bytes()
        assert hashlib.sha256(installed).hexdigest()==record['sha256'],name
        assert installed==Path(record['workspace_path']).read_bytes(),name
    compiler=(BASE/'ORB_EA.compile.log').read_text(encoding='utf-16')
    assert 'Result: 0 errors, 0 warnings,' in compiler
    assert m.initialize(timeout=10000),m.last_error()
    account=m.account_info();assert account.login==5636781 and account.trade_mode==m.ACCOUNT_TRADE_MODE_DEMO
    assert not m.positions_get() and not m.orders_get()
    impact=[]
    for row in load('STEP2_all_137_trades.csv'):
        symbol=row['symbol'];side=1 if row['side']=='buy' else -1
        kind=m.ORDER_TYPE_BUY if side>0 else m.ORDER_TYPE_SELL
        entry,sl,volume,signal=map(float,(row['entry'],row['SL'],row['lots'],row['signal_closed_M5_bid_close']))
        budget=float(Decimal(row['entry_equity_USD'])*Decimal('.005'))
        def loss(open_price,close_price):
            value=m.order_calc_profit(kind,symbol,volume,open_price,close_price)
            assert value is not None,(symbol,m.last_error())
            return -value
        actual=loss(entry,sl);signal_loss=loss(signal,sl);exit_loss=loss(entry,float(row['exit_fill']))
        assert abs(actual-float(row['native_final_volume_SL_loss_USD']))<1e-9
        realised=-float(row['net_profit_USD'])
        sizing_signal=signal_loss-budget;entry_delta=actual-signal_loss
        original_exit_delta=exit_loss-actual;residual=realised-exit_loss
        assert abs(sizing_signal+entry_delta+original_exit_delta+residual-(realised-budget))<1e-9
        reason=row['exit_reason']
        intended=sl if reason=='Initial SL' else entry if reason=='BE stop' else float(row['TP']) if reason=='TP' else None
        intended_exit_loss=loss(entry,intended) if intended is not None else None
        managed_exit_delta=intended_exit_loss-actual if intended_exit_loss is not None else None
        execution_exit_delta=exit_loss-intended_exit_loss if intended_exit_loss is not None else None
        if intended is not None:
            assert abs(sizing_signal+entry_delta+managed_exit_delta+execution_exit_delta+residual-(realised-budget))<1e-9
        impact.append({**row,'signal_price_definition':'confirming closed M5 Bid close (bars[1].close)',
            'native_loss_from_signal_close_to_original_SL_USD':signal_loss,
            'signal_close_reference_sizing_delta_USD':sizing_signal,
            'entry_signal_close_to_fill_price_adverse':side*(entry-signal),
            'entry_signal_close_to_fill_cash_delta_USD':entry_delta,
            'entry_difference_interpretation':'includes spread and next-bar price movement; exact request-to-fill slippage unavailable',
            'exit_vs_original_SL_cash_delta_USD':original_exit_delta,
            'exit_vs_original_SL_interpretation':'original-SL execution difference' if reason=='Initial SL' else 'includes planned exit/BE/TP outcome; not original-stop slippage',
            'effective_exit_reference_price':intended,
            'planned_exit_management_cash_delta_USD':managed_exit_delta,
            'exit_execution_cash_difference_at_effective_reference_USD':execution_exit_delta,
            'exit_execution_price_adverse':-side*(float(row['exit_fill'])-intended) if intended is not None else None,
            'exact_market_exit_request_price_available':False if intended is None else 'not applicable: SL/TP level known',
            'four_component_original_SL_reconciliation_USD':sizing_signal+entry_delta+original_exit_delta+residual})
    assert len(impact)==137
    export(ROOT/'STEP2_all_137_explicit_signal_reference.csv',impact)
    summary={}
    for symbol in ['EURUSD','GBPUSD','USDJPY','ALL']:
        selected=[x for x in impact if symbol=='ALL' or x['symbol']==symbol]
        ratios=[float(x['native_risk_budget_ratio']) for x in selected]
        summary[symbol]={'trades':len(selected),'mean_ratio':statistics.mean(ratios),'max_ratio':max(ratios),'over_1':sum(q>1 for q in ratios),'over_1_05':sum(q>1.05 for q in ratios)}
    (ROOT/'STEP2_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    base_units=[r for r in load('UNIT_table.csv') if r['symbol'] not in ['ETHUSD','SOLUSD','BTCUSD']]
    crypto=list(csv.DictReader((ROOT/'crypto_units_native.csv').open(encoding='utf-8')))
    boundary=load('UNIT_boundary.csv');units=base_units+crypto+boundary
    assert len(units)==51 and all(x['check']=='PASS' for x in units)
    assert len({(x['symbol'],x['type'],x['entry'],x['SL'],x['budget']) for x in units})==51
    export(ROOT/'UNIT_all_51.csv',units)
    unit_rows=[]
    for row in units:
        allocated=row['result']=='ORB_SIZE_OK'
        unit_rows.append([row['symbol'],row['type'].replace('ORDER_TYPE_',''),f"{abs(float(row['entry'])-float(row['SL'])):.5f}",row['budget'],row['lots'] if allocated else 'BLOCK',row['final_native_loss'] if allocated else '—',pct(row['ratio']) if allocated else '—',row['check']])
    (ROOT/'UNIT_TABLE.md').write_text('''# Prompt 1: sizing unit table

**51 distinct native cases passed: 37 allocations and 14 correct minimum-lot blocks.** This includes the unchanged 32 forex/gold cases, 18 crypto cases (three distances in both directions per symbol), and the USDJPY final-verification step-down boundary. The first 32 and boundary rows reuse completed native tests of the exact unchanged installed build. The 18 crypto rows were executed for this review in a calculation-only MQL5 script using the same ORB_Sizing.mqh helper as the EA. No crypto backtest or order was run.

Admission uses native loss ≤ budget with no tick/cash tolerance. Blocked cases have no allocated volume or ratio; they pass only when the native minimum-lot loss exceeds budget. The boundary case uses its distinct $2.188407 budget to prove the new final-loss check reduces an initial 0.07 candidate to 0.06.

'''+table(['Symbol','Side','SL distance in price','Budget $','Lots','Native loss $','Ratio','Check'],unit_rows)+'''
All fixtures use hypothetical entry/SL prices with actual broker specifications. They do not establish tradability or profitability. Crypto close-only mode does not prevent these read-only profit calculations. [All 51 rows](UNIT_all_51.csv), [new 18 native crypto rows](crypto_units_native.csv), [native harness](ORB_Prompt1_Crypto_Units.mq5), [compiler log](ORB_Prompt1_Crypto_Units.compile.log). The original EA build and all input defaults remain unchanged.
''',encoding='utf-8')
    proof=list(csv.DictReader((ROOT/'SOL_same_stop_multiple_volumes.csv').open(encoding='utf-8')))
    proof_table=table(['SOL volume','Exact linear SL loss $','Native SL loss $','Native estimated $/lot'],[[r['volume'],r['linear_loss_USD'],f"{float(r['native_loss_USD']):.2f}",f"{float(r['native_loss_per_lot_USD']):.2f}"] for r in proof])
    impact_table=table(['Saved run','Trades','Mean native risk / budget','Max','Above 1.00','Above 1.05'],[[s,d['trades'],pct(d['mean_ratio']),pct(d['max_ratio']),d['over_1'],d['over_1_05']] for s,d in summary.items()])
    (ROOT/'README.md').write_text('''# Prompt 1 review — sizing only

The requested fix is already the installed, validated build. This review makes **no production source, input or binary change**. It rechecks the installed/workspace hashes against the completed 0-error/0-warning build and retains the completed three-forex and gold regressions. The new work is additional read-only evidence and unit-table coverage requested by the replacement Prompt 1. It does not execute Prompts 2–4 or start forward trading.

## Root-cause diagnostic at several volumes

SOLUSD BUY 99.94 → SL 99.56, contract 10, same distance for every row. Current native OrderCalcProfit gives:

'''+proof_table+'''
The minimum-lot result implies $3/lot; larger native calculations show $3.80/lot. Scaling $4.965 / $3 floors to 1.65 lots and risks $6.27. The fixed calculation returns 1.30 lots / $4.94. This directly confirms amplification of tiny cash quantization; it does not assume a universal nearest-cent rounding rule. [Raw diagnostic](SOL_same_stop_multiple_volumes.csv), [actual symbol specification](SOL_symbol_specification.json), [original exact source lines and fix](../ROOT_CAUSE.md).

## Step 2: completed forex impact

'''+impact_table+'''
The requested sizing statistic is native original-SL loss at the actual final volume and stored entry fill / that trade's budget. It contains no realised exit loss. There are zero above-budget sizing cases, including zero above 1.05. The only forex volume effect in the new regression is one previously conservative USDJPY trade: 0.06 → 0.07, still within budget, net difference −$0.72. No material forex oversizing was found.

[All 137 rows with explicit signal-close and exit-reference components](STEP2_all_137_explicit_signal_reference.csv). `bars[1].close`, the EA's confirming M5 Bid close, is known and is now explicitly used for a separate fill-versus-signal-close calculation. That difference includes spread and next-bar movement; it is not an independently measured request-to-fill execution cost. The original first-executable-quote comparison remains in the same CSV, matching the saved fill for all 137 trades. Exact submitted request price/millisecond remains unavailable because saved market Orders record Price=0.

For **all 137 trades**, the following signed cash identity is verified:

`(native risk at signal close − budget) + (native risk at fill − native risk at signal close) + (native loss at exit − native risk at original SL) + cash residual = realised loss − budget`.

The exit-versus-original-SL component is genuine original-stop execution difference only for an original-SL exit. TP and BE exits include a planned outcome or stop improvement; the CSV separately identifies that management component and execution difference against the actual TP/BE level. A time/guard market close has no saved requested quote, so exact execution slippage is marked unknown. Labelling all non-SL outcomes as stop slippage would misstate the result. [Original impact interpretation and outlier examples](../STEP2_IMPACT.md).

## Verification retained and extended

* [51-case unit table](UNIT_TABLE.md): 37 allocations all within budget, 14 correct blocks. Multiple distances on all seven symbols; no crypto backtests.
* Completed native forex regressions: EURUSD 47, GBPUSD 49, USDJPY 41; unchanged signals, skip counts and entry/exit timings. Net +50.15 / −27.16 / +61.24. Only the documented USDJPY lot differs. [Full comparison](../REGRESSION.md), [137 old/new rows](../REGRESSION_all_137_trades.csv).
* Completed fixed-0.01 gold regression: all 47 mechanics match, including 21 BE moves, one time exit and two daily guard closes. Fixed-lot P/L remains a regression fingerprint.
* Final margin calculation remains after sizing at the final admitted volume. All 76 input definitions, filters, exits, retry/restart logic and common clock include remain frozen.
* [Build manifest](../build_manifest.json) records the actual installed .ex5 path, 132,550 bytes, UTC timestamp and SHA-256. The compiled production EA is unchanged from the build used for all completed regressions; those runs were reused, not represented as newly repeated during this review.

## Deliverables and limits

[Complete source/install package](../ORB_sizing_fix_package.zip), [changelog](../CHANGELOG.md), [root cause](../ROOT_CAUSE.md), [native compile output](../ORB_EA.compile.log), and [unverified items](../NOT_VERIFIED.md) remain available. Source, include and binary hashes were rechecked for this review. Exact request-to-fill slippage, real terminal-process restarts, future broker-clock transitions and forward trading remain unverified. This task ends after Prompt 1, preserving the user's requirement to review each prompt before the next.
''',encoding='utf-8')
    after={'UTC':datetime.now(timezone.utc).isoformat(),'scope':'replacement Prompt 1 only','production_files_unchanged':True,'EA_SHA256':manifest['files']['ORB_EA.ex5']['sha256'],'EA_bytes':manifest['files']['ORB_EA.ex5']['bytes'],'EA_mtime_UTC':manifest['files']['ORB_EA.ex5']['mtime_UTC'],'EA_compilation':'0 errors, 0 warnings (existing validated build; no source change)','regressions_reused_from_identical_installed_build':True,'new_crypto_unit_rows':18,'total_distinct_unit_cases':51,'unit_allocations':sum(r['result']=='ORB_SIZE_OK' for r in units),'unit_minimum_blocks':sum(r['result']=='ORB_SIZE_MINIMUM' for r in units),'unit_failures':0,'all_137_decompositions_reconciled':True,'exact_request_to_fill_slippage_available':False,'no_crypto_backtests':True,'balance':account.balance,'equity':account.equity,'positions':len(m.positions_get()),'orders':len(m.orders_get()),'prompts_2_3_4_executed_this_review':False}
    assert after['balance']==after['equity']==994.04 and after['positions']==after['orders']==0
    (ROOT/'completion.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
    m.shutdown()
    print(json.dumps(after,indent=2),flush=True)

if __name__=='__main__':main()
