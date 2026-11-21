"""Replay saved fixed single-symbol trades against recorded quotes; never submit orders."""
from collections import defaultdict, Counter
from datetime import datetime,timedelta,timezone
from pathlib import Path
import csv
import json
import itertools
import numpy as np
import pandas as pd
from audit_symbol import stamp, export, number

ROOT=Path(__file__).resolve().parent
SYMBOLS=["EURUSD","GBPUSD","USDJPY","BTCUSD","ETHUSD","SOLUSD"]
CRYPTO={"BTCUSD","ETHUSD","SOLUSD"}

def main():
    import MetaTrader5 as m
    assert m.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe",timeout=10000),m.last_error()
    records=[]
    for symbol in SYMBOLS:
        with (ROOT/symbol/"trade_audit.csv").open() as file:
            for row in csv.DictReader(file):
                for k in ("entry","SL","TP","lots","exit_fill","actual_initial_SL_risk_USD","net_profit_USD"):
                    row[k]=float(row[k])
                records.append(row)
    all_times=[];all_changes=[];assumptions=[];replay_trades=[]
    for i,r in enumerate(records):
        symbol=r["symbol"]
        spec=m.symbol_info(symbol)
        start,end=stamp(r["entry_time"]),stamp(r["exit_time"])
        ticks=m.copy_ticks_range(symbol,start,end+timedelta(seconds=1),m.COPY_TICKS_ALL)
        assert ticks is not None and len(ticks)
        side=1 if r["side"]=="buy" else -1
        entryquote=ticks["ask"] if side>0 else ticks["bid"]
        valid=(ticks["time"]==int(start.timestamp())) & (abs(entryquote-r["entry"])<spec.trade_tick_size/100)
        en=int(np.flatnonzero(valid)[0])
        # Native HTML timestamps have second resolution. Match the first executable
        # quote in the recorded exit second; record any fallback rather than hide it.
        market=ticks["bid"] if side>0 else ticks["ask"]
        valid_exit=(ticks["time"]==int(end.timestamp())) & (abs(market-r["exit_fill"])<spec.trade_tick_size/100)
        matches=np.flatnonzero(valid_exit)
        if len(matches):ex=int(matches[0])
        else:
            candidates=np.flatnonzero(ticks["time"]>=int(end.timestamp()))
            assert len(candidates)
            ex=int(candidates[0])
            assumptions.append({"symbol":symbol,"order":r["entry_order"],"exit_time":r["exit_time"],"reason":"No exact fill quote in exit second; first tick in reported exit second used (e.g. limit fill)."})
        assert ex>=en
        entry_ms=int(ticks["time_msc"][en]);exit_ms=int(ticks["time_msc"][ex])
        raw=side*(market[en:ex]-r["entry"])*spec.trade_contract_size*r["lots"]
        if spec.currency_profit=="JPY":raw=raw/market[en:ex]
        else:assert spec.currency_profit=="USD"
        trades=json.loads((ROOT/symbol/"trades.json").read_text())
        opening=next(t["entry_deal"] for t in trades if t["entry_deal"]["Order"]==r["entry_order"])
        opening_fee=float(number(opening["Commission"])+number(opening["Swap"]))
        contribution=raw+opening_fee
        time_values=np.r_[ticks["time_msc"][en:ex],exit_ms]
        values=np.r_[contribution,r["net_profit_USD"]]
        changes=np.diff(np.r_[0.0,values])
        nonzero=changes!=0
        all_times.append(time_values[nonzero]);all_changes.append(changes[nonzero])
        r.update(entry_msc=entry_ms,exit_msc=exit_ms,position_key=symbol+":"+r["entry_order"])
        replay_trades.append(r)
        if (i+1)%25==0:print("Quote replay prepared",i+1,"trades",flush=True)
    m.shutdown()
    if all_times:
        times=np.concatenate(all_times);changes=np.concatenate(all_changes)
        order=np.argsort(times,kind="stable");times=times[order];changes=changes[order]
        unique,idx=np.unique(times,return_index=True)
        changes=np.add.reduceat(changes,idx)
        start_ms=int(datetime(2026,7,22,tzinfo=timezone.utc).timestamp()*1000)
        end_ms=int(datetime(2026,10,21,tzinfo=timezone.utc).timestamp()*1000)-1
        times=np.r_[start_ms,unique,end_ms]
        equity=np.r_[993.0,993.0+np.cumsum(changes),993.0+sum(r["net_profit_USD"] for r in records)]
    else:times=np.array([int(datetime(2026,7,22,tzinfo=timezone.utc).timestamp()*1000)]);equity=np.array([993.0])
    peak=np.maximum.accumulate(equity)
    dd=peak-equity;ddpct=100*dd/peak
    maxidx=int(np.argmax(dd));pctidx=int(np.argmax(ddpct))
    date_index=pd.to_datetime(times,unit="ms",utc=True).tz_localize(None)
    series=pd.Series(equity,index=date_index)
    # Persist the dense event series compactly, and a readable one-minute curve.
    np.savez_compressed(ROOT/"combined_equity_tick_events.npz",time_msc=times,equity=equity)
    minute=series.resample("1min").last().ffill()
    minute.to_csv(ROOT/"combined_equity_minute.csv",index_label="broker_time",header=["reconstructed_equity_USD"],float_format="%.6f")
    cash_days=defaultdict(float)
    for r in records:cash_days[stamp(r["exit_time"]).strftime("%Y-%m-%d")]+=r["net_profit_USD"]
    days=[];base=993.0
    for day,grp in series.groupby(series.index.date):
        daystr=day.isoformat()
        realized=cash_days[daystr]
        low=min(base,float(grp.min()))
        days.append({"broker_date":daystr,"baseline_USD":base,"minimum_reconstructed_equity_USD":low,"realized_net_USD":realized,
            "intraday_loss_from_baseline_USD":base-low,"intraday_loss_pct":100*(base-low)/base,"breached_2pct_daily_limit":low<=base*.98})
        base+=realized
    export(ROOT/"combined_daily.csv",days)
    events=[]
    for r in replay_trades:
        events += [(r["entry_msc"],1,r),(r["exit_msc"],0,r)]
    events.sort(key=lambda x:(x[0],x[1],x[2]["symbol"]))
    active={};riskrows=[];overlap=defaultdict(set);cross=set();crypto_all=set();crypto_pairs=defaultdict(set)
    usd_aligned=defaultdict(set);usd_mixed=set();usd_three=defaultdict(set);peak_usd_notional={"absolute_USD_leg_notional":0.0}
    peak_risk={"initial_SL_risk_USD":0.0};caps={str(cap):[] for cap in (.5,1.0,1.5,2.0)}
    for tm,kind,r in events:
        eq=float(equity[max(0,int(np.searchsorted(times,tm,side="right"))-1)])
        before=sum(x["actual_initial_SL_risk_USD"] for x in active.values())
        if kind:
            remaining=sum(x["actual_initial_SL_risk_USD"] for x in active.values() if not x["BE_time"] or int(stamp(x["BE_time"]).timestamp()*1000)>tm)
            for cap in caps:
                if remaining+r["actual_initial_SL_risk_USD"]>eq*float(cap)/100+1e-9:
                    caps[cap].append({"symbol":r["symbol"],"entry_time":r["entry_time"],"existing_remaining_risk_USD":remaining,"new_initial_risk_USD":r["actual_initial_SL_risk_USD"],"equity_USD":eq})
            active[r["position_key"]]=r
        else:active.pop(r["position_key"])
        total=sum(x["actual_initial_SL_risk_USD"] for x in active.values())
        t=datetime.fromtimestamp(tm/1000,timezone.utc).replace(tzinfo=None).isoformat(sep=" ",timespec="milliseconds")
        forex=[x for x in active.values() if x["symbol"] not in CRYPTO]
        def usd_direction(x):return (1 if x["side"]=="buy" else -1)*(1 if x["symbol"]=="USDJPY" else -1)
        usd_long=sorted(x["symbol"] for x in forex if usd_direction(x)>0)
        usd_short=sorted(x["symbol"] for x in forex if usd_direction(x)<0)
        usd_leg=sum(usd_direction(x)*100000*x["lots"]*(1 if x["symbol"]=="USDJPY" else x["entry"]) for x in forex)
        riskrows.append({"broker_time":t,"event":"entry" if kind else "exit","symbol":r["symbol"],"open_symbols":",".join(sorted(x["symbol"] for x in active.values())),"open_positions":len(active),"initial_SL_risk_USD":total,"risk_pct_of_993":100*total/993,
            "forex_long_USD_symbols":",".join(usd_long),"forex_short_USD_symbols":",".join(usd_short),"net_USD_leg_notional_at_entry_prices":usd_leg})
        if abs(usd_leg)>peak_usd_notional["absolute_USD_leg_notional"]:peak_usd_notional={"absolute_USD_leg_notional":abs(usd_leg),"signed_USD_leg_notional":usd_leg,"broker_time":t,"long_USD":usd_long,"short_USD":usd_short}
        if total>peak_risk["initial_SL_risk_USD"]:peak_risk={**riskrows[-1],"positions":[{k:x[k] for k in ("symbol","side","entry_time","lots","actual_initial_SL_risk_USD")} for x in active.values()]}
        date=t[:10]
        if len(usd_long)>=2:usd_aligned["long USD"].add(date)
        if len(usd_short)>=2:usd_aligned["short USD"].add(date)
        if usd_long and usd_short:usd_mixed.add(date)
        if len(forex)==3 and (not usd_long or not usd_short):usd_three["long USD" if usd_long else "short USD"].add(date)
        if len(active)>=2:
            overlap[date].add(tuple(sorted(x["symbol"] for x in active.values())))
            held={x["symbol"]:x for x in active.values()}
            if set(held)&CRYPTO and set(held)-CRYPTO:cross.add(date)
            for a,b in itertools.combinations(sorted(set(held)&CRYPTO),2):
                if held[a]["side"]==held[b]["side"]:crypto_pairs[a+"/"+b].add(date)
            if CRYPTO<=set(held) and len({held[s]["side"] for s in CRYPTO})==1:crypto_all.add(date)
    export(ROOT/"combined_risk_events.csv",riskrows,["broker_time","event","symbol","open_symbols","open_positions","initial_SL_risk_USD","risk_pct_of_993","forex_long_USD_symbols","forex_short_USD_symbols","net_USD_leg_notional_at_entry_prices"])
    same_day_crypto=defaultdict(dict)
    for r in records:
        if r["symbol"] in CRYPTO:same_day_crypto[r["date"]][r["symbol"]]=r["side"]
    exclusions=[s for s in SYMBOLS if json.loads((ROOT/s/'audit_results.json').read_text()).get('excluded')]
    summary={"method":"Available fixed single-symbol trades/volumes replayed on shared USD equity with recorded bid/ask quotes; no portfolio re-sizing or guard re-execution. Historical times are broker wall-clock labels.",
        "completed_symbols":[s for s in SYMBOLS if s not in exclusions],"excluded_symbols":exclusions,"exclusion_note":"Excluded symbols have unknown exposure/returns, not measured zero returns. This replay does not validate the full six-symbol portfolio.",
        "trades":len(records),"quote_equity_events":len(times),"initial_equity_USD":993,"final_reconstructed_equity_USD":float(equity[-1]),"net_reconstructed_profit_USD":float(equity[-1]-993),
        "max_equity_drawdown_USD":float(dd[maxidx]),"drawdown_pct_at_max_dollar_drawdown":float(ddpct[maxidx]),"max_equity_drawdown_pct":float(ddpct[pctidx]),"max_drawdown_trough_broker_time":str(date_index[maxidx]),
        "peak_initial_SL_risk":peak_risk,"days_with_concurrent_symbols":{day:[list(group) for group in sorted(groups)] for day,groups in sorted(overlap.items())},
        "forex_crypto_overlap_dates":sorted(cross),"all_three_crypto_same_direction_concurrent_dates":sorted(crypto_all),"crypto_same_direction_concurrent_pairs":{k:sorted(v) for k,v in crypto_pairs.items()},
        "crypto_same_calendar_day_positions":dict(same_day_crypto),"worst_realized_day":min(days,key=lambda x:x["realized_net_USD"]),"worst_intraday_day":max(days,key=lambda x:x["intraday_loss_pct"]),
        "forex_two_or_more_aligned_USD_direction_dates":{k:sorted(v) for k,v in usd_aligned.items()},"forex_all_three_aligned_USD_direction_dates":{k:sorted(v) for k,v in usd_three.items()},"forex_mixed_USD_direction_dates":sorted(usd_mixed),"peak_absolute_net_USD_leg_notional":peak_usd_notional,
        "daily_2pct_breach_dates":[d["broker_date"] for d in days if d["breached_2pct_daily_limit"]],"hypothetical_cap_snapshot_rejections":caps,"subsecond_exit_assumptions":assumptions,
        "limitations":["Native report entry/exit timestamps have second resolution; entry quote matched, exit first matching fill quote in reported second; documented fallbacks where no match exists.",
            "Other positions are marked to their last recorded quote; a quote replay is not a simultaneous MT5 multi-symbol execution test.",
            "Each standalone run sized from its own evolving $993 equity. A real shared account would produce different volumes, margin, daily baselines and possibly different admitted trades.",
            "Cap counts evaluate the original timeline using entry SL loss and zero remaining entry loss after a recorded BE; they do not resimulate after rejecting a trade. Exact cap ordering can depend on concurrent request timing.",
            "Actual stop losses can exceed initial SL risk through gaps, slippage and charges. Cap recommendation is a demo test constraint, not a guarantee."]}
    (ROOT/"combined_results.json").write_text(json.dumps(summary,indent=2))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,1,figsize=(11,6.4),sharex=True,gridspec_kw={"height_ratios":[2,1]})
    axs[0].plot(minute.index,minute.values,color="#16605b",linewidth=1)
    axs[0].axhline(993,color="#777",linestyle="--",linewidth=.7)
    axs[0].set_ylabel("Reconstructed equity (USD)")
    axs[0].set_title("ORB basket: fixed-trade quote replay, not a simultaneous MT5 test")
    if exclusions:axs[0].set_title("ORB available-trade quote replay (incomplete six-symbol coverage)")
    sampled_dd=minute.cummax()-minute
    axs[1].fill_between(minute.index,0,-sampled_dd.values,color="#b34842",alpha=.65)
    axs[1].set_ylabel("Drawdown (USD)")
    axs[1].set_xlabel("Broker date, 22 July–20 October 2026")
    for ax in axs:ax.grid(alpha=.18)
    fig.tight_layout()
    fig.savefig(ROOT/"combined_equity.png",dpi=170)
    fig.savefig(ROOT/"combined_equity.svg")
    print(json.dumps({k:summary[k] for k in ("trades","final_reconstructed_equity_USD","max_equity_drawdown_USD","peak_initial_SL_risk","daily_2pct_breach_dates")},indent=2))

if __name__=="__main__":main()
