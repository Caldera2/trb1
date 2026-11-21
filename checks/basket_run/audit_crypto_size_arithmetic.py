"""Read-only sizing consistency audit; no backtest, filters changed or orders sent."""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal,ROUND_FLOOR
import json
import MetaTrader5 as m

ROOT=Path(__file__).resolve().parent
assert m.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe',timeout=10000),m.last_error()
rows=[]
for symbol in ('BTCUSD','ETHUSD','SOLUSD'):
    path=ROOT/symbol/'audit_results.json'
    if not path.exists():continue
    audit=json.loads(path.read_text())
    if audit.get('excluded'):continue
    spec=m.symbol_info(symbol)
    for date,(high,low) in audit['ranges'].items():
        if datetime.strptime(date,'%Y%m%d').weekday()>=5:continue
        hi,lo=Decimal(str(high)),Decimal(str(low))
        for side in (1,-1):
            entry=hi+10*Decimal(str(spec.point)) if side>0 else lo-10*Decimal(str(spec.point))
            sl=lo if side>0 else hi
            kind=m.ORDER_TYPE_BUY if side>0 else m.ORDER_TYPE_SELL
            loss=m.order_calc_profit(kind,symbol,spec.volume_min,float(entry),float(sl))
            assert loss is not None,(symbol,m.last_error())
            if loss>=0:continue
            budget=Decimal('4.965')
            raw=budget/(-Decimal(str(loss))/Decimal(str(spec.volume_min)))
            lots=(min(raw,Decimal(str(spec.volume_max)))/Decimal(str(spec.volume_step))).to_integral_value(rounding=ROUND_FLOOR)*Decimal(str(spec.volume_step))
            if lots<Decimal(str(spec.volume_min)):continue
            whole=m.order_calc_profit(kind,symbol,float(lots),float(entry),float(sl))
            margin=m.order_calc_margin(kind,symbol,float(lots),float(entry))
            assert whole is not None and margin is not None,(symbol,m.last_error())
            mathematical=abs(entry-sl)*lots*Decimal(str(spec.trade_contract_size))
            rows.append({'symbol':symbol,'range_date':date,'side':'buy' if side>0 else 'sell','high':high,'low':low,'hypothetical_entry':float(entry),'SL':float(sl),
                'equity_USD':993,'risk_percent':.5,'budget_USD':float(budget),'minimum_lot':spec.volume_min,'API_minimum_lot_SL_loss_USD':-loss,'raw_lots':float(raw),'rounded_lots':float(lots),
                'API_full_volume_SL_loss_USD':-whole,'mathematical_full_volume_SL_loss_USD':float(mathematical),'cash_excess_over_budget_USD':-whole-float(budget),
                'cash_exceeds_budget_beyond_half_cent':-whole>float(budget)+.00500001,'current_environment_margin_USD':margin,'margin_fits_993_USD':margin<=993})
m.shutdown()
failures=[r for r in rows if r['cash_exceeds_budget_beyond_half_cent'] and r['margin_fits_993_USD']]
result={'captured_UTC':datetime.now(timezone.utc).isoformat(),'read_only_no_orders_or_input_changes':True,
    'method':'All complete weekday ranges in completed crypto native runs, both buy at range high + default 10-point buffer and sell at low - buffer. Fixed illustration equity $993 and 0.5% risk. Scale the native minimum-lot loss exactly as CalculateOrder does, floor lots, then independently ask native OrderCalcProfit for the whole volume. These are hypothetical prices, not observed executable entries/signals; historical spread and current CLOSEONLY still block actual entry.',
    'cases':len(rows),'over_budget_cash_cases_with_current_margin_fit':len(failures),'first_failure':failures[0] if failures else None,'rows':rows}
(ROOT/'crypto_sizing_arithmetic_audit.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
