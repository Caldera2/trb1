// Standalone fixture for an isolated, authorized Headway-Demo maintenance window.
// -1 verifies isolation without trading. 0 opens, 1 observes recovery, 2 closes.
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

input string InpMaintenanceRun="";  // Unique 1–8 character alphanumeric run tag
input int InpFixturePhase=1;
input double InpFixtureRiskPct=0.10;

int g_fixture_file=INVALID_HANDLE;
ulong g_fixture_ticket=0,g_fixture_position=0,g_fixture_setup=0;
double g_fixture_sl=0,g_fixture_tp=0,g_fixture_volume=0;

bool FixtureWrite(const string stage,const string status,const string details="",
                  const uint retcode=0,const ulong order=0,const ulong deal=0)
{
   uint bytes=FileWrite(g_fixture_file,TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS),
      InpMaintenanceRun,InpFixturePhase,_Symbol,(string)InpMagic,stage,status,retcode,
      (string)g_fixture_ticket,(string)g_fixture_position,(string)g_fixture_setup,
      DoubleToString(g_fixture_sl,_Digits),DoubleToString(g_fixture_tp,_Digits),
      DoubleToString(g_fixture_volume,8),(string)order,(string)deal,details);
   FileFlush(g_fixture_file);
   Print("TRB1_MAINTENANCE ",stage," ",status," ",details);
   return bytes>0;
}

bool FixtureRunValid()
{
   if(StringLen(InpMaintenanceRun)<1 || StringLen(InpMaintenanceRun)>8) return false;
   for(int i=0;i<StringLen(InpMaintenanceRun);i++)
   {
      ushort ch=StringGetCharacter(InpMaintenanceRun,i);
      if(!((ch>='A' && ch<='Z') || (ch>='a' && ch<='z') || (ch>='0' && ch<='9'))) return false;
   }
   return true;
}

string FixtureKey() { return "Maintenance."+InpMaintenanceRun; }
string FixtureEntryComment(const ulong setup) { return "ORB|D"+InpMaintenanceRun+"|V"+(string)setup; }
string FixtureExitReason() { return "M"+InpMaintenanceRun; }

bool FixtureIdentity()
{
   return !MQLInfoInteger(MQL_TESTER) && TerminalInfoInteger(TERMINAL_CONNECTED) &&
          InpV32DemoServer=="Headway-Demo" && V3TradeAllowed() && InpEntryModel==ENTRY_V3 &&
          InpV32ShadowMask==(uint)((1<<V3_MODEL_COUNT)-1) && InpV32RestrictedMask==0 &&
          InpV32ValidatedCells=="" && InpV31Fault==0 && InpMagic!=0 && InpMagic!=26021001;
}

bool FixtureChartIsolation(string &details)
{
   int charts=0,experts=0,quote_charts=0;
   for(long chart=ChartFirst();chart!=-1;chart=ChartNext(chart))
   {
      charts++;
      if(StringLen(ChartGetString(chart,CHART_EXPERT_NAME))>0) experts++;
      if(ChartSymbol(chart)=="EURUSD" && ChartPeriod(chart)==PERIOD_M5) quote_charts++;
   }
   details="charts="+(string)charts+" eas="+(string)experts+" eurusd_m5="+(string)quote_charts+
           " auto_trading="+(string)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED);
   return charts>=1 && charts<=2 && experts==0 && charts==quote_charts && _Symbol=="EURUSD" && _Period==PERIOD_M5;
}

bool FixtureMaySend()
{
   return FixtureIdentity() && MQLInfoInteger(MQL_TRADE_ALLOWED) &&
          TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) &&
          AccountInfoInteger(ACCOUNT_TRADE_EXPERT);
}

bool FixtureWaitForIdentity()
{
   for(int attempt=0;attempt<200 && !IsStopped() && !FixtureIdentity();attempt++) Sleep(200);
   if(!FixtureIdentity()) return false;
   // Startup scripts can load just before the terminal authorizes and synchronizes.
   Sleep(1200);
   return FixtureIdentity();
}

bool FixtureStorePosition()
{
   // MT5 global values are doubles. Save the two exact 32-bit parts separately.
   bool stored=V3Save(Key(FixtureKey()+".lo"),(double)(uint)g_fixture_position) &&
               V3Save(Key(FixtureKey()+".hi"),(double)(g_fixture_position>>32));
   GlobalVariablesFlush();
   return stored;
}

ulong FixtureSavedPosition()
{
   return ((ulong)Saved(FixtureKey()+".hi")<<32)|(ulong)Saved(FixtureKey()+".lo");
}

bool FixtureFindPosition()
{
   g_fixture_ticket=0;
   for(int i=0;i<PositionsTotal();i++)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || !ManagedSelected() || PositionGetInteger(POSITION_TYPE)!=POSITION_TYPE_BUY) continue;
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      if(id==0 || (g_fixture_position>0 && id!=g_fixture_position)) continue;
      if(PositionGetString(POSITION_COMMENT)!=FixtureEntryComment(g_fixture_setup) &&
         V3RecordID(RecordIndex(id))!=g_fixture_setup) continue;
      g_fixture_ticket=ticket;
      g_fixture_position=id;
      g_fixture_sl=PositionGetDouble(POSITION_SL);
      g_fixture_tp=PositionGetDouble(POSITION_TP);
      g_fixture_volume=PositionGetDouble(POSITION_VOLUME);
      return true;
   }
   return false;
}

bool FixtureProtected(const V3Signal &plan)
{
   double tolerance=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)*0.5;
   return g_fixture_sl>0 && g_fixture_tp>0 && g_fixture_volume>0 &&
          MathAbs(g_fixture_sl-plan.stop)<tolerance && MathAbs(g_fixture_tp-plan.target)<tolerance;
}

bool FixtureUnusedMagic()
{
   for(int i=0;i<HistoryOrdersTotal();i++)
   {
      ulong order=HistoryOrderGetTicket(i);
      if(order==0 || (ulong)HistoryOrderGetInteger(order,ORDER_MAGIC)==InpMagic) return false;
   }
   return true;
}

bool FixtureDealCounts(int &entries,int &exits)
{
   entries=0;
   exits=0;
   if(g_fixture_position==0 || !HistorySelectByPosition(g_fixture_position)) return false;
   for(int i=0;i<HistoryDealsTotal();i++)
   {
      ulong deal=HistoryDealGetTicket(i);
      if(deal==0 || HistoryDealGetString(deal,DEAL_SYMBOL)!=_Symbol ||
         (ulong)HistoryDealGetInteger(deal,DEAL_MAGIC)!=InpMagic) continue;
      long entry=HistoryDealGetInteger(deal,DEAL_ENTRY);
      if(entry==DEAL_ENTRY_IN) entries++;
      string comment=HistoryDealGetString(deal,DEAL_COMMENT);
      if(entry==DEAL_ENTRY_OUT && StringFind(comment,"TRB1|"+FixtureExitReason()+"|3.")==0) exits++;
   }
   return true;
}

string FixturePrepare(V3Signal &plan,const datetime now,const MqlTick &tick)
{
   double spread=tick.ask-tick.bid,tick_size=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(spread>InpMaxSpreadPoints*_Point) return "spread_points";
   // The position risk includes the spread between the executable ask and bid.
   double spread_risk=MathMax(spread/InpV3SpreadRisk,spread/(2*InpV32SpreadReward));
   double padding=MathMax(MinStopDistance(),spread_risk-spread)+tick_size;
   plan.model=V3_ORB;
   plan.mode=V32_SHADOW;
   plan.method=V3_MARKET;
   plan.policy=V32_FIXED_2R;
   plan.regime=V3_RANGE;
   plan.direction=1;
   plan.id=V3SignalID(now,V3_ORB,1);
   plan.end=now+3600;
   plan.expiry=now+60;
   plan.entry=tick.ask;
   plan.stop=PriceFloor(tick.bid-padding);
   plan.invalidation=plan.stop;
   plan.target=PriceCeil(tick.ask+2*(tick.ask-plan.stop));
   plan.eligible_target=plan.target;
   plan.first_r=1;
   plan.second_r=2;
   plan.trail_r=3;
   if(!StopsValid(1,plan.stop,plan.target,tick)) return "broker_stop_distance";
   return V32SpreadFailure(spread,plan.entry-plan.stop,plan.target-plan.entry);
}

string FixturePreflight(const V3Signal &plan,const double lots,const datetime now)
{
   if(!FixtureMaySend() || !g_history_ok || g_halt) return "permission_history_or_halt";
   if(PositionsTotal()!=0 || OrdersTotal()!=0) return "account_not_empty";
   if(V3AccountValue("Intent")>0 || Saved("V3Intent")>0) return "unreconciled_entry";
   if(!FixtureUnusedMagic()) return "magic_previously_used";
   double entry=plan.entry+(double)InpDeviationPoints*_Point;
   double cap=AccountInfoDouble(ACCOUNT_EQUITY)*InpFixtureRiskPct/100.0;
   double loss=0,margin=0;
   if(lots<=0 || cap<=0 || !OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,lots,entry,plan.stop,loss) ||
      loss>=0 || -loss>cap) return "minimum_volume_risk_cap";
   if(!OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,lots,entry,margin) ||
      margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)) return "minimum_volume_margin";
   if(!V3PortfolioAllowed(1,entry,plan.stop,lots)) return "portfolio_exposure";
   if(!V3DailyAllowed(now)) return "portfolio_daily_loss";
   return "";
}

void FixtureOpenLocked()
{
   g_fixture_setup=(ulong)Saved(FixtureKey());
   if(g_fixture_setup>0)
   {
      FixtureFindPosition();
      int entries=0,exits=0;
      bool proof=FixtureDealCounts(entries,exits);
      FixtureWrite("result","DUPLICATE_ENTRY_BLOCKED",proof ? "entry_deals="+(string)entries : "entry_history_unavailable");
      return;
   }
   datetime now=TimeCurrent();
   MqlTick tick={};
   if(!V3Quote(TimeTradeServer(),tick)) { FixtureWrite("result","BLOCKED","quote_unavailable"); return; }
   V3Signal plan={};
   string reason=FixturePrepare(plan,now,tick);
   double lots=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   if(reason=="") reason=FixturePreflight(plan,lots,now);
   if(reason!="") { FixtureWrite("result","BLOCKED",reason); return; }
   g_fixture_setup=plan.id;
   g_fixture_sl=plan.stop;
   g_fixture_tp=plan.target;
   g_fixture_volume=lots;
   string comment=FixtureEntryComment(plan.id);
   if(StringLen(comment)>31 || !V3Store(plan,lots) || !V3Save(Key(FixtureKey()),(double)plan.id))
   { FixtureWrite("result","BLOCKED","durable_plan_or_consumption_marker_unavailable"); return; }
   GlobalVariablesFlush();
   if(!FixtureWrite("entry_prepared","CONSUMED") || !FixtureMaySend() ||
      PositionsTotal()!=0 || OrdersTotal()!=0 || !V3BeginIntent(plan.id))
   { FixtureWrite("result","BLOCKED","pre_submit_isolation_or_intent_unavailable"); return; }
   bool sent=g_trade.PositionOpen(_Symbol,ORDER_TYPE_BUY,lots,plan.entry,plan.stop,plan.target,comment);
   uint code=g_trade.ResultRetcode();
   ulong order=g_trade.ResultOrder(),deal=g_trade.ResultDeal();
   FixtureWrite("entry_response",sent ? "REQUEST_SENT" : "REQUEST_FAILED","",code,order,deal);
   if(sent && TradeDone() && order>0)
   {
      if(V3Save(Key("VO"+(string)order),(double)plan.id)) V3ClearIntent();
   }
   else if(!Uncertain() && code!=0 && code!=TRADE_RETCODE_PLACED && !TradeDone()) V3ClearIntent();
   for(int i=0;i<30 && !FixtureFindPosition();i++)
   { Sleep(100); RefreshHistory(TimeCurrent()+60); }
   if(g_fixture_ticket==0 || !FixtureStorePosition() || !FixtureProtected(plan))
   { FixtureWrite("result","UNCONFIRMED","position_or_protection_unconfirmed",code,order,deal); return; }
   double actual=0;
   bool risk=OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,g_fixture_volume,PositionGetDouble(POSITION_PRICE_OPEN),
                            g_fixture_sl,actual) && actual<0 &&
             -actual<=AccountInfoDouble(ACCOUNT_EQUITY)*InpFixtureRiskPct/100.0;
   FixtureWrite("result",risk ? "OPEN_CONFIRMED" : "UNCONFIRMED",
                risk ? "protection_verified" : "actual_fill_risk_cap_unconfirmed",code,order,deal);
}

void FixtureRecoverOrClose()
{
   g_fixture_setup=(ulong)Saved(FixtureKey());
   g_fixture_position=FixtureSavedPosition();
   V3Signal plan={};
   if(!g_history_ok || !V3Load(g_fixture_setup,plan) || plan.mode!=V32_SHADOW)
   { FixtureWrite("result","BLOCKED","no_owned_durable_plan_or_history"); return; }
   if(!FixtureFindPosition())
   {
      int entries=0,exits=0;
      bool prior=FixtureDealCounts(entries,exits) && entries==1 && exits==1;
      FixtureWrite("result",InpFixturePhase==2 && prior ? "DUPLICATE_EXIT_BLOCKED" : "UNCONFIRMED",
                   prior ? "entry_deals=1 exit_deals=1" : "owned_open_position_absent");
      return;
   }
   bool protected_ok=FixtureProtected(plan);
   if(InpFixturePhase==1)
   {
      FixtureWrite("result",protected_ok ? "RECOVERED" : "UNCONFIRMED",
                   protected_ok ? "durable_plan_and_sl_tp_match" : "sl_tp_mismatch");
      return;
   }
   if(!FixtureMaySend() || PositionsTotal()!=1 || OrdersTotal()!=0 || !FixtureStorePosition())
   { FixtureWrite("result","BLOCKED","close_requires_isolated_owned_position"); return; }
   V3ReconcileIntent();
   if(!FixtureWrite("close_prepared",protected_ok ? "PROTECTED" : "PROTECTION_MISMATCH") ||
      !FixtureMaySend() || PositionsTotal()!=1 || OrdersTotal()!=0 || !FixtureFindPosition())
   { FixtureWrite("result","BLOCKED","close_pre_submit_isolation_failed"); return; }
   ulong ticket=g_fixture_ticket;
   V3Close(ticket,g_fixture_position,FixtureExitReason(),TimeCurrent());
   uint code=g_trade.ResultRetcode();
   ulong order=g_trade.ResultOrder(),deal=g_trade.ResultDeal();
   for(int i=0;i<30 && PositionSelectByTicket(ticket);i++) Sleep(100);
   int entries=0,exits=0;
   bool closed=!PositionSelectByTicket(ticket) && FixtureDealCounts(entries,exits) && entries==1 && exits==1;
   FixtureWrite("result",closed ? "CLOSE_CONFIRMED" : "UNCONFIRMED",
                "entry_deals="+(string)entries+" exit_deals="+(string)exits,code,order,deal);
}

void OnStart()
{
   if(!FixtureRunValid() || InpFixturePhase<-1 || InpFixturePhase>2)
   { Print("TRB1_MAINTENANCE invalid run tag or phase"); return; }
   string file="TRB1Ops_"+InpMaintenanceRun+"_"+(string)InpFixturePhase+".csv";
   g_fixture_file=FileOpen(file,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(g_fixture_file==INVALID_HANDLE) { Print("TRB1_MAINTENANCE journal unavailable"); return; }
   bool journal=FileSize(g_fixture_file)>0 ||
      FileWrite(g_fixture_file,"utc","run","phase","symbol","magic","stage","status","retcode",
                "ticket","position_id","setup","sl","tp","volume","order","deal","details")>0;
   if(journal && FileSeek(g_fixture_file,0,SEEK_END) && FixtureWrite("start","STARTED"))
   {
      string chart_details;
      if(!FixtureWaitForIdentity())
         FixtureWrite("result","BLOCKED","saved_demo_identity_not_ready");
      else if(!FixtureChartIsolation(chart_details))
         FixtureWrite("result","BLOCKED","running_chart_isolation_failed "+chart_details);
      else if(InpFixturePhase==-1)
         FixtureWrite("result",FixtureIdentity() && PositionsTotal()==0 && OrdersTotal()==0 ?
                      "ISOLATION_CONFIRMED" : "BLOCKED",chart_details);
      else if(!FixtureIdentity() || !MathIsValidNumber(InpFixtureRiskPct) || InpFixtureRiskPct<=0 ||
         InpFixtureRiskPct>0.10 || InpMaxSpreadPoints>40 || InpDeviationPoints>20 ||
         InpV3SpreadRisk>0.20 || InpV32SpreadReward>0.15 || InpV3PortfolioPositions>3 ||
         InpV3PortfolioRisk>2 || InpV3CurrencyRisk>1 || InpV32MetalRisk>1 || InpV3PortfolioDailyLoss>2)
         FixtureWrite("result","BLOCKED","identity_or_protection_inputs");
      else if(EA_OnInit()!=INIT_SUCCEEDED) FixtureWrite("result","BLOCKED","initialization_failed");
      else
      {
         if(InpFixturePhase!=0) FixtureRecoverOrClose();
         else if(!V3TryLock()) FixtureWrite("result","BLOCKED","portfolio_lock_unavailable");
         else { FixtureOpenLocked(); V3Unlock(); }
         EA_OnDeinit(REASON_REMOVE);
      }
   }
   FileClose(g_fixture_file);
}
