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
                               CAPITAL_ALLOCATION_PERCENT, MAX_MARGIN_UTILIZATION_PERCENT,
                               PORTFOLIO_RISK_PERCENT, ROOT, SERVER, STRATEGY, SYMBOLS,
                               MAX_SPREAD_POINTS_BY_SYMBOL, TRADE_RISK_PERCENT, approval,
                               artifact_generation_candidate, disarmed_candidate, run_magics, utc)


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
                  InpCapitalAllocationPercent=f"{CAPITAL_ALLOCATION_PERCENT:.2f}",
                  InpMaxMarginUtilizationPercent=f"{MAX_MARGIN_UTILIZATION_PERCENT:.2f}",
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


def stage(directory, library, permit=None, disarmed_plan=None, artifact_generation_plan=None):
    modes = sum(value is not None for value in (permit, disarmed_plan, artifact_generation_plan))
    if modes > 1:
        raise ValueError("Choose exactly one of final activation approval, artifact-generation approval, or disarmed preparation.")
    artifact_only = artifact_generation_plan is not None
    authorized = bool(permit or artifact_only)
    account_bound = bool(permit or disarmed_plan or artifact_only)
    if permit:
        raise ValueError("Final approval verifies the reviewed binary in place. Do not recompile an approved artifact.")
    elif artifact_only:
        plan, key = artifact_generation_candidate(artifact_generation_plan)
    elif disarmed_plan:
        plan, key = disarmed_candidate(disarmed_plan)
    else:
        plan, key = {}, "unapproved"
    run, login = plan.get("run_id", "review_only"), plan.get("demo_login", 0)
    first = int(utc(plan["start_utc"]).timestamp()) if account_bound else 0
    last = int(utc(plan["end_utc"]).timestamp()) if account_bound else 0
    first_broker = first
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
                   "input double InpForwardCommissionUSDPerLot=3.00; // Conservative round-trip USD/lot reserve\n"
                   "input double InpCapitalAllocationPercent=10.00; // Dynamic current-equity capital budget\n"
                   "input double InpMaxMarginUtilizationPercent=10.00; // Independent account margin ceiling")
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
    from trb1_forward_plan import policy_bindings
    calendar_binding, capital_hash = policy_bindings()
    constants = (f'const long FD_LOGIN={login}, FD_START={first}, FD_END={last};\n'
                 f'const bool FD_EXECUTION_AUTHORIZED={str(authorized).lower()};\n'
                 f'const string FD_RUN="{run}", FD_APPROVAL="{key}";\n'
                 f'const string FD_CALENDAR_POLICY_SHA256="{calendar_binding["binding_sha256"]}";\n'
                 f'const string FD_CAPITAL_RISK_SHA256="{capital_hash}";\n'
                 f'const string FD_DATA_PATH={json.dumps(plan.get("terminal_data_path",""))};\n')
    (directory/"TRB1_ForwardSettings.mqh").write_text(constants+settings, encoding="utf-8")
    shutil.copy2(ROOT/"forward_demo/TRB1_Forward.mqh",directory)
    declarations = ("datetime FDHistoryStart();\n"
                    "bool FDReserveMargin(const double margin,const ulong setup);\n"
                    "void FDClearMarginReserve(const ulong setup);\n"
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
    source=changed(source,"HistorySelect(0,now)","HistorySelect(FDHistoryStart(),now)")
    source=changed(source,"   if(!always && InpVerbosity<1) return;",
                   '   FDWrite("error",code+"_"+cause,-1,-1,0,-1,0,position);\n   if(!always && InpVerbosity<1) return;')
    rehearsal = bool(disarmed_plan and re.fullmatch(r"nosend-[a-f0-9]{12}",run))
    if run.startswith("nosend-") and not rehearsal:
        raise ValueError("Reserved hard-disarmed diagnostics namespace.")
    if rehearsal:
        # No event can enter strategy, execution, management or history paths.
        # Use the native FDInit input/warmup guard, journal and clock transport.
        namespace = source[source.index("   string identity=AccountInfoString",source.index("int OnInit()")):
                           source.index('   g_objects="ORB_',source.index("int OnInit()"))]
        for handler in ("OnInit","OnTick","OnDeinit","OnTradeTransaction"):
            source=changed(source," "+handler+"("," Inert"+handler+"(")
        source += "\n"
        monitor=(ROOT/"forward_demo/TRB1_NoSend.mqh").read_text(encoding="utf-8")
        (directory/"TRB1_NoSend.mqh").write_text(monitor.replace("// IDENTITY",namespace),encoding="utf-8")
    target.write_text(declarations+source+'\n#include "TRB1_ForwardSettings.mqh"\n#include "TRB1_Forward.mqh"\n',encoding="utf-8")
    if rehearsal:
        with target.open("a",encoding="utf-8") as output:
            output.write('\n#include "TRB1_NoSend.mqh"\n')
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
    if rehearsal:
        patch(adapter,'return "TRB1Forward', 'return "TRB1Rehearsal')
        patch(adapter,'void OnTimer()', 'void InertTimer()')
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
    patch(engine,"   return FileSeek(g_v3_journal,0,SEEK_END);",
          "   FileFlush(g_v3_journal);\n   return FileSeek(g_v3_journal,0,SEEK_END);")
    patch(engine,'GlobalVariableDel(Key("V3Setup"));',
          'FDClearMarginReserve((ulong)Saved("V3Setup")); GlobalVariableDel(Key("V3Setup")); GlobalVariableSet(g_v3_account+"ForwardMarginReserve",0);')
    patch(engine,'if(V3Save(Key("VO"+(string)order),(double)s.id)) V3ClearIntent();',
          'V3Save(Key("VO"+(string)order),(double)s.id); // Keep reservation until broker order/history reconciliation')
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
          "string g_v42_forward_size_rejection=\"\";\n"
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
          "bool V42ForwardMarginCheck(const ENUM_ORDER_TYPE side,const double volume,const double price,\n"
          "                          const double stop,const double target,const bool pending,\n"
          "                          double &calc_margin,double &projected_margin,double &capacity,string &reason)\n"
          "{\n"
          "   reason=\"capital_invalid_broker_calculation\"; calc_margin=0; projected_margin=0; capacity=0;\n"
          "   double equity=AccountInfoDouble(ACCOUNT_EQUITY),free_margin=AccountInfoDouble(ACCOUNT_MARGIN_FREE);\n"
          "   double open_margin=AccountInfoDouble(ACCOUNT_MARGIN),pending_margin=AccountInfoDouble(ACCOUNT_MARGIN_INITIAL);\n"
          "   double reservation=0; string reservation_key=g_v3_account+\"ForwardMarginReserve\";\n"
          "   if(GlobalVariableCheck(reservation_key) && !GlobalVariableGet(reservation_key,reservation)) return false;\n"
          "   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);\n"
          "   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);\n"
          "   if(equity<=0 || free_margin<0 || open_margin<0 || pending_margin<0 || reservation<0 ||\n"
          "      !MathIsValidNumber(equity) || !MathIsValidNumber(free_margin) || !MathIsValidNumber(open_margin) ||\n"
          "      !MathIsValidNumber(pending_margin) || !MathIsValidNumber(reservation) ||\n"
          "      AccountInfoString(ACCOUNT_CURRENCY)!=\"USD\" || MathAbs(InpCapitalAllocationPercent-10.0)>1e-8 ||\n"
          "      MathAbs(InpMaxMarginUtilizationPercent-10.0)>1e-8 || (side!=ORDER_TYPE_BUY && side!=ORDER_TYPE_SELL) ||\n"
          "      volume<minimum || volume>maximum || step<=0 || price<=0 || stop<=0 || target<=0) return false;\n"
          "   double cap=equity*InpMaxMarginUtilizationPercent/100.0;\n"
          "   double used=open_margin+pending_margin+reservation;\n"
          "   if(used>cap+1e-8) { reason=\"capital_existing_margin_over_allocation\"; return false; }\n"
          "   capacity=MathMin(cap-used,free_margin-reservation);\n"
          "   MqlTick tick; if(!SymbolInfoTick(_Symbol,tick) || tick.bid<=0 || tick.ask<tick.bid ||\n"
          "      tick.time<=0 || TimeTradeServer()<tick.time || TimeTradeServer()-tick.time>=60)\n"
          "      { reason=\"capital_quote_stale\"; return false; }\n"
          "   double sizing_price=pending ? price : (side==ORDER_TYPE_BUY ? tick.ask : tick.bid);\n"
          "   if(!OrderCalcMargin(side,_Symbol,volume,sizing_price,calc_margin) ||\n"
          "      !MathIsValidNumber(calc_margin) || calc_margin<=0) { reason=\"capital_OrderCalcMargin_unavailable\"; return false; }\n"
          "   MqlTradeRequest request={}; MqlTradeCheckResult checked={};\n"
          "   request.action=pending ? TRADE_ACTION_PENDING : TRADE_ACTION_DEAL;\n"
          "   request.symbol=_Symbol; request.magic=InpMagic; request.volume=volume;\n"
          "   request.type=pending ? (side==ORDER_TYPE_BUY ? ORDER_TYPE_BUY_LIMIT : ORDER_TYPE_SELL_LIMIT) : side;\n"
          "   request.price=sizing_price; request.sl=stop; request.tp=target;\n"
          "   request.deviation=InpDeviationPoints; request.comment=\"TRB1-capital-check\";\n"
          "   if(pending) { request.type_time=ORDER_TIME_DAY; request.type_filling=ORDER_FILLING_RETURN; }\n"
          "   else { long flags=SymbolInfoInteger(_Symbol,SYMBOL_FILLING_MODE);\n"
          "      request.type_filling=((flags&SYMBOL_FILLING_FOK)!=0) ? ORDER_FILLING_FOK :\n"
          "                           (((flags&SYMBOL_FILLING_IOC)!=0) ? ORDER_FILLING_IOC : ORDER_FILLING_RETURN); }\n"
          "   ResetLastError();\n"
          "   if(!OrderCheck(request,checked))\n"
          "      { reason=\"capital_OrderCheck_api_error_\"+(string)GetLastError(); return false; }\n"
          # MQL5 OrderCheck uses retcode 0 for a completed preflight check;
          # TRADE_RETCODE_DONE/PLACED belong to the later execution response.
          "   if(checked.retcode!=0 ||\n"
          "      checked.equity<=0 || checked.margin_free<0 || !MathIsValidNumber(checked.equity) ||\n"
          "      !MathIsValidNumber(checked.margin_free))\n"
          "      { reason=\"capital_OrderCheck_rejected_\"+(string)checked.retcode; return false; }\n"
          "   projected_margin=MathMax(used+calc_margin,checked.equity-checked.margin_free+reservation);\n"
          "   if(calc_margin>capacity+1e-8) { reason=\"capital_aggregate_margin_or_free_margin\"; return false; }\n"
          "   if(projected_margin>cap+1e-8) { reason=\"capital_aggregate_margin_cap\"; return false; }\n"
          "   reason=\"approved\"; return true;\n"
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
          "   g_v42_forward_size_rejection=\"capital_invalid_risk_or_contract\";\n"
          "   ENUM_ORDER_TYPE type=(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);\n"
          "   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);\n"
          "   double maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),limit=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_LIMIT);\n"
          "   double equity=AccountInfoDouble(ACCOUNT_EQUITY);\n"
          "   if(equity<=0 || InpSizing!=SIZE_EQUITY || InpRiskPercent<=0 || minimum<=0 || step<=0 || maximum<minimum) return false;\n"
          "   double reference=NormalizeDouble(MathFloor(maximum/step+1e-9)*step,8);\n"
          "   double reference_risk=V42ForwardRiskCash(_Symbol,type,reference,s.entry,s.stop);\n"
          "   double risk_budget=equity*InpRiskPercent/100.0;\n"
          "   if(reference<minimum || reference_risk<=0 || !MathIsValidNumber(reference_risk)) return false;\n"
          "   double raw=risk_budget*reference/reference_risk;\n"
          "   if(!MathIsValidNumber(raw) || raw<minimum) { g_v42_forward_size_rejection=\"capital_minimum_volume_stop_risk\"; return false; }\n"
          "   lots=NormalizeDouble(MathFloor(MathMin(raw,maximum)/step+1e-9)*step,8);\n"
          "   if(limit>0 && lots>limit) lots=NormalizeDouble(MathFloor(limit/step+1e-9)*step,8);\n"
          "   for(int risk_try=0;risk_try<64 && lots>=minimum;risk_try++)\n"
          "   {\n"
          "      double risk=V42ForwardRiskCash(_Symbol,type,lots,s.entry,s.stop);\n"
          "      if(risk>0 && MathIsValidNumber(risk) && risk<=risk_budget+1e-8)\n"
          "      {\n"
          "         if(V3PortfolioAllowed(s.direction,s.entry,s.stop,lots)) break;\n"
          "         g_v42_forward_size_rejection=\"portfolio_aggregate_stop_risk_capacity\";\n"
          "      }\n"
          "      else g_v42_forward_size_rejection=\"capital_individual_stop_risk\";\n"
          "      lots=NormalizeDouble(MathFloor((lots-step)/step+1e-9)*step,8);\n"
          "   }\n"
          "   double checked_risk=V42ForwardRiskCash(_Symbol,type,lots,s.entry,s.stop);\n"
          "   if(lots<minimum || checked_risk<=0 || checked_risk>risk_budget+1e-8) return false;\n"
          "   if(!V3PortfolioAllowed(s.direction,s.entry,s.stop,lots))\n"
          "   { g_v42_forward_size_rejection=\"portfolio_aggregate_stop_risk_capacity\"; return false; }\n"
          "   for(int margin_try=0;margin_try<64 && lots>=minimum;margin_try++)\n"
          "   {\n"
          "      double calc=0,projected=0,capacity=0; string reason=\"\";\n"
          "      if(V42ForwardMarginCheck(type,lots,s.entry,s.stop,s.target,s.method==V3_LIMIT,calc,projected,capacity,reason)) { g_v42_forward_size_rejection=\"\"; return true; }\n"
          "      g_v42_forward_size_rejection=reason;\n"
          "      if(reason!=\"capital_aggregate_margin_or_free_margin\" && reason!=\"capital_aggregate_margin_cap\") return false;\n"
          "      if(capacity<=0 || calc<=0) return false;\n"
          "      double adjusted=NormalizeDouble(MathFloor(MathMin(lots*0.5,lots*capacity/calc)/step+1e-9)*step,8);\n"
          "      if(adjusted>=lots) adjusted=NormalizeDouble(MathFloor((lots-step)/step+1e-9)*step,8);\n"
          "      lots=adjusted;\n"
          "   }\n"
          "   if(g_v42_forward_size_rejection==\"\") g_v42_forward_size_rejection=\"capital_minimum_volume_margin\";\n"
          "   return false;\n"
          "}")
    patch(engine,"   if(!V3PortfolioAllowed(s.direction,s.entry,s.stop,lots)) return \"portfolio_exposure\";",
          "   ENUM_ORDER_TYPE risk_type=(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);\n"
          "   double margin=0,projected_margin=0,capacity=0; string margin_reason=\"\";\n"
          "   double stressed_risk=V42ForwardRiskCash(_Symbol,risk_type,lots,s.entry,s.stop);\n"
          "   if(stressed_risk<=0 || stressed_risk>AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0 ||\n"
          "      !V42ForwardMarginCheck(risk_type,lots,s.entry,s.stop,s.target,s.method==V3_LIMIT,margin,projected_margin,capacity,margin_reason))\n"
          "      return margin_reason==\"\" ? \"capital_stressed_risk_rejected\" : margin_reason;\n"
          "   if(!V3PortfolioAllowed(s.direction,s.entry,s.stop,lots)) return \"portfolio_exposure\";\n"
          "   if(!FDWrite(\"request\",\"entry_prepared\",s.model,s.regime,s.direction,s.session_id,s.origin)) return \"forward_telemetry_unavailable\";")
    patch(engine,"   if(!V3Size(s,lots)) return \"size_or_margin\";",
          "   if(!V3Size(s,lots)) { FDWrite(\"reject\",g_v42_forward_size_rejection,s.model,s.regime,s.direction,s.session_id,s.origin); return g_v42_forward_size_rejection; }")
    patch(engine,"   if(!V3Store(s,lots) || !V3BeginIntent(s.id)) return \"durable_state_unavailable\";",
          "   if(!V3Store(s,lots)) return \"durable_state_unavailable\";\n"
          "   if(!V3Save(g_v3_account+\"ForwardMarginReserve\",margin)) return \"durable_margin_reservation_unavailable\";\n"
          "   GlobalVariablesFlush();\n"
          "   if(!FDReserveMargin(margin,s.id)) { V3Save(g_v3_account+\"ForwardMarginReserve\",0); GlobalVariablesFlush(); return \"durable_margin_reservation_unavailable\"; }\n"
          "   if(!V3BeginIntent(s.id)) { V3Save(g_v3_account+\"ForwardMarginReserve\",0); FDClearMarginReserve(s.id); GlobalVariablesFlush(); return \"durable_state_unavailable\"; }")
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
    patch(directory/"ORB_V31_Management.mqh", "HistorySelect(0,TimeCurrent()+60)","HistorySelect(FDHistoryStart(),TimeCurrent()+60)")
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
        state=("artifact generation approved; final runtime approval and supervisor lease required" if artifact_only else
               ("approved plan; supervisor lease still required" if authorized else
                ("account-bound candidate; no order authority" if account_bound else "review-only; disarmed")))
        p.write_text(f"; TRB1 V4.2 experimental demo, {state}\n"+"\n".join(f"{k}={v}" for k,v in values.items())+"\n",encoding="utf-8")
    manifest=dict(no_send_diagnostics=rehearsal,strategy_baseline=STRATEGY,engineering_baseline=ENGINE,documentation_baseline=HANDOVER,
                  run_id=run,profile=("execution_capable_pending_final_activation" if artifact_only else
                                     ("approved_account_bound_pending_lease" if authorized else
                                      ("account_bound_disarmed_candidate" if account_bound else "review_only"))),
                  start_utc=plan.get("start_utc"),end_utc=plan.get("end_utc"),
                  absolute_deadline_utc=plan.get("absolute_deadline_utc"),
                  eligible_broker_days=90,maximum_duration_calendar_days=180,
                  calendar_policy=plan.get("calendar_policy"),
                  detector_mode=("independent_demo_active_pending_final_activation" if artifact_only else
                                 ("independent_demo_active_disarmed" if not authorized else "independent_demo_active_pending_lease")),
                  account_bound=account_bound,execution_authorized=authorized,armed=False,
                  approval_sha256=key, frozen_sources=pins, symbols=list(SYMBOLS),
                  artifact_generation_authorized=artifact_only,
                  artifact_generation_approval_sha256=(plan.get("artifact_generation_approval_sha256") if artifact_only else None),
                  artifact_generation_plan_sha256=(key if artifact_only else None),
                  runtime_activation_authorized=bool(permit),
                  final_activation_required=artifact_only,
                  calendar_status=plan.get("calendar_status","not_applicable"),
                  calendar_verified=plan.get("calendar_verified",False),
                  calendar_policy_binding=calendar_binding,
                  capital_risk_config_sha256=capital_hash,
                  calendar_offset_guard="fresh server wall time must match synchronized UTC and daily evidence within 90 seconds",
                  opportunity_cadence=dict(max_trades_per_session=0,signal_timeframe="M5",
                      evaluation="each eligible newly closed M5 candle",one_open_position_or_pending_per_symbol=True,
                      max_simultaneous_positions_or_pending=3),
                  safety_limits=dict(per_trade_percent_by_symbol=TRADE_RISK_PERCENT,
                      dynamic_trading_capital_percent=CAPITAL_ALLOCATION_PERCENT,
                      maximum_aggregate_margin_percent=MAX_MARGIN_UTILIZATION_PERCENT,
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
    parser.add_argument("--artifact-generation-plan",type=Path,
                        help="Compile the execution path under generation-only consent; final approval and the runtime supervisor lease remain required")
    args=parser.parse_args()
    if sum(value is not None for value in (args.approved_plan,args.disarmed_plan,args.artifact_generation_plan))>1:
        parser.error("Use exactly one plan mode.")
    path=args.output.resolve()
    if not path.is_relative_to((ROOT/".validation").resolve()):
        parser.error("Stage into a new repository .validation subdirectory.")
    path.mkdir(parents=True,exist_ok=False)
    expert,manifest=stage(path,args.mql5.resolve(),args.approved_plan,args.disarmed_plan,args.artifact_generation_plan)
    if args.artifact_generation_plan:
        shutil.copy2(args.artifact_generation_plan,path/"artifact_generation_plan.json")
    log=path/"compile.log"
    subprocess.run([str(args.editor.resolve()),f"/compile:{expert}",f"/include:{path/'MQL5'}",f"/log:{log}"],
                   timeout=90,creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=="win32" else 0,check=False)
    result=log.read_text(encoding="utf-16")
    binary=expert.with_suffix(".ex5")
    if not binary.is_file() or "0 errors, 0 warnings" not in result:
        raise RuntimeError(result[-6000:])
    fixture=path/"ORB_Forward_Capital_Margin.mq5"
    shutil.copy2(ROOT/"tests/ORB_Forward_Capital_Margin.mq5",fixture)
    fixture_log=path/"ORB_Forward_Capital_Margin.compile.log"
    subprocess.run([str(args.editor.resolve()),f"/compile:{fixture}",f"/include:{path/'MQL5'}",
                    f"/log:{fixture_log}"],timeout=90,
                   creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=="win32" else 0,check=False)
    fixture_result=fixture_log.read_text(encoding="utf-16")
    if not fixture.with_suffix(".ex5").is_file() or "0 errors, 0 warnings" not in fixture_result:
        raise RuntimeError(fixture_result[-6000:])
    sources=tuple(path.glob("ORB_*.mq5"))+tuple(path.glob("ORB_*.mqh"))
    manifest["sha256"]={item.relative_to(path).as_posix():sha256(item.read_bytes()).hexdigest()
                        for item in (expert,binary,log,fixture,fixture.with_suffix(".ex5"),fixture_log,
                                     *(path/"presets").glob("*.set"),
                                     *path.glob("TRB1_*.mqh"),*path.glob("artifact_generation_plan.json"),*sources)}
    manifest["sha256"]["tools/build_trb1_forward_demo.py"]=sha256(Path(__file__).read_bytes()).hexdigest()
    manifest["sha256"]["forward_demo/ORB_V42_Execution_Routing.mqh"]=sha256(
        (ROOT/"forward_demo/ORB_V42_Execution_Routing.mqh").read_bytes()).hexdigest()
    for relative in (
            "tools/trb1_forward_control.py", "tools/trb1_forward_collect.py",
            "tools/trb1_forward_report.py", "tools/trb1_forward_plan.py",
            "tools/trb1_calendar.py", "tools/trb1_notices.py", "tools/trb1_capital.py",
             "tools/run_trb1_v3.py", "tools/run_trb1_forward_capital_fixture.py",
            "tools/trb1_forward_daily.ps1",
            "checks/forward_demo/CAPITAL_RISK_CONFIG.json",
            "checks/forward_demo/CAPITAL_ALLOCATION_POLICY.md",
             "checks/forward_demo/CAPITAL_ALLOCATION_VALIDATION.md",
            "checks/forward_demo/CALENDAR_POLICY.md",
             "checks/forward_demo/CALENDAR_VALIDATION.md",
             "checks/forward_demo/INSTALL_RUNBOOK.md",
            "checks/forward_demo/PROTOCOL.md",
            "checks/forward_demo/APPROVAL_TEMPLATE.json"):
        artifact=ROOT/relative
        manifest["sha256"][relative]=sha256(artifact.read_bytes()).hexdigest()
    (path/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    manifest_hash=sha256((path/"manifest.json").read_bytes()).hexdigest()
    (path/"manifest.sha256").write_text(f"{manifest_hash}  manifest.json\n",encoding="ascii")
    print(result.splitlines()[-1]+"; "+fixture_result.splitlines()[-1])


if __name__=="__main__":
    main()
