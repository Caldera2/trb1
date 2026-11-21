"""Independent native-report, input, sizing and recorded-tick mechanics audit."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_FLOOR
from pathlib import Path
import csv
import json
import re
import sys
import statistics

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
sys.path.insert(0, str(ROOT.parent))
from analyze_tester import ReportParser, read_text

def stamp(value):
    return datetime.strptime(value, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)

def number(value):
    return Decimal(str(value).replace(" ", "").replace(",", ""))

def export(path, rows, fields=None):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields or (list(rows[0]) if rows else []))
        writer.writeheader()
        writer.writerows(rows)

def load(symbol):
    folder = ROOT/symbol
    parser = ReportParser()
    parser.feed(read_text(folder/f"{symbol}.htm"))
    fields = {}
    for row in parser.rows:
        for i, cell in enumerate(row[:-1]):
            if cell.endswith(":"):
                fields[cell[:-1]] = row[i+1]
    tables = {}
    for section in ("Orders", "Deals"):
        idx = parser.rows.index([section])
        header = parser.rows[idx+1]
        tables[section] = []
        for row in parser.rows[idx+2:]:
            if row == ["Deals"]: break
            if len(row) == len(header) and re.match(r"\d{4}\.\d{2}\.\d{2}", row[0]):
                tables[section].append(dict(zip(header, row)))
        export(folder/(section.lower()+".csv"), tables[section], header)
    return fields, tables

def audit(symbol):
    import MetaTrader5 as m
    import numpy as np
    folder = ROOT/symbol
    fields, tables = load(symbol)
    log = read_text(folder/"agent.log")
    ea_lines = [line.split(f"\tORB_EA ({symbol},M5)\t",1)[1] for line in log.splitlines() if f"\tORB_EA ({symbol},M5)\t" in line]
    (folder/"EA_Journal.txt").write_text("\n".join(ea_lines)+"\n")
    ea = "\n".join(ea_lines)
    actual = dict((k,v.strip()) for k,v in re.findall(r"\b(Inp\w+)=(.*)",log))
    preset = dict(line.split("=",1) for line in read_text(folder/f"basket_{symbol}.set").splitlines() if "=" in line)
    assert len(preset)==76
    for key,value in preset.items():
        try: equal = number(actual[key]) == number(value)
        except Exception: equal = actual.get(key)==value
        assert equal, (key,actual.get(key),value)
    assert fields["Initial Deposit"]==("994.00" if symbol=="XAUUSD" else "993.00") and fields["Symbol"]==symbol
    issues = [line for line in log.splitlines() if re.search(r"failed|retcode=|invalid stops|invalid volume|not enough money|error",line,re.I)]
    ranges = {d:(number(hi),number(lo)) for d,hi,lo in re.findall(r"ORB\|0\|(\d{8}) range high=([\d.]+) low=([\d.]+)",ea)}
    modifications = defaultdict(list)
    pattern = (r"(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+position modified "
               r"\[#(\d+) (buy|sell) [\d.]+ "+symbol+r" ([\d.]+) sl: ([\d.]+) tp: ([\d.]+)\]")
    for t,ticket,side,entry,sl,tp in re.findall(pattern,log):
        modifications[ticket].append({"time":t,"side":side,"entry":entry,"sl":sl,"tp":tp})
    orders = {r["Order"]:r for r in tables["Orders"]}
    trades, active, balance = [], None, Decimal("994" if symbol=="XAUUSD" else "993")
    for deal in tables["Deals"]:
        if deal["Type"]=="balance":
            balance=number(deal["Balance"]);continue
        if deal["Direction"]=="in":
            assert active is None
            active={"entry_deal":deal,"entry_order":orders[deal["Order"]],"equity_before_entry":str(balance)}
        elif deal["Direction"]=="out":
            assert active is not None
            active.update(exit_deal=deal,exit_order=orders[deal["Order"]])
            trades.append(active);active=None
        else: raise AssertionError(deal)
        balance=number(deal["Balance"])
    assert active is None and len(trades)==int(fields["Total Trades"])
    assert m.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe", timeout=10000),m.last_error()
    spec=m.symbol_info(symbol)
    assert spec
    days=m.copy_rates_range(symbol,m.TIMEFRAME_D1,datetime(2026,7,22,tzinfo=timezone.utc),datetime(2026,10,20,23,59,59,tzinfo=timezone.utc))
    assert days is not None
    dates=[datetime.fromtimestamp(int(b["time"]),timezone.utc).strftime("%Y-%m-%d") for b in days]
    (folder/"trading_dates.json").write_text(json.dumps(dates,indent=2))
    records=[]
    risk_anomalies=[]
    for idx,trade in enumerate(trades):
        op,cl,order=trade["entry_deal"],trade["exit_deal"],trade["entry_order"]
        start,end=stamp(op["Time"]),stamp(cl["Time"])
        side=1 if op["Type"]=="buy" else -1
        entry,sl,tp,lots=map(number,[op["Price"],order["S / L"],order["T / P"],op["Volume"]])
        risk=side*(entry-sl)
        assert sl>0 and tp>0 and risk>0, (symbol,op)
        assert side*(tp-entry)==2*risk, ("2R",symbol,op,sl,tp)
        hi,lo=ranges[start.strftime("%Y%m%d")]
        assert sl==(lo if side>0 else hi)
        assert start.strftime("%H:%M:%S")>="08:35:00" and start.hour<12 and start.weekday()<5
        assert end.hour<17 or (end.hour==17 and end.minute==0), ("late exit",op,cl)
        ticks=m.copy_ticks_range(symbol,start,end+timedelta(seconds=1),m.COPY_TICKS_ALL)
        assert ticks is not None and len(ticks),(symbol,m.last_error())
        quotes=ticks["ask"] if side>0 else ticks["bid"]
        mask=(ticks["time"]==int(start.timestamp())) & (np.abs(quotes-float(entry))<spec.trade_tick_size/100)
        indexes=np.flatnonzero(mask)
        assert len(indexes),("entry quote not found",op)
        quote=ticks[int(indexes[0])]
        # USDJPY has USD base/deposit currency. Its hypothetical close-price
        # conversion differs from using today's or the entry quote's tick value.
        conversion=sl if spec.currency_profit=="JPY" else Decimal(1)
        assert spec.currency_profit in ("USD","JPY")
        per_lot=risk*number(spec.trade_contract_size)/conversion
        budget=number(trade["equity_before_entry"])*Decimal("0.005")
        expected=((budget/per_lot)/number(spec.volume_step)).to_integral_value(rounding=ROUND_FLOOR)*number(spec.volume_step)
        api_min_loss=m.order_calc_profit(m.ORDER_TYPE_BUY if side>0 else m.ORDER_TYPE_SELL,symbol,spec.volume_min,float(entry),float(sl))
        assert api_min_loss is not None and api_min_loss<0
        api_per_lot=-number(api_min_loss)/number(spec.volume_min)
        api_expected=((budget/api_per_lot)/number(spec.volume_step)).to_integral_value(rounding=ROUND_FLOOR)*number(spec.volume_step)
        native_full=m.order_calc_profit(m.ORDER_TYPE_BUY if side>0 else m.ORDER_TYPE_SELL,symbol,float(lots),float(entry),float(sl))
        assert native_full is not None and native_full<0
        if symbol=="XAUUSD":assert lots==Decimal("0.01")
        else:assert -number(native_full)<=budget,("native full-volume budget",symbol,op,budget,native_full)
        actual_risk=per_lot*lots
        if symbol!="XAUUSD" and -number(native_full)>budget:
            risk_anomalies.append({"symbol":symbol,"entry_order":op["Order"],"entry_time":op["Time"],"equity_USD":trade["equity_before_entry"],
                "budget_USD":str(budget),"lots":str(lots),"entry":str(entry),"SL":str(sl),"mathematical_SL_risk_USD":str(actual_risk),
                "excess_USD":str(actual_risk-budget),"minimum_lot_API_SL_loss_USD":str(-number(api_min_loss)),"unrounded_formula_lots":str(expected),"API_rounded_loss_lots":str(api_expected)})
        changes=modifications[op["Order"]]
        assert len(changes)<=1
        for change in changes:
            assert number(change["sl"])==entry and number(change["tp"])==tp
        market=ticks["bid"] if side>0 else ticks["ask"]
        progress=side*(market-float(entry))
        qualifies=np.flatnonzero(progress+spec.trade_tick_size*1e-7>=float(risk))
        first=ticks[int(qualifies[0])] if len(qualifies) else None
        first_time=datetime.fromtimestamp(int(first["time_msc"])/1000,timezone.utc) if first is not None else None
        if changes:
            assert first_time is not None and first_time.replace(microsecond=0)==stamp(changes[0]["time"]),("BE timing",symbol,op,first_time,changes)
        else:
            assert first_time is None,("missing BE",symbol,op,first_time,cl)
        bar=start.replace(minute=start.minute//5*5,second=0)
        bars=m.copy_rates_range(symbol,m.TIMEFRAME_M5,bar-timedelta(minutes=10),bar-timedelta(seconds=1))
        assert bars is not None and len(bars)==2
        prev,ref=number(float(bars[0]["close"])),number(float(bars[1]["close"]))
        buffer=number(spec.point)*10
        assert (ref>hi+buffer and prev<=hi+buffer) if side>0 else (ref<lo-buffer and prev>=lo-buffer)
        if cl["Comment"]=="ORB|TIMEEXIT":
            target=start.replace(hour=17,minute=0,second=0)
            q=m.copy_ticks_range(symbol,target,target+timedelta(minutes=1),m.COPY_TICKS_ALL)
            assert q is not None and len(q)
            first_exit=datetime.fromtimestamp(int(q[0]["time_msc"])/1000,timezone.utc)
            assert first_exit.replace(microsecond=0)==end
            assert abs(float(q[0]["bid"] if side>0 else q[0]["ask"])-float(cl["Price"]))<spec.trade_tick_size/100
        reason=("TP" if cl["Comment"].startswith("tp ") else ("BE stop" if cl["Comment"].startswith("sl ") and changes else ("Initial SL" if cl["Comment"].startswith("sl ") else cl["Comment"])))
        fees=sum(number(d[k]) for d in (op,cl) for k in ("Commission","Swap"))
        net=number(cl["Profit"])+fees
        unit=number(spec.point) if symbol in ("BTCUSD","ETHUSD","SOLUSD") else (Decimal("0.01") if symbol=="USDJPY" else Decimal("0.0001"))
        records.append({"symbol":symbol,"date":start.strftime("%Y-%m-%d"),"entry_time":op["Time"],"entry_order":op["Order"],"side":op["Type"],
            "entry":float(entry),"SL":float(sl),"TP":float(tp),"lots":float(lots),"SL_distance":float(risk/unit),"distance_unit":"points" if symbol.endswith("USD") and len(symbol)==6 and symbol[:3] in ("BTC","ETH","SOL") else "pips",
            "entry_equity_USD":float(number(trade["equity_before_entry"])),"intended_budget_USD":float(budget),"actual_initial_SL_risk_USD":float(actual_risk),"native_initial_SL_loss_USD":float(-native_full),"native_risk_budget_ratio":float(-number(native_full)/budget),
            "conversion_JPY_per_USD":float(conversion) if symbol=="USDJPY" else None,"API_minimum_lot_SL_loss_USD":float(-api_min_loss),"unrounded_formula_lots":float(expected),"API_rounded_loss_lots":float(api_expected),"entry_bid":float(quote["bid"]),"entry_ask":float(quote["ask"]),
            "exit_time":cl["Time"],"exit_order":cl["Order"],"exit_fill":float(number(cl["Price"])),"exit_reason":reason,"net_profit_USD":float(net),
            "BE_time":changes[0]["time"] if changes else None,"BE_change_count":len(changes),"audited_ticks":len(ticks),"first_1R_time":first_time.isoformat() if first_time else None})
        if (idx+1)%10==0:print(symbol,"audited",idx+1,"trades",flush=True)
    m.shutdown()
    sessions=Counter(t["entry_deal"]["Comment"] for t in trades)
    assert not sessions or max(sessions.values())==1
    assert sum(len(v) for v in modifications.values())==ea.count("SL improved to")
    blocks=Counter(re.findall(r"BLOCK ([^\r\n]+)",ea))
    counts={"EMA":sum(v for k,v in blocks.items() if "EMA" in k),"spread":sum(v for k,v in blocks.items() if k.startswith("spread")),
            "minimum_lot":sum(v for k,v in blocks.items() if "below broker minimum" in k),"weekday":blocks["session weekday"]}
    counts["other_filter"]=sum(blocks.values())-sum(counts.values())
    missing=[l for l in ea.splitlines() if "M1 coverage" in l]
    spreads=[float(v) for v in re.findall(r"(?:PASS|BLOCK) spread points actual=([\d.]+)",ea)]
    widths=[float(hi-lo) for hi,lo in ranges.values()]
    sample=records[:10]
    # Include time exits and a BE example when present, without exceeding ten distinct trades.
    for r in [x for x in records if x["exit_reason"]=="ORB|TIMEEXIT"][:2]:
        if r not in sample:
            if len(sample)>=10:sample.pop()
            sample.append(r)
    export(folder/"trade_audit.csv",records,list(records[0]) if records else ["symbol","entry_time","exit_time","actual_initial_SL_risk_USD"])
    export(folder/"sample_trades.csv",sample,list(records[0]) if records else ["symbol","entry_time","exit_time"])
    (folder/"trades.json").write_text(json.dumps(trades,indent=2))
    summary={"symbol":symbol,"report_fields":fields,"trading_days":len(dates),"eligible_weekdays":sum(datetime.strptime(d,"%Y-%m-%d").weekday()<5 for d in dates),
        "trades":len(trades),"completed_ranges":len(ranges),"ranges":{d:[float(hi),float(lo)] for d,(hi,lo) in ranges.items()},"block_counts":counts,"block_details":dict(blocks),"incomplete_ranges":missing,
        "BE_changes":sum(r["BE_change_count"] for r in records),"wins":sum(r["net_profit_USD"]>0 for r in records),"losses":sum(r["net_profit_USD"]<0 for r in records),"zero_net":sum(r["net_profit_USD"]==0 for r in records),
        "BE_stop_exits":sum(r["exit_reason"]=="BE stop" for r in records),"time_exits":sum(r["exit_reason"]=="ORB|TIMEEXIT" for r in records),"daily_guard_closes":sum(r["exit_reason"]=="ORB|DAILYLOSS" for r in records),
        "lot_distribution":dict(Counter(t["entry_deal"]["Volume"] for t in trades)),"all_76_inputs_match":True,"execution_issues":issues,
        "median_range_price":statistics.median(widths) if widths else None,"spread_cap_price":40*spec.point,
        "spread_cap_percent_of_median_range":40*spec.point/statistics.median(widths)*100 if widths else None,
        "checked_spread_points": {"count":len(spreads),"min":min(spreads) if spreads else None,"median":statistics.median(spreads) if spreads else None,"max":max(spreads) if spreads else None},
        "risk_anomalies":risk_anomalies,"audited_position_ticks":sum(r["audited_ticks"] for r in records),"sample_trades":sample,"mechanics_status":"PASS" if records and not issues and not risk_anomalies else ("NOT EXERCISED" if not records else "FAIL")}
    (folder/"audit_results.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:summary[k] for k in ("symbol","trades","block_counts","BE_changes","time_exits","execution_issues","mechanics_status")},indent=2),flush=True)
    if issues:raise RuntimeError("Execution issue found: preserve evidence and stop; no code fixes authorized")
    if risk_anomalies:raise RuntimeError("Initial SL risk exceeds budget: stop and investigate evidence; do not change production code")

if __name__=="__main__":audit(sys.argv[1])
