"""Compile an isolated experimental EA; the default package cannot trade."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from trb1_forward_plan import (DAILY_LOSS_PERCENT, ENGINE, EXECUTION_COST_RESERVE, HANDOVER,
                               PORTFOLIO_RISK_PERCENT, ROOT, SERVER, STRATEGY, SYMBOLS,
                               MAX_SPREAD_POINTS_BY_SYMBOL, TRADE_RISK_PERCENT, approval,
                               disarmed_candidate, run_magics, utc)


def blob(rev, name):
    return subprocess.check_output(["git", "show", f"{rev}:{name}"], cwd=ROOT)


def changed(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Frozen insertion marker is missing or ambiguous: {old[:65]}")
    return text.replace(old, new, 1)


def patch(path, old, new):
    path.write_text(changed(path.read_text(encoding="utf-8"), old, new), encoding="utf-8")


def preset_values(symbol):
    base = symbol if symbol in SYMBOLS[:3] else "EURUSD"
    paths = (f"checks/orb_v2_2026-12-07/presets/{base}_ALL_MODELS_RESEARCH.set",
             f"checks/orb_v3/presets/{base}.set", f"checks/orb_v32/presets/{symbol}.set")
    result = {}
    for path in paths:
        data = blob(STRATEGY, path)
        text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
        result.update(line.split("=", 1) for line in text.splitlines() if line and not line.startswith(";") and "=" in line)
    return result


def inputs_for(symbol, run, login):
    values = preset_values(symbol)
    values.update(InpMagic=str(run_magics(run)[symbol]), InpEntryModel="4", InpV3AdvancedMask="511",
                  InpICTMinAgreement="1", InpSignalTF="5", InpTouchEntry="false", InpSizing="0",
                  InpMaxTrades="0", InpV42IndependentRouting="true",
                  InpRiskPercent=f"{TRADE_RISK_PERCENT[symbol]:.2f}", InpV3PortfolioRisk="0.50", InpV3CurrencyRisk="0.50",
                  InpV32MetalRisk="0.50", InpV3PortfolioPositions="3", InpMaxDailyLoss="1.0",
                  InpV3PortfolioDailyLoss="1.0", InpMaxConsecutiveLosses="3",
                  InpForwardCommissionUSDPerLot="3.00",
                  InpV3AllowDemo="false", InpV32DemoServer=SERVER,
                  InpV32DemoLogin=str(login), InpV3JournalRun=run,
                  # The frozen Shadow build is unchanged. In this separate,
                  # explicitly approved demo experiment, each detector may
                  # independently qualify; the empty Restricted allowlist stays empty.
                  InpV32ShadowMask="0",
                  InpV32RestrictedMask="0", InpV32ValidatedCells="", InpV31Fault="0",
                  InpV31ResearchCase="0", InpV32ResearchCase="0", InpV33ExitCase="0",
                  InpV31Excursions="false", InpV32JournalTrace="true", InpPush="false", InpAlerts="false",
                  InpForwardActiveDetectors="true")
    return values


def native_settings(ea, symbol_values, run):
    declared = {name: (kind, default.strip()) for kind, name, default in
                re.findall(r"^\s*input\s+(\w+)\s+(\w+)\s*=\s*([^;\n]+);", ea, re.M)}
    allowed = dict(InpV3AllowDemo="InpForwardEnabled",
                   InpForwardActiveDetectors="true",
                   InpV32ShadowMask="(InpForwardEnabled || InpForwardActiveDetectors ? 0 : 2097151)")
    magic_cases = [f'   if(symbol=="{symbol}") return {value};' for symbol, value in run_magics(run).items()]
    lines = ["ulong FDExpectedMagic(const string symbol)", "{", *magic_cases, "   return 0;", "}", "bool FDSettings()", "{"]
    for symbol, values in symbol_values.items():
        if set(values) - set(declared):
            raise ValueError(f"Unknown frozen inputs for {symbol}: {set(values)-set(declared)}")
        comparisons = []
        for name, (kind, default) in declared.items():
            literal = default
            if name in values:
                value = values[name]
                if kind == "string":
                    literal = json.dumps(value, ensure_ascii=False)
                elif not re.fullmatch(r"-?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)|true|false", value):
                    raise ValueError(f"Unexpected non-literal value for {name}.")
                elif kind == "bool":
                    literal = value
                elif kind.startswith("ORB_") or kind.startswith("ENUM_"):
                    literal = f"({kind}){value}"
                else:
                    literal = value
            comparisons.append(f"{name}=={allowed.get(name,literal)}")
        lines.append(f'   if(_Symbol=="{symbol}") return ('+" &&\n      ".join(comparisons)+");")
    return "\n".join([*lines,"   return false;","}",""])


def broker_offset_table(plan):
    return "," + ",".join(
        f'{day.replace("-", ".")}:{plan["broker_utc_offsets_minutes"][day]}'
        for day in plan.get("broker_dates", [])) + ","


def stage(directory, library, permit=None, disarmed_plan=None):
    if permit and disarmed_plan:
        raise ValueError("Choose either a disarmed candidate plan or a fully approved order plan.")
    authorized = bool(permit)
    account_bound = bool(permit or disarmed_plan)
    if permit:
        plan, key = approval(permit)
    elif disarmed_plan:
        plan, key = disarmed_candidate(disarmed_plan)
    else:
        plan, key = {}, "unapproved"
    run, login = plan.get("run_id", "review_only"), plan.get("demo_login", 0)
    first = int(utc(plan["start_utc"]).timestamp()) if account_bound else 0
    last = int(utc(plan["end_utc"]).timestamp()) if account_bound else 0
    first_broker = (int((datetime.fromisoformat(plan["broker_dates"][0]).replace(tzinfo=timezone.utc) -
                         timedelta(minutes=plan["broker_utc_offsets_minutes"][plan["broker_dates"][0]])).timestamp())
                    if account_bound else 0)
    days = "," + ",".join(d.replace("-", ".") for d in plan.get("broker_dates", [])) + ","
    offsets = broker_offset_table(plan)
    names = subprocess.check_output(["git", "ls-tree", "--name-only", STRATEGY], text=True, cwd=ROOT).splitlines()
    pins = {}
    for name in names:
        if name == "ORB_EA.mq5" or re.fullmatch(r"ORB_.+\.mqh", name):
            source = blob(STRATEGY, name)
            if blob(ENGINE, name) != source or (ROOT/name).read_bytes().replace(b"\r\n", b"\n") != source.replace(b"\r\n", b"\n"):
                raise ValueError(f"Frozen native source mismatch: {name}")
            (directory/name).write_bytes(source)
            pins[name] = sha256(source).hexdigest()
    source_path = directory/"ORB_EA.mq5"
    source = source_path.read_text(encoding="utf-8-sig")
    source=changed(source,"input int InpMaxTrades=0;                      // 0=unlimited; positive=cap per session/local date",
                   "input int InpMaxTrades=0;                      // 0=unlimited; positive=cap per session/local date\n"
                   "input bool InpV42IndependentRouting=false;     // Separate forward-demo routing treatment\n"
                   "input bool InpForwardActiveDetectors=false;    // Active only in the order-disabled or approved demo copy\n"
                   "input double InpForwardCommissionUSDPerLot=3.00; // Conservative round-trip USD/lot reserve")
    source_path.write_text(source,encoding="utf-8")
    symbol_values = {symbol: inputs_for(symbol, run, login) for symbol in SYMBOLS}
    common = directory/"MQL5/Include"
    shutil.copytree(library/"Include/Trade", common/"Trade")
    for name in ("Object.mqh", "StdLibErr.mqh"):
        shutil.copy2(library/"Include"/name,common/name)
    for name in ("ORB_Common.mqh", "ORB_Sizing.mqh"):
        shutil.copy2(directory/name,common/name)
    routing=ROOT/"forward_demo/ORB_V42_Execution_Routing.mqh"
    shutil.copy2(routing,directory/routing.name)
    route_text=(directory/routing.name).read_text(encoding="utf-8")
    route_text=changed(route_text,"input bool InpV42IndependentRouting=false;\n","")
    (directory/routing.name).write_text(route_text,encoding="utf-8")
    patch(directory/"ORB_V3_Signals.mqh","#endif\n","#include \"ORB_V42_Execution_Routing.mqh\"\n#endif\n")
    settings = native_settings(source, symbol_values, run)
    constants = (f'const long FD_LOGIN={login}, FD_START={first}, FD_END={last};\n'
                 f'const bool FD_EXECUTION_AUTHORIZED={str(authorized).lower()};\n'
                 f'const string FD_RUN="{run}", FD_APPROVAL="{key}", FD_DATES="{days}", FD_OFFSETS="{offsets}";\n'
                 f'const string FD_DATA_PATH={json.dumps(plan.get("terminal_data_path",""))};\n')
    (directory/"TRB1_ForwardSettings.mqh").write_text(constants+settings, encoding="utf-8")
    shutil.copy2(ROOT/"forward_demo/TRB1_Forward.mqh",directory)
    declarations = (f"const datetime FD_HISTORY_START=(datetime){first_broker};\n"
                    "input bool InpForwardEnabled=false;\n"
                    "bool FDAccount();\nbool FDInit();\nvoid FDRelease();\nbool FDOwnedPosition();\n"
                    "string FDEntryGate();\nbool FDWrite(const string kind,const string status,const int model=-1,"
                    "const int regime=-1,const int side=0,const int session=-1,const datetime origin=0,const ulong position=0);\n")
    target = directory/"ORB_TRB1_Forward_Demo.mq5"
    # Declare the adapter before the frozen engine, then define it after native types/functions.
    source=changed(source,"bool ManagedSelected()\n{","bool ManagedSelected()\n{\n   if(!FDOwnedPosition()) return false;")
    source=changed(source,"int OnInit()\n{","int OnInit()\n{\n   if(!FDInit()) return INIT_FAILED;")
    source=changed(source,"void OnTick()\n{","void OnTick()\n{\n   if(!FDAccount()) return;")
    source=changed(source,"void OnDeinit(const int reason)\n{","void OnDeinit(const int reason)\n{\n   FDRelease();\n   if(!FDAccount()) return;")
    source=changed(source,"   if(InpEntryModel==ENTRY_V3 && trans.type==TRADE_TRANSACTION_HISTORY_ADD && trans.order>0)",
                   "   if(!FDAccount()) return;\n   if(InpEntryModel==ENTRY_V3 && trans.type==TRADE_TRANSACTION_HISTORY_ADD && trans.order>0)")
    source=changed(source,"   int r=RecordIndex(id); if(r<0) return;",
                   '   if(HistoryDealGetString(trans.deal,DEAL_SYMBOL)==_Symbol &&\n'
                   '      (ulong)HistoryDealGetInteger(trans.deal,DEAL_MAGIC)==InpMagic)\n'
                   '      FDWrite("deal","broker_deal",-1,-1,0,-1,0,id);\n   int r=RecordIndex(id); if(r<0) return;')
    source=changed(source,"HistorySelect(0,now)","HistorySelect(FD_HISTORY_START,now)")
    source=changed(source,"   if(!always && InpVerbosity<1) return;",
                   '   FDWrite("error",code+"_"+cause,-1,-1,0,-1,0,position);\n   if(!always && InpVerbosity<1) return;')
    target.write_text(declarations+source+'\n#include "TRB1_ForwardSettings.mqh"\n#include "TRB1_Forward.mqh"\n',encoding="utf-8")
    source_path.unlink()
    adapter = directory/"TRB1_Forward.mqh"
    patch(adapter, "input bool InpForwardEnabled=false;\n", "")
    patch(adapter, 'AccountInfoString(ACCOUNT_SERVER)=="Headway-Demo" &&',
          'AccountInfoString(ACCOUNT_SERVER)=="Headway-Demo" && AccountInfoString(ACCOUNT_CURRENCY)=="USD" &&')
    patch(adapter, 'if(!FDWrite("health","chart_initialized")) return false;',
          'if(!FDWrite("health","chart_initialized")) return false;\n'
          '   if(_Symbol=="EURUSD" && !FDWrite("equity","startup_snapshot")) return false;')
    patch(adapter, "const string kind,const string status,const int model=-1,const int regime=-1,\n             const int side=0,const int session=-1,const datetime origin=0,const ulong position=0)",
          "const string kind,const string status,const int model,const int regime,\n             const int side,const int session,const datetime origin,const ulong position)")
    engine=directory/"ORB_V3_Execution.mqh"
    body=engine.read_text(encoding="utf-8")
    start=body.index("bool V3TradeAllowed()\n{")
    end=body.index("\nbool V3Quote(",start)
    body=body[:start]+"bool V3TradeAllowed() { return FDAccount(); }\n"+body[end:]
    engine.write_text(body,encoding="utf-8")
    patch(engine,"string V3SubmitLocked(V3Signal &s,const datetime now)\n{",
          "string V3SubmitLocked(V3Signal &s,const datetime now)\n{\n   string forward_gate=FDEntryGate();\n"
          "   Session routed_session=V42ExecutionSession(s,now);\n"
          "   if(forward_gate!=\"\") return forward_gate;\n"
          "   if(s.stop<=0 || s.target<=0 || s.direction*(s.entry-s.stop)<=0 || s.direction*(s.target-s.entry)<=0) return \"forward_missing_protection\";")
    patch(engine,
          "if(limit && ((SymbolInfoInteger(_Symbol,SYMBOL_EXPIRATION_MODE)&SYMBOL_EXPIRATION_SPECIFIED)==0 ||\n                (SymbolInfoInteger(_Symbol,SYMBOL_ORDER_MODE)&SYMBOL_ORDER_LIMIT)==0))",
          "if(limit && ((SymbolInfoInteger(_Symbol,SYMBOL_EXPIRATION_MODE)&SYMBOL_EXPIRATION_DAY)==0 ||\n                (SymbolInfoInteger(_Symbol,SYMBOL_ORDER_MODE)&SYMBOL_ORDER_LIMIT)==0))")
    patch(engine,
          "ORDER_TIME_SPECIFIED,s.expiry,comment) :\n                           g_trade.SellLimit(lots,s.entry,_Symbol,s.stop,s.target,ORDER_TIME_SPECIFIED,s.expiry,comment)",
          "ORDER_TIME_DAY,0,comment) :\n                           g_trade.SellLimit(lots,s.entry,_Symbol,s.stop,s.target,ORDER_TIME_DAY,0,comment)")
    patch(engine,"if(now>=s.expiry || now>=EntryDeadline(g_sessions[s.session])) return \"expired\";",
          "if(now>=s.expiry || now>=EntryDeadline(routed_session)) return \"expired\";")
    patch(engine,"if(SessionEntryBlocked(g_sessions[s.session])) return \"session_cap_or_reservation\";",
          "if(SessionEntryBlocked(routed_session)) return \"session_cap_or_reservation\";")
    patch(engine,"string comment=g_sessions[s.session].tag+\"|V\"+(string)s.id;",
          "string comment=routed_session.tag+\"|V\"+(string)s.id;")
    spread_cases="".join(f'   if(symbol=="{symbol}") return {points};\n'
                         for symbol,points in MAX_SPREAD_POINTS_BY_SYMBOL.items())
    patch(engine,"bool V32Exposure(const string symbol,const ENUM_ORDER_TYPE side,const double volume,const double open,",
          "double V42ForwardMaxSpreadPoints(const string symbol)\n{\n"+spread_cases+"   return -1;\n}\n"
          "double V42ForwardRiskCash(const string symbol,const ENUM_ORDER_TYPE side,const double volume,\n"
          "                           const double open,const double stop)\n{\n"
          "   MqlTick tick;\n"
          "   double point=SymbolInfoDouble(symbol,SYMBOL_POINT);\n"
          "   double direction=(side==ORDER_TYPE_BUY ? 1.0 : -1.0);\n"
          "   if(volume<=0 || open<=0 || stop<=0 || !SymbolInfoTick(symbol,tick) ||\n"
          "      tick.bid<=0 || tick.ask<tick.bid || point<=0 || AccountInfoString(ACCOUNT_CURRENCY)!=\"USD\" ||\n"
          "      !MathIsValidNumber(InpForwardCommissionUSDPerLot) || InpForwardCommissionUSDPerLot<3.0 ||\n"
          "      InpDeviationPoints<0 || InpBreakEvenCostPoints<0) return -1;\n"
          "   datetime now=TimeTradeServer();\n"
          "   if(tick.time<=0 || now<tick.time || now-tick.time>=60) return -1;\n"
          "   double stressed_open=open+direction*InpDeviationPoints*point;\n"
          "   double spread_points=V42ForwardMaxSpreadPoints(symbol);\n"
          "   if(spread_points<0) return -1;\n"
          "   double spread_reserve=MathMax(tick.ask-tick.bid,spread_points*point);\n"
          "   double stressed_stop=stop-direction*(spread_reserve+InpBreakEvenCostPoints*point);\n"
          "   double profit=0;\n"
          "   if(!OrderCalcProfit(side,symbol,volume,stressed_open,stressed_stop,profit) || !MathIsValidNumber(profit)) return -1;\n"
          "   return MathMax(0,-profit)+volume*InpForwardCommissionUSDPerLot;\n"
          "}\n"
          "bool V32Exposure(const string symbol,const ENUM_ORDER_TYPE side,const double volume,const double open,")
    patch(engine,
          "double loss=0;\n   if(!OrderCalcProfit(side,symbol,volume,open,stop,loss)) return false;\n   total+=MathMax(0,-loss);\n   if(V3SharedCurrency(symbol)) shared+=MathMax(0,-loss);\n   if(V32Metal(symbol)) metals+=MathMax(0,-loss);",
          "double risk=V42ForwardRiskCash(symbol,side,volume,open,stop);\n"
          "   if(risk<0 || !MathIsValidNumber(risk)) return false;\n"
          "   total+=risk;\n"
          "   if(V3SharedCurrency(symbol)) shared+=risk;\n"
          "   if(V32Metal(symbol)) metals+=risk;")
    patch(engine,
          "bool V3Size(const V3Signal &s,double &lots)\n{\n   ENUM_ORDER_TYPE type=(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);\n   lots=VolumeFloor(MathMin(InpFixedLots,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX)));\n   if(InpSizing==SIZE_EQUITY)\n   {\n      double raw=0,minimum_loss=0,loss=0;\n      double budget=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;\n      // Include configured per-lot-equivalent cost in the sizing distance.\n      double effective_stop=s.stop-s.direction*InpBreakEvenCostPoints*_Point;\n      if(ORB_RiskVolume(_Symbol,type,s.entry,effective_stop,budget,raw,lots,minimum_loss,loss)!=ORB_SIZE_OK)\n         return false;\n   }\n   double volume_limit=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_LIMIT);\n   if(volume_limit>0 && lots>volume_limit) lots=VolumeFloor(volume_limit);\n   double margin=0;\n   return lots>=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN) &&\n          OrderCalcMargin(type,_Symbol,lots,s.entry,margin) && margin<=AccountInfoDouble(ACCOUNT_MARGIN_FREE);\n}",
          "bool V3Size(const V3Signal &s,double &lots)\n{\n"
          "   ENUM_ORDER_TYPE type=(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);\n"
          "   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);\n"
          "   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);\n"
          "   double maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);\n"
          "   lots=VolumeFloor(MathMin(InpFixedLots,maximum));\n"
          "   if(InpSizing==SIZE_EQUITY)\n"
          "   {\n"
          "      double equity=AccountInfoDouble(ACCOUNT_EQUITY);\n"
          "      double budget=equity*InpRiskPercent/100.0;\n"
          "      if(equity<=0 || InpRiskPercent<=0 || minimum<=0 || step<=0 || maximum<minimum) return false;\n"
          "      double reference=NormalizeDouble(MathFloor(maximum/step+1e-9)*step,8);\n"
          "      double reference_risk=V42ForwardRiskCash(_Symbol,type,reference,s.entry,s.stop);\n"
          "      if(reference<minimum || reference_risk<=0 || !MathIsValidNumber(reference_risk)) return false;\n"
          "      double raw=budget*reference/reference_risk;\n"
          "      if(!MathIsValidNumber(raw) || raw<minimum) return false;\n"
          "      lots=NormalizeDouble(MathFloor(MathMin(raw,maximum)/step+1e-9)*step,8);\n"
          "      double volume_limit=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_LIMIT);\n"
          "      if(volume_limit>0 && lots>volume_limit) lots=NormalizeDouble(MathFloor(volume_limit/step+1e-9)*step,8);\n"
          "      while(lots>=minimum)\n"
          "      {\n"
          "         double risk=V42ForwardRiskCash(_Symbol,type,lots,s.entry,s.stop);\n"
          "         if(risk>0 && MathIsValidNumber(risk) && risk<=budget) break;\n"
          "         lots=NormalizeDouble((MathRound(lots/step)-1)*step,8);\n"
          "      }\n"
          "   }\n"
          "   double direction=(s.direction>0 ? 1.0 : -1.0);\n"
          "   double stressed_entry=s.entry+direction*InpDeviationPoints*_Point;\n"
          "   double margin=0;\n"
          "   return lots>=minimum && OrderCalcMargin(type,_Symbol,lots,stressed_entry,margin) &&\n"
          "          margin<=AccountInfoDouble(ACCOUNT_MARGIN_FREE);\n"
          "}")
    patch(engine,"   if(!V3PortfolioAllowed(s.direction,s.entry,s.stop,lots)) return \"portfolio_exposure\";",
          "   ENUM_ORDER_TYPE risk_type=(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);\n"
          "   double stressed_entry=s.entry+s.direction*InpDeviationPoints*_Point,margin=0;\n"
          "   double stressed_risk=V42ForwardRiskCash(_Symbol,risk_type,lots,s.entry,s.stop);\n"
          "   if(stressed_risk<=0 || stressed_risk>AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0 ||\n"
          "      !OrderCalcMargin(risk_type,_Symbol,lots,stressed_entry,margin) ||\n"
          "      margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)) return \"forward_stressed_risk_or_margin\";\n"
          "   if(!V3PortfolioAllowed(s.direction,s.entry,s.stop,lots)) return \"portfolio_exposure\";\n"
          "   if(!FDWrite(\"request\",\"entry_prepared\",s.model,s.regime,s.direction,s.session_id,s.origin)) return \"forward_telemetry_unavailable\";")
    patch(engine,"   uint code=g_trade.ResultRetcode();\n   ulong order=g_trade.ResultOrder();",
          "   uint code=g_trade.ResultRetcode();\n   FDWrite(\"broker\",(string)code,s.model,s.regime,s.direction,s.session_id,s.origin);\n   ulong order=g_trade.ResultOrder();")
    patch(directory/"ORB_V3.mqh","      V3SessionLevels(signals[i].session,levels);",
          "      V42SignalLevels(signals[i],now,levels);")
    patch(directory/"ORB_V3.mqh","      else if(!EntryFilters(g_sessions[signals[i].session],signals[i].direction,signals[i].reference,now))",
          "      else if(!EntryFilters(V42ExecutionSession(signals[i],now),signals[i].direction,signals[i].reference,now))")
    patch(directory/"ORB_V3.mqh","      else if(SessionEntryBlocked(g_sessions[signals[i].session])) status[i]=\"session_cap_or_reservation\";",
          "      else if(SessionEntryBlocked(V42ExecutionSession(signals[i],now))) status[i]=\"session_cap_or_reservation\";")
    patch(directory/"ORB_V3.mqh","         V3SessionLevels(signals[best].session,levels);",
          "         V42SignalLevels(signals[best],now,levels);")
    patch(directory/"ORB_V3.mqh","   bool active=false;\n   for(int i=0;i<4 && !active;i++)\n      active=g_sessions[i].valid && g_sessions[i].ready && now>=g_sessions[i].w.range_end &&\n             now<EntryDeadline(g_sessions[i]);\n   if(!active) return;",
          "   bool active=V42RouteAt(now);\n   for(int i=0;i<4 && !active;i++)\n      active=g_sessions[i].valid && g_sessions[i].ready && now>=g_sessions[i].w.range_end &&\n             now<EntryDeadline(g_sessions[i]);\n   if(!active) return;")
    patch(directory/"ORB_V3.mqh","   for(int i=0;i<4;i++) V3SessionSignals(i,bars,setup,now,signals);\n   V3Arbitrate(signals,tick,now);",
          "   for(int i=0;i<4;i++) V3SessionSignals(i,bars,setup,now,signals);\n"
          "   V42RouteSignals(bars,setup,now,signals);\n"
          "   V3Arbitrate(signals,tick,now);")
    patch(directory/"ORB_V3.mqh","   if(received!=m15_required) ArrayResize(setup,0);\n   V3Signal signals[];",
          "   if(received!=m15_required) ArrayResize(setup,0);\n"
          "   V42RoutingExposure(now,bars[1].time,true,received==m15_required);\n"
          "   V3Signal signals[];")
    patch(directory/"ORB_V3_Execution.mqh",
          '             V32_MODE_NAMES[s.mode],V32_EXIT_NAMES[s.policy],s.session_id==0 ? "A" : "B",',
          '             V32_MODE_NAMES[s.mode],V32_EXIT_NAMES[s.policy],\n'
          '             s.model==V3_SILVER ? "SilverBullet" : (s.session_id==0 ? "A" : "B"),')
    patch(directory/"ORB_V3_Signals.mqh", "   if(origin<=0 || entry<=0 || invalidation<=0) return;",
          '   FDWrite("formation","detected",model,regime,direction,g_sessions[session].id,origin);\n'
          '   if(origin<=0 || entry<=0 || invalidation<=0) return;')
    patch(directory/"ORB_V31_Management.mqh", "HistorySelect(0,TimeCurrent()+60)","HistorySelect(FD_HISTORY_START,TimeCurrent()+60)")
    if not authorized:
        # Review and account-bound preparation builds have no broker request
        # path, even if a terminal input or stale lease is changed later.
        patch(engine, "   if(forward_gate!=\"\") return forward_gate;",
              '   if(!FD_EXECUTION_AUTHORIZED || forward_gate!="") return "forward_review_only";')
    for symbol, values in symbol_values.items():
        # Execution requires both an explicitly approved exact plan and the
        # external fresh-lease supervisor. The generic review build has neither.
        values["InpForwardEnabled"]="true" if authorized else "false"
        values["InpV3AllowDemo"]="true" if authorized else "false"
        values["InpForwardActiveDetectors"]="true"
        p=directory/"presets"/f"{symbol}.set"
        p.parent.mkdir(exist_ok=True)
        state=("approved plan; supervisor lease still required" if authorized else
               ("account-bound candidate; no order authority" if account_bound else "review-only; disarmed"))
        p.write_text(f"; TRB1 V4.2 experimental demo, {state}\n"+"\n".join(f"{k}={v}" for k,v in values.items())+"\n",encoding="utf-8")
    manifest=dict(strategy_baseline=STRATEGY,engineering_baseline=ENGINE,documentation_baseline=HANDOVER,
                  run_id=run,profile=("approved_account_bound_pending_lease" if authorized else
                                     ("account_bound_disarmed_candidate" if account_bound else "review_only")),
                  start_utc=plan.get("start_utc"),end_utc=plan.get("end_utc"),
                  broker_dates=list(plan.get("broker_dates",[])),
                  detector_mode="independent_demo_active_disarmed" if not authorized else "independent_demo_active_pending_lease",
                  account_bound=account_bound,execution_authorized=authorized,armed=False,
                  approval_sha256=key, frozen_sources=pins, symbols=list(SYMBOLS),
                  calendar_status=plan.get("calendar_status","not_applicable"),
                  calendar_verified=plan.get("calendar_verified",False),
                  broker_utc_offsets_minutes=plan.get("broker_utc_offsets_minutes",{}),
                  calendar_offset_guard="TimeTradeServer-TimeGMT must match the privately pinned offset for each broker date within 90 seconds",
                  opportunity_cadence=dict(max_trades_per_session=0,signal_timeframe="M5",
                      evaluation="each eligible newly closed M5 candle",one_open_position_or_pending_per_symbol=True,
                      max_simultaneous_positions_or_pending=3),
                  safety_limits=dict(per_trade_percent_by_symbol=TRADE_RISK_PERCENT,
                      aggregate_open_percent=PORTFOLIO_RISK_PERCENT,
                      daily_loss_percent=DAILY_LOSS_PERCENT,maximum_peak_equity_drawdown_percent=5.00,
                      maximum_consecutive_losses=3,broker_expiration="ORDER_TIME_DAY",
                      max_drawdown_state="persistent supervisor high-water mark; STOP latch is not auto-reset"),
                  execution_cost_reserve=EXECUTION_COST_RESERVE,
                  routing_treatment=dict(name="V42-independent-four-model-demo-route",enabled=True,
                      independent_models=["FVG","OTE","BPR","SilverBullet"],
                      market_models_window="configured A/B session hours and original entry deadline",
                      silver_bullet_window="registered three New York local one-hour windows",
                      other_models="original completed opening-range route",
                      source_sha256=sha256(routing.read_bytes()).hexdigest()))
    return target,manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("output","editor","mql5"):
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--approved-plan",type=Path)
    parser.add_argument("--disarmed-plan",type=Path,
                        help="Prepare an exact account-bound candidate with broker execution hard-disabled")
    args=parser.parse_args()
    if args.approved_plan and args.disarmed_plan:
        parser.error("Use one plan mode only.")
    path=args.output.resolve()
    if not path.is_relative_to((ROOT/".validation").resolve()):
        parser.error("Stage into a new repository .validation subdirectory.")
    path.mkdir(parents=True,exist_ok=False)
    expert,manifest=stage(path,args.mql5.resolve(),args.approved_plan,args.disarmed_plan)
    log=path/"compile.log"
    subprocess.run([str(args.editor.resolve()),f"/compile:{expert}",f"/include:{path/'MQL5'}",f"/log:{log}"],
                   timeout=90,creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=="win32" else 0,check=False)
    result=log.read_text(encoding="utf-16")
    binary=expert.with_suffix(".ex5")
    if not binary.is_file() or "0 errors, 0 warnings" not in result:
        raise RuntimeError(result[-6000:])
    sources=tuple(path.glob("ORB_*.mq5"))+tuple(path.glob("ORB_*.mqh"))
    manifest["sha256"]={item.relative_to(path).as_posix():sha256(item.read_bytes()).hexdigest()
                        for item in (expert,binary,log,*(path/"presets").glob("*.set"),
                                     *path.glob("TRB1_*.mqh"),*sources)}
    manifest["sha256"]["tools/build_trb1_forward_demo.py"]=sha256(Path(__file__).read_bytes()).hexdigest()
    manifest["sha256"]["forward_demo/ORB_V42_Execution_Routing.mqh"]=sha256(
        (ROOT/"forward_demo/ORB_V42_Execution_Routing.mqh").read_bytes()).hexdigest()
    (path/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(result.splitlines()[-1])


if __name__=="__main__":
    main()
