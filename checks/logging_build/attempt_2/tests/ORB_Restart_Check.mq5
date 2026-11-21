// Tester-only retained-state simulation of the actual production EA.
// Synthetic halt flags and explicit fixture trades are labelled below.
bool restart_preserve=false;
int RestartDeleteAll(const string prefix=NULL,const datetime limit=0)
{
   if(restart_preserve) return 0;
   return GlobalVariablesDeleteAll(prefix,limit);
}
#define GlobalVariablesDeleteAll RestartDeleteAll
#define OnInit ActualOnInit
#define OnTick ActualOnTick
#define OnDeinit ActualOnDeinit
#define OnTradeTransaction ActualOnTradeTransaction
#include "../../../../ORB_EA.mq5"
#undef GlobalVariablesDeleteAll
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

int restart_checks=0,restart_failures=0;
bool checked_building=false,checked_range=false,checked_open=false,checked_closed=false;
bool checked_be=false,checked_missing_cache=false,checked_after_cutoff=false,checked_time_exit=false;
bool checked_daily=false,checked_daily_flat=false,checked_daily_reset=false;
bool checked_streak=false,checked_streak_flat=false,checked_streak_reset=false;
datetime daily_day=0,streak_day=0;
ulong first_position=0,cutoff_position=0,daily_original_position=0;

void Verify(const bool pass,const string label)
{
   restart_checks++; if(!pass) restart_failures++;
   Print("RESTART_",pass?"PASS ":"FAIL ",label);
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
   g_exit=-1; g_atr_handle=INVALID_HANDLE; g_daily_handle=INVALID_HANDLE; g_ema_handle=INVALID_HANDLE;
   g_atr=0; g_daily_atr=0; g_realized=0; g_baseline=0;
   g_day=0; g_bar=0; g_minute=0; g_news_expiry=0;
   g_halt=false; g_history_ok=false; g_dirty=true; g_news_ok=false;
   g_streak=0; g_halt_cause=HALT_UNKNOWN;
   g_prefix=""; g_objects=""; g_news_reason="";
}
void Reinit(const string label,const double expected_risk=-1,const int expected_halt=-1,
            const int expected_cause=-1,const int reason=REASON_REMOVE,const bool refresh_before=true)
{
   if(refresh_before) RefreshHistory(TimeCurrent());
   UpdateSessions(TimeCurrent());
   ulong ticket=OwnedTicket();
   double risk=0,sl=0,tp=0,volume=0;
   if(ticket>0)
   {
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      risk=expected_risk>=0 ? expected_risk : Saved(PositionKey(id,"R"));
      sl=PositionGetDouble(POSITION_SL); tp=PositionGetDouble(POSITION_TP); volume=PositionGetDouble(POSITION_VOLUME);
   }
   string prefix=g_prefix; double baseline=g_baseline;
   bool halt=expected_halt<0 ? g_halt : expected_halt>0;
   int cause=expected_cause<0 ? g_halt_cause : expected_cause;
   int count=SessionTrades(g_sessions[0]);
   PrintFormat("RESTART_SIMULATION %s reason=%d retained namespace=%s",label,reason,prefix);
   ActualOnDeinit(reason); ResetMemory(); restart_preserve=true;
   int result=ActualOnInit(); restart_preserve=false;
   Verify(result==INIT_SUCCEEDED,label+": actual initialization succeeds");
   Verify(g_prefix==prefix,label+": identity namespace retained");
   Verify(MathAbs(g_baseline-baseline)<0.000001,label+": daily equity baseline retained");
   Verify(g_halt==halt && g_halt_cause==cause,label+": halt latch and cause restored");
   Verify(SessionTrades(g_sessions[0])==count,label+": session entry count reconstructed");
   Verify(OwnedTicket()==ticket,label+": initialization creates no duplicate or close");
   Verify(g_bar==iTime(_Symbol,InpSignalTF,0),label+": current signal bar marked, no attach replay");
   if(ticket>0)
   {
      Verify(RecoverPosition(ticket),label+": actual position recovery succeeds");
      PositionSelectByTicket(ticket); ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      Verify(MathAbs(Saved(PositionKey(id,"R"))-risk)<_Point*0.1,label+": original R retained/rebuilt from original entry order");
      Verify(PositionGetDouble(POSITION_SL)==sl && PositionGetDouble(POSITION_TP)==tp,label+": existing SL/TP preserved");
      Verify(PositionGetDouble(POSITION_VOLUME)==volume,label+": existing volume preserved");
   }
}
void CheckClosedDay()
{
   if(daily_day>0 && g_day==daily_day && checked_daily_flat)
   {
      if(OwnedTicket()>0) Verify(false,"daily-halt day reopened a position");
      if(!g_halt || g_halt_cause!=HALT_DAILY_LOSS) Verify(false,"daily-halt day lost its latch/cause");
   }
   if(streak_day>0 && g_day==streak_day && checked_streak_flat)
   {
      if(OwnedTicket()>0) Verify(false,"streak-halt day reopened a position");
      if(!g_halt || g_halt_cause!=HALT_CONSECUTIVE) Verify(false,"streak-halt day lost its latch/cause");
   }
}
void StreakFixture()
{
   Print("RESTART_FIXTURE three deliberately immediate losing tester round trips before the range; NOT strategy entries; inputs unchanged");
   for(int i=0;i<3;i++)
   {
      MqlTick tick; if(!SymbolInfoTick(_Symbol,tick)) { Verify(false,"fixture quotes"); return; }
      double sl=PriceFloor(tick.ask-100*_Point),tp=PriceCeil(tick.ask+200*_Point);
      bool opened=g_trade.PositionOpen(_Symbol,ORDER_TYPE_BUY,0.01,tick.ask,sl,tp,"RESTART_FIXTURE");
      Verify(opened && TradeDone(),"streak fixture protected opening accepted");
      ulong ticket=OwnedTicket(); if(ticket==0) { Verify(false,"fixture position present"); return; }
      Verify(g_trade.CloseTagged(ticket,InpDeviationPoints,"RESTART_FIXTURE") && TradeDone(),"streak fixture close accepted");
   }
   RefreshHistory(TimeCurrent());
   Verify(g_streak>=InpMaxConsecutiveLosses && g_halt && g_halt_cause==HALT_CONSECUTIVE,"actual deal history reaches unchanged streak threshold");
   GlobalVariableDel(Key("H"+ORB_DateKey(g_day))); GlobalVariableDel(Key("HC"+ORB_DateKey(g_day)));
   g_halt=false; g_halt_cause=HALT_UNKNOWN;
   Print("RESTART_FIXTURE removed only this tester instance's halt cache; actual closing deals remain for history reconstruction");
   Reinit("streak_rebuilt_from_actual_deals_after_latch_cache_loss",-1,1,HALT_CONSECUTIVE,REASON_PARAMETERS,false);
   Verify(g_streak>=InpMaxConsecutiveLosses && g_halt,"streak and halt rebuilt from actual tester deals");
   Verify(SessionTrades(g_sessions[0])==0,"streak gate tested before any strategy-session entry");
   Reinit("after_streak_halt_flat",-1,-1,-1,REASON_CLOSE);
   Verify(OwnedTicket()==0 && g_halt && Saved("H"+ORB_DateKey(g_day))>0,"flat streak halt restored and persisted");
   checked_streak=true; checked_streak_flat=true; streak_day=g_day;
}
int OnInit()
{
   Verify(MQLInfoInteger(MQL_TESTER),"harness permitted only in Strategy Tester");
   if(!MQLInfoInteger(MQL_TESTER)) return INIT_FAILED;
   return ActualOnInit();
}
void OnTick()
{
   ActualOnTick();
   MqlDateTime now; TimeToStruct(TimeCurrent(),now);
   ulong ticket=OwnedTicket();
   CheckClosedDay();
   if(!checked_building && now.hour==8 && now.min>=10 && now.min<30 && ticket==0)
   {
      checked_building=true; Reinit("mid_range",-1,-1,-1,REASON_REMOVE);
      Verify(g_sessions[0].state==BUILDING && !g_sessions[0].ready,"mid-range restart remains building");
   }
   if(checked_building && !checked_range && g_sessions[0].ready)
   {
      MqlRates bars[]; int count=CopyRates(_Symbol,PERIOD_M1,g_sessions[0].w.start,g_sessions[0].w.range_end-1,bars);
      double hi=-DBL_MAX,lo=DBL_MAX;
      for(int i=0;i<count;i++) { hi=MathMax(hi,bars[i].high); lo=MathMin(lo,bars[i].low); }
      Verify(count==30 && g_sessions[0].high==hi && g_sessions[0].low==lo,"range rebuilt from all 30 historical M1 bars after mid-range restart");
      checked_range=true;
   }
   if(checked_daily && !checked_daily_reset && g_day>daily_day && !g_halt)
   { checked_daily_reset=true; Verify(true,"next broker day clears prior daily halt"); }
   if(checked_streak && !checked_streak_reset && g_day>streak_day && !g_halt)
   { checked_streak_reset=true; Verify(true,"next broker day clears prior streak halt"); }
   if(checked_daily_reset && !checked_streak && ticket==0 && now.day_of_week>=1 && now.day_of_week<=5 && now.hour==7 && now.min>=45)
      StreakFixture();
   if(ticket>0)
   {
      RefreshHistory(TimeCurrent()); UpdateSessions(TimeCurrent()); PositionSelectByTicket(ticket);
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER); RecoverPosition(ticket);
      if(!checked_open)
      { checked_open=true; first_position=id; Reinit("open_before_BE"); }
      if(!checked_be && Saved(PositionKey(id,"B"))>0 && PositionSelectByTicket(ticket) && PositionGetDouble(POSITION_SL)==PositionGetDouble(POSITION_PRICE_OPEN))
      {
         checked_be=true; Reinit("open_after_BE",-1,-1,-1,REASON_PARAMETERS);
         Verify(Saved(PositionKey(id,"B"))>0,"break-even latch retained");
         double original=Saved(PositionKey(id,"R"));
         GlobalVariableDel(Key(PositionKey(id,"R"))); GlobalVariableDel(Key(PositionKey(id,"E")));
         Reinit("original_R_exit_cache_missing_after_BE",original);
         Verify(Saved(PositionKey(id,"B"))>0,"BE state remains set during original-risk cache recovery");
         checked_missing_cache=true;
      }
      if(!checked_after_cutoff && ORB_DateKey(g_day)=="20260901" && now.hour==13)
      {
         checked_after_cutoff=true; cutoff_position=id;
         Reinit("open_after_cutoff_before_time_exit",-1,-1,-1,REASON_CHARTCHANGE);
         Verify(Saved(PositionKey(id,"E"))==(double)(g_day+17*3600),"after-cutoff restart retains 17:00 exit");
         Verify(OwnedTicket()==ticket && TimeCurrent()>=EntryDeadline(g_sessions[0]),"position management continues after entry deadline");
      }
      if(checked_time_exit && !checked_daily && g_day>D'2026.09.01')
      {
         checked_daily=true; daily_day=g_day; daily_original_position=id;
         g_halt=true; g_halt_cause=HALT_DAILY_LOSS;
         Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),HALT_DAILY_LOSS); GlobalVariablesFlush();
         Print("RESTART_FIXTURE synthetic prior daily-equity halt; NOT a naturally reached 2% account loss");
         Reinit("daily_halt_with_owned_position"); ActualOnTick();
         Verify(OwnedTicket()==0,"restored daily halt closes owned exposure");
         Reinit("after_daily_guard_closed_flat",-1,-1,-1,REASON_CLOSE);
         Verify(g_halt && g_halt_cause==HALT_DAILY_LOSS && OwnedTicket()==0,"daily guard remains halted after flat restart");
         checked_daily_flat=true;
      }
   }
   if(checked_open && !checked_closed && !PositionAlive(first_position) && now.hour<17)
   {
      checked_closed=true; Reinit("closed_trade_before_session_end");
      Verify(SessionTrades(g_sessions[0])>=1 && g_sessions[0].state==DONE,"closed-session history prevents another strategy entry");
      // Remove only the reservation cache, retaining actual broker deal history.
      GlobalVariableDel(Key("C"+g_sessions[0].tag));
      Reinit("closed_session_reservation_missing_history_only");
      Verify(SessionTrades(g_sessions[0])>=1,"history alone restores the closed session's trade count");
   }
   if(checked_after_cutoff && !checked_time_exit && !PositionAlive(cutoff_position) && TimeCurrent()>=D'2026.09.01 17:00')
   {
      RefreshHistory(TimeCurrent()); int index=RecordIndex(cutoff_position);
      Verify(index>=0 && g_records[index].closed==D'2026.09.01 17:00',"restarted after-cutoff position closes on first 17:00 tick");
      checked_time_exit=true;
   }
}
void OnTradeTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result)
{
   ActualOnTradeTransaction(trans,request,result);
   if(trans.type!=TRADE_TRANSACTION_DEAL_ADD || trans.deal==0) return;
   if(HistoryDealGetString(trans.deal,DEAL_SYMBOL)!=_Symbol || (ulong)HistoryDealGetInteger(trans.deal,DEAL_MAGIC)!=InpMagic) return;
   if((ENUM_DEAL_ENTRY)HistoryDealGetInteger(trans.deal,DEAL_ENTRY)==DEAL_ENTRY_IN)
   {
      ulong id=(ulong)HistoryDealGetInteger(trans.deal,DEAL_POSITION_ID);
      string comment=HistoryDealGetString(trans.deal,DEAL_COMMENT);
      // Deal notifications can arrive after OnTick: exclude pre-halt entry/fixture notifications.
      if(checked_daily_flat && g_day==daily_day && id!=daily_original_position) Verify(false,"new opening deal after persisted daily halt");
      if(checked_streak_flat && g_day==streak_day && comment!="RESTART_FIXTURE") Verify(false,"new opening deal after persisted streak halt");
   }
}
void OnDeinit(const int reason)
{
   Verify(checked_building && checked_range && checked_open && checked_closed && checked_be && checked_missing_cache &&
          checked_after_cutoff && checked_time_exit && checked_daily && checked_daily_flat && checked_daily_reset &&
          checked_streak && checked_streak_flat && checked_streak_reset,"all requested retained-state scenarios exercised");
   PrintFormat("ORB_RESTART_RESULT checks=%d failures=%d building=%d range=%d open=%d closed=%d BE=%d missing_cache=%d cutoff=%d time_exit=%d daily=%d daily_flat=%d daily_reset=%d streak=%d streak_flat=%d streak_reset=%d",
      restart_checks,restart_failures,checked_building,checked_range,checked_open,checked_closed,checked_be,checked_missing_cache,
      checked_after_cutoff,checked_time_exit,checked_daily,checked_daily_flat,checked_daily_reset,checked_streak,checked_streak_flat,checked_streak_reset);
   ActualOnDeinit(reason);
}
