"""Read-only current margin estimates and historical-range sizing illustrations."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from decimal import Decimal,ROUND_FLOOR
import json
import re
import statistics
import MetaTrader5 as m

ROOT=Path(__file__).resolve().parent
assert m.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe",timeout=10000),m.last_error()
examples={}
for symbol in ["EURUSD","GBPUSD","USDJPY","BTCUSD","ETHUSD","SOLUSD"]:
    folder=ROOT/symbol
    spec=m.symbol_info(symbol)
    summary=json.loads((folder/"audit_results.json").read_text())
    log=(folder/"EA_Journal.txt").read_text()
    matches=list(re.finditer(r"(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+ORB.*?(?:PASS|BLOCK) spread points actual=([\d.]+)",log))
    # Use a candidate with range width nearest the actual median, never a selected profitable trade.
    candidates=[x for x in matches if x[1][:10].replace(".","") in summary.get("ranges",{})]
    chosen=min(candidates,key=lambda x:abs((summary["ranges"][x[1][:10].replace(".","")][0]-summary["ranges"][x[1][:10].replace(".","")][1])-summary["median_range_price"])) if candidates else None
    result={"symbol":symbol,"calculation_mode":spec.trade_calc_mode,"current_trade_mode":spec.trade_mode,
        "current_bid":spec.bid,"current_ask":spec.ask,"current_spread_points":(spec.ask-spec.bid)/spec.point,
        "margin_per_minimum_lot_buy_USD_current":m.order_calc_margin(m.ORDER_TYPE_BUY,symbol,spec.volume_min,spec.ask),
        "margin_per_minimum_lot_sell_USD_current":m.order_calc_margin(m.ORDER_TYPE_SELL,symbol,spec.volume_min,spec.bid),
        "margin_snapshot_UTC":datetime.now(timezone.utc).isoformat(),"current_minimum_buy_notional_USD":spec.volume_min*spec.trade_contract_size*spec.ask if spec.currency_profit=="USD" else spec.volume_min*spec.trade_contract_size,
        "margin_note":"Read-only estimates in current account environment, not historical margin replay. Headline account leverage is 1:1000; crypto calculation mode 5 ignores headline leverage and can have separate symbol margin rates."}
    result['margin_percent_of_minimum_buy_notional']=100*result['margin_per_minimum_lot_buy_USD_current']/result['current_minimum_buy_notional_USD'] if result['margin_per_minimum_lot_buy_USD_current'] is not None and result['current_minimum_buy_notional_USD'] else None
    if chosen:
        start=datetime.strptime(chosen[1],"%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)
        hi,lo=summary["ranges"][start.strftime("%Y%m%d")]
        ticks=m.copy_ticks_range(symbol,start,start+timedelta(seconds=1),m.COPY_TICKS_ALL)
        assert ticks is not None and len(ticks)
        points=(ticks["ask"]-ticks["bid"])/spec.point
        index=min(range(len(ticks)),key=lambda i:abs(points[i]-float(chosen[2])))
        tick=ticks[index]
        bar=start.replace(minute=start.minute//5*5,second=0)
        b=m.copy_rates_range(symbol,m.TIMEFRAME_M5,bar-timedelta(minutes=5),bar-timedelta(seconds=1))
        assert b is not None and len(b)==1
        side=1 if b[0]["close"]>hi+10*spec.point else -1
        assert side==1 or b[0]["close"]<lo-10*spec.point
        entry=float(tick["ask"] if side>0 else tick["bid"]);sl=lo if side>0 else hi
        price_risk=abs(Decimal(str(entry))-Decimal(str(sl)))
        conversion=Decimal(str(sl)) if spec.currency_profit=="JPY" else Decimal(1)
        minimum_loss=price_risk*Decimal(str(spec.trade_contract_size))*Decimal(str(spec.volume_min))/conversion
        api_min_profit=m.order_calc_profit(m.ORDER_TYPE_BUY if side>0 else m.ORDER_TYPE_SELL,symbol,spec.volume_min,entry,sl)
        assert api_min_profit is not None and api_min_profit<0
        sizing_minimum_loss=-Decimal(str(api_min_profit))
        budget=Decimal("4.965")
        raw=budget/(sizing_minimum_loss/Decimal(str(spec.volume_min)))
        rounded=(raw/Decimal(str(spec.volume_step))).to_integral_value(rounding=ROUND_FLOOR)*Decimal(str(spec.volume_step))
        blocked=rounded<Decimal(str(spec.volume_min))
        result["historical_range_example"]={"candidate_broker_time":chosen[1],"selection":"Recorded crossing with range width nearest median; calculation illustration only; all entry filters were not bypassed in the test.",
            "range_high":hi,"range_low":lo,"range_width":hi-lo,"side":"buy" if side>0 else "sell","entry":entry,"SL":sl,"TP_2R":entry+side*float(price_risk)*2,
            "entry_tick_bid":float(tick["bid"]),"entry_tick_ask":float(tick["ask"]),"spread_points":float(points[index]),"spread_passes_40_points":bool(points[index]<=40+1e-7),
            "equity_for_example_USD":993,"risk_budget_USD":float(budget),"minimum_lot_SL_loss_USD":float(sizing_minimum_loss),"unrounded_mathematical_minimum_lot_SL_loss_USD":float(minimum_loss),"raw_lots":float(raw),"rounded_lots":float(rounded),
            "below_minimum_block":blocked,"resulting_trade_lots_if_sizing_only":0 if blocked else float(rounded),"actual_SL_risk_if_sizing_only_USD":0 if blocked else float(rounded/Decimal(str(spec.volume_min))*minimum_loss),
            "margin_for_rounded_lots_USD_current_environment":None if blocked else m.order_calc_margin(m.ORDER_TYPE_BUY if side>0 else m.ORDER_TYPE_SELL,symbol,float(rounded),entry),
            "note":"USDJPY uses hypothetical SL close-price conversion to USD; current tick value is not substituted for historical conversion. Example equity fixed at $993, independently of actual entry equity in standalone tests. Sizing uses the native API minimum-volume cash estimate; mathematical initial SL risk is reported separately. The native cash estimate is rounded to account currency cents."}
    reference_path=folder/'ranges/reference.json'
    if not chosen and reference_path.exists():
        refs=[x for x in json.loads(reference_path.read_text()) if x['zone']=='ORB_SERVER' and x['date']>='2026-07-22' and not x['missing_M1_minutes'] and x['M1']['high']>x['M1']['low']>0]
        if refs:
            median=statistics.median(x['M1']['high']-x['M1']['low'] for x in refs)
            ref=min(refs,key=lambda x:abs(x['M1']['high']-x['M1']['low']-median))
            hi,lo=ref['M1']['high'],ref['M1']['low']
            # This is an illustrative price, never an alleged historical executable Ask.
            entry=round(hi+10*spec.point,spec.digits)
            api=m.order_calc_profit(m.ORDER_TYPE_BUY,symbol,spec.volume_min,entry,lo)
            assert api is not None and api<0,(symbol,m.last_error())
            budget=Decimal('4.965');minimum=-Decimal(str(api))
            raw=budget/minimum*Decimal(str(spec.volume_min))
            rounded=(raw/Decimal(str(spec.volume_step))).to_integral_value(rounding=ROUND_FLOOR)*Decimal(str(spec.volume_step))
            result['reference_median_range_price']=median
            result['spread_cap_percent_of_reference_median_range']=100*40*spec.point/median
            result['bar_only_hypothetical_example']={'date':ref['date'],'range_high':hi,'range_low':lo,'entry':entry,'SL':lo,'TP_2R':round(entry+2*(entry-lo),spec.digits),
                'minimum_lot_SL_loss_USD':float(minimum),'raw_lots':float(raw),'rounded_lots':float(rounded),'below_minimum_block':rounded<Decimal(str(spec.volume_min)),
                'selection':'Complete test-period reference range nearest median width. Hypothetical buy at range high plus the unchanged point buffer; not an actual signal, fill or executable Ask. No historical spread/EMA/permission/margin admission is inferred.'}
    examples[symbol]=result
    (folder/"sizing_margin_example.json").write_text(json.dumps(result,indent=2))
    print(symbol,"margin/min lot:",result["margin_per_minimum_lot_buy_USD_current"],"example:",result.get("historical_range_example",{}).get("rounded_lots"),flush=True)
account=m.account_info()
(ROOT/"account_after.json").write_text(json.dumps({"login":account.login,"server":account.server,"balance":account.balance,"equity":account.equity,"positions":len(m.positions_get() or []),"orders":len(m.orders_get() or [])},indent=2))
m.shutdown()
(ROOT/"sizing_margin_examples.json").write_text(json.dumps(examples,indent=2))
