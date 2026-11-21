"""Recheck saved final volumes with the native calculation API; no trading."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from decimal import Decimal
import csv,json,statistics
import MetaTrader5 as m

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'basket_run'
def dt(s):return datetime.strptime(s,'%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc)
def export(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)

def main():
    assert m.initialize(timeout=10000),m.last_error()
    rows=[]
    for symbol in ['EURUSD','GBPUSD','USDJPY']:
        for saved in csv.DictReader((BASE/symbol/'trade_audit.csv').open(encoding='utf-8')):
            side=saved['side'];kind=m.ORDER_TYPE_BUY if side=='buy' else m.ORDER_TYPE_SELL
            entry,sl,volume=map(float,(saved['entry'],saved['SL'],saved['lots']))
            budget=float(Decimal(saved['entry_equity_USD'])*Decimal('.005'))
            native=m.order_calc_profit(kind,symbol,volume,entry,sl)
            assert native is not None and native<0,(symbol,saved,m.last_error())
            loss=-native
            # Chart-bar closes are Bid prices and are not executable buy prices.
            start=dt(saved['entry_time']).replace(second=0)
            start=start.replace(minute=start.minute//5*5)
            rates=m.copy_rates_range(symbol,m.TIMEFRAME_M5,start-timedelta(minutes=5),start-timedelta(seconds=1))
            ticks=m.copy_ticks_range(symbol,start,start+timedelta(seconds=5),m.COPY_TICKS_ALL)
            assert rates is not None and len(rates)==1 and ticks is not None and len(ticks)>0
            first=ticks[0];quote=float(first['ask' if side=='buy' else 'bid'])
            first_time=datetime.fromtimestamp(int(first['time']),timezone.utc)
            proxy=m.order_calc_profit(kind,symbol,volume,quote,sl)
            assert proxy is not None
            fill_vs_signal_loss=loss-(-proxy)
            exact_first_quote_known=first_time==dt(saved['entry_time'])
            exit_price=float(saved['exit_fill']); realised=-float(saved['net_profit_USD'])
            exit_initial=saved['exit_reason']=='Initial SL'
            # For an original-SL close, difference in native cash P/L includes
            # exit-price conversion on JPY and final cent quantization.
            native_exit=m.order_calc_profit(kind,symbol,volume,entry,exit_price)
            assert native_exit is not None
            cash_exit_delta=(-native_exit)-loss if exit_initial else None
            row={**saved,'budget_exact_USD':budget,'native_final_volume_SL_loss_USD':loss,
                 'native_risk_budget_ratio':loss/budget,'sizing_delta_actual_fill_risk_minus_budget_USD':loss-budget,
                 'signal_closed_M5_bid_close':float(rates[0]['close']),
                 'first_signal_bar_executable_quote':quote,'first_signal_bar_quote_time_msc':int(first['time_msc']),
                 'first_signal_quote_same_second_as_entry':exact_first_quote_known,
                 'fill_minus_signal_quote_price':(entry-quote)*(1 if side=='buy' else -1),
                 'entry_reference_cash_delta_USD':fill_vs_signal_loss,
                 'entry_slippage_status':'first signal-bar quote proxy; submitted request price absent (market Orders Price=0)',
                 'sizing_at_signal_quote_minus_budget_USD':(-proxy)-budget,
                 'original_SL_exit_slippage_price_adverse':((sl-exit_price) if side=='buy' else (exit_price-sl)) if exit_initial else None,
                 'original_SL_exit_cash_delta_including_conversion_rounding_USD':cash_exit_delta,
                 'native_exit_cash_loss_USD':-native_exit,
                 'realised_minus_native_exit_residual_USD':realised-(-native_exit),
                 'realised_loss_minus_budget_USD':realised-budget,
                 'initial_SL_decomposition_applicable':exit_initial}
            if exit_initial:
                reconstructed=row['sizing_at_signal_quote_minus_budget_USD']+fill_vs_signal_loss+cash_exit_delta+row['realised_minus_native_exit_residual_USD']
                assert abs(reconstructed-(realised-budget))<1e-9
            rows.append(row)
    m.shutdown()
    assert len(rows)==137
    export(ROOT/'STEP2_all_137_trades.csv',rows)
    summary={}
    for symbol in ['EURUSD','GBPUSD','USDJPY','ALL']:
        a=[r for r in rows if symbol=='ALL' or r['symbol']==symbol]
        ratios=[r['native_risk_budget_ratio'] for r in a]
        summary[symbol]={'trades':len(a),'mean_ratio':statistics.mean(ratios),'max_ratio':max(ratios),'over_1':sum(x>1 for x in ratios),'over_1_05':sum(x>1.05 for x in ratios),'mean_SL_loss_USD':statistics.mean(r['native_final_volume_SL_loss_USD'] for r in a),'entry_quote_proxy_nonzero':sum(abs(r['entry_reference_cash_delta_USD'])>1e-9 for r in a)}
    (ROOT/'STEP2_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
