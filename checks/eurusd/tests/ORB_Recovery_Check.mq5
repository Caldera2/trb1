// Test-only live-restart simulation. The strategy code is included unchanged.
// On simulated restarts, suppress only the tester's fresh-run namespace erase:
// a normal live OnInit does not erase globals. No live orders are submitted.
bool recovery_preserve_globals=false;
int RecoveryDeleteAll(const string prefix=NULL,const datetime limit=0)
{
   if(recovery_preserve_globals) return 0;
   return GlobalVariablesDeleteAll(prefix,limit);
}
#define GlobalVariablesDeleteAll RecoveryDeleteAll
#define OnInit ActualOnInit
#define OnTick ActualOnTick
#define OnDeinit ActualOnDeinit
#define OnTradeTransaction ActualOnTradeTransaction
#include "../../../ORB_EA.mq5"
#undef GlobalVariablesDeleteAll
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

int recovery_checks=0,recovery_failures=0;
bool tested_building=false,tested_open=false,tested_be=false,tested_closed=false;
bool tested_daily=false,tested_streak=false,tested_reset=false;
datetime injected_daily_day=0;
ulong observed_position=0;

void Verify(const bool pass,const string name)
{
   recovery_checks++;
   if(!pass) recovery_failures++;
   Print("RECOVERY_",pass ? "PASS " : "FAIL ",name);
}

ulong OwnedTicket()
{
   for(int i=0;i<PositionsTotal();i++)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket>0 && ManagedSelected()) return ticket;
   }
   return 0;
}

void ResetMemory()
{
   for(int i=0;i<4;i++) ZeroMemory(g_sessions[i]);
   ArrayFree(g_records); ArrayFree(g_blackouts);
   for(int i=0;i<2;i++) { g_start[i]=0; g_end[i]=0; g_cutoff[i]=0; }
   g_exit=-1;
   g_atr_handle=INVALID_HANDLE; g_daily_handle=INVALID_HANDLE; g_ema_handle=INVALID_HANDLE;
   g_atr=0; g_daily_atr=0; g_realized=0; g_baseline=0;
   g_day=0; g_bar=0; g_minute=0; g_news_expiry=0;
   g_halt=false; g_history_ok=false; g_dirty=true; g_news_ok=false;
   g_streak=0; g_halt_cause=HALT_UNKNOWN;
   g_prefix=""; g_objects=""; g_news_reason="";
}

void Reinit(const string label,const double expected_risk=-1)
{
   RefreshHistory(TimeCurrent()); UpdateSessions(TimeCurrent());
   ulong ticket=OwnedTicket();
   double risk=0,sl=0,tp=0;
   if(ticket>0)
   {
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      risk=(expected_risk>=0 ? expected_risk : Saved(PositionKey(id,"R")));
      sl=PositionGetDouble(POSITION_SL); tp=PositionGetDouble(POSITION_TP);
   }
   string prefix=g_prefix;
   double baseline=g_baseline;
   bool halt=g_halt; int cause=g_halt_cause;
   int count=SessionTrades(g_sessions[0]);
   ActualOnDeinit(REASON_REMOVE);
   ResetMemory(); recovery_preserve_globals=true;
   int result=ActualOnInit();
   recovery_preserve_globals=false;
   Verify(result==INIT_SUCCEEDED,label+": actual initialization succeeds");
   Verify(g_prefix==prefix,label+": namespace preserved");
   Verify(MathAbs(g_baseline-baseline)<0.000001,label+": daily equity baseline preserved");
   Verify(g_halt==halt && g_halt_cause==cause,label+": halt latch and reason preserved");
   Verify(SessionTrades(g_sessions[0])==count,label+": session entry count reconstructed");
   Verify(OwnedTicket()==ticket,label+": initialization does not open or close exposure");
   if(ticket>0)
   {
      Verify(RecoverPosition(ticket),label+": actual recovery succeeds");
      PositionSelectByTicket(ticket);
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      Verify(MathAbs(Saved(PositionKey(id,"R"))-risk)<SymbolInfoDouble(_Symbol,SYMBOL_POINT)*0.1,
             label+": original R preserved or restored from entry order");
      Verify(PositionGetDouble(POSITION_SL)==sl && PositionGetDouble(POSITION_TP)==tp,
             label+": existing broker protection unchanged");
   }
}

void InjectPriorHalt(const int cause)
{
   g_halt=true; g_halt_cause=cause;
   Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),cause); GlobalVariablesFlush();
   Print("RECOVERY_TEST synthetic prior halt latch cause=",cause,"; not a natural loss-threshold event");
   Reinit(cause==HALT_DAILY_LOSS ? "cached_daily_halt_with_position" : "cached_streak_halt_with_position");
   Verify(g_halt && g_halt_cause==cause,"restored latch prevents new entries");
   ActualOnTick();
   Verify(OwnedTicket()==0,"restored halt closes owned position through actual manager");
}

int OnInit()
{
   Verify(MQLInfoInteger(MQL_TESTER),"harness runs only in Strategy Tester");
   if(!MQLInfoInteger(MQL_TESTER)) return INIT_FAILED;
   return ActualOnInit();
}

void OnTick()
{
   ActualOnTick();
   MqlDateTime now; TimeToStruct(TimeCurrent(),now);
   ulong ticket=OwnedTicket();
   if(!tested_building && now.hour==8 && now.min>=10 && now.min<30 && ticket==0)
   {
      tested_building=true; Reinit("mid_range");
      Verify(g_sessions[0].state==BUILDING && !g_sessions[0].ready,"range continues building after re-init");
   }
   if(tested_daily && !tested_reset && g_day>injected_daily_day && !g_halt)
   { tested_reset=true; Verify(true,"daily reset clears yesterday's persisted halt"); }
   if(ticket>0)
   {
      RefreshHistory(TimeCurrent()); UpdateSessions(TimeCurrent());
      PositionSelectByTicket(ticket); ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      RecoverPosition(ticket);
      if(!tested_open)
      { tested_open=true; observed_position=id; Reinit("open_before_break_even"); }
      if(!tested_be && Saved(PositionKey(id,"B"))>0 &&
         PositionSelectByTicket(ticket) && PositionGetDouble(POSITION_SL)==PositionGetDouble(POSITION_PRICE_OPEN))
      {
         tested_be=true; Reinit("open_after_break_even");
         Verify(Saved(PositionKey(id,"B"))>0,"break-even latch survives re-init");
         double original_risk=Saved(PositionKey(id,"R"));
         GlobalVariableDel(Key(PositionKey(id,"R"))); GlobalVariableDel(Key(PositionKey(id,"E")));
         Reinit("position_cache_missing_after_break_even",original_risk);
         tested_daily=true; injected_daily_day=g_day; InjectPriorHalt(HALT_DAILY_LOSS);
      }
      else if(tested_daily && tested_reset && !tested_streak && g_day>injected_daily_day)
      { tested_streak=true; InjectPriorHalt(HALT_CONSECUTIVE); }
   }
   if(tested_open && !tested_closed && !PositionAlive(observed_position) && now.hour<17)
   {
      tested_closed=true; Reinit("after_closed_trade_before_session_end");
      Verify(SessionTrades(g_sessions[0])>=1,"closed-trade history prevents another entry in the session");
      Verify(g_sessions[0].state==DONE,"closed session stays done after re-init");
   }
}

void OnTradeTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result)
{ ActualOnTradeTransaction(trans,request,result); }

void OnDeinit(const int reason)
{
   Verify(tested_building && tested_open && tested_be && tested_closed && tested_daily && tested_streak && tested_reset,
          "all recovery scenarios exercised");
   PrintFormat("ORB_RECOVERY_RESULT checks=%d failures=%d building=%d open=%d after_BE=%d closed=%d daily_latch=%d streak_latch=%d next_day_reset=%d",
               recovery_checks,recovery_failures,tested_building,tested_open,tested_be,tested_closed,tested_daily,tested_streak,tested_reset);
   ActualOnDeinit(reason);
}
