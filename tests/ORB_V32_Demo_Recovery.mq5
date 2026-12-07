// Dedicated-demo fixture. Uses the production plan, portfolio checks and exit intent.
// Phase 0 opens a protected fixture, 1 observes it after relaunch, 2 closes it.
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

input int InpFixturePhase=1;
input double InpFixtureRiskPct=0.10;

ulong FixtureTicket()
{
   ulong wanted=(ulong)Saved("V32DemoSetup");
   if(wanted==0) return 0;
   for(int i=0;i<PositionsTotal();i++)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || !ManagedSelected()) continue;
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      ulong setup=V3RecordID(RecordIndex(id));
      if(setup==0) setup=V3CommentID(PositionGetString(POSITION_COMMENT));
      if(setup==wanted) return ticket;
   }
   return 0;
}
bool OpenFixture()
{
   if(PositionsTotal()>0 || OrdersTotal()>0 || Saved("V32DemoSetup")>0 ||
      V3AccountValue("Intent")>0) return false;
   MqlTick tick={};
   datetime now=TimeCurrent();
   if(!V3Quote(now,tick)) return false;
   double padding=MathMax(3*MinStopDistance(),3*(tick.ask-tick.bid));
   V3Signal plan={};
   plan.model=V3_ORB;
   plan.method=V3_MARKET;
   plan.policy=V32_LIQUIDITY;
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
   plan.first_r=1; plan.second_r=2; plan.trail_r=3;
   plan.progress_r=0.35; plan.trail_atr=1;
   double lots=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),loss=0,margin=0;
   if(!StopsValid(1,plan.stop,plan.target,tick) ||
      V32SpreadFailure(tick.ask-tick.bid,plan.entry-plan.stop,plan.target-plan.entry)!="" ||
      lots<=0 || !OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,lots,plan.entry,plan.stop,loss) ||
      loss>=0 || -loss>AccountInfoDouble(ACCOUNT_EQUITY)*InpFixtureRiskPct/100.0 ||
      !OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,lots,plan.entry,margin) ||
      margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE) ||
      !V3PortfolioAllowed(1,plan.entry,plan.stop,lots)) return false;
   if(!V3Store(plan,lots) || !V3Save(Key("V32DemoSetup"),(double)plan.id) || !V3BeginIntent(plan.id))
      return false;
   string comment="ORB|F|"+ORB_DateKey(now)+"|V"+(string)plan.id;
   bool sent=g_trade.PositionOpen(_Symbol,ORDER_TYPE_BUY,lots,plan.entry,plan.stop,plan.target,comment);
   ulong order=g_trade.ResultOrder();
   if(sent && TradeDone() && order>0 && V3Save(Key("VO"+(string)order),(double)plan.id))
   {
      V3ClearIntent();
      return true;
   }
   Print("TRB1_V32_DEMO open_retcode=",g_trade.ResultRetcode(),
         " pending reconciliation=",V3AccountValue("Intent")>0);
   return false;
}
void OnStart()
{
   if(MQLInfoInteger(MQL_TESTER) || InpEntryModel!=ENTRY_V3 || InpFixturePhase<0 || InpFixturePhase>2 ||
      InpFixtureRiskPct<=0 || InpFixtureRiskPct>0.10 || !V3TradeAllowed() ||
      !TerminalInfoInteger(TERMINAL_CONNECTED))
   { Print("TRB1_V32_DEMO dedicated connected demo required"); return; }
   if(EA_OnInit()!=INIT_SUCCEEDED) return;
   if(InpFixturePhase==0)
   {
      bool sent=false;
      if(V3TryLock())
      {
         sent=OpenFixture();
         V3Unlock();
      }
      for(int i=0;i<20 && sent && FixtureTicket()==0;i++)
      { Sleep(100); RefreshHistory(TimeCurrent()+60); }
      Print("TRB1_V32_DEMO phase=open confirmed=",FixtureTicket()>0);
   }
   else
   {
      ulong ticket=FixtureTicket();
      V3Signal plan;
      bool found=ticket>0 && V3Load((ulong)Saved("V32DemoSetup"),plan) &&
                 MathAbs(PositionGetDouble(POSITION_SL)-plan.stop)<_Point &&
                 MathAbs(PositionGetDouble(POSITION_TP)-plan.target)<_Point;
      Print("TRB1_V32_DEMO phase=recovered protection_matches=",found);
      if(ticket>0 && InpFixturePhase==2)
      {
         ulong position=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
         V3Close(ticket,position,"DEMO_FIXTURE",TimeCurrent());
         for(int i=0;i<20 && PositionSelectByTicket(ticket);i++) Sleep(100);
         bool closed=!PositionSelectByTicket(ticket);
         Print("TRB1_V32_DEMO phase=close confirmed=",closed);
         if(closed) GlobalVariableDel(Key("V32DemoSetup"));
      }
   }
   EA_OnDeinit(REASON_REMOVE);
}
