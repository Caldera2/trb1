// Isolated tester fixture. Native faults affect this test program only.
// Compile twice per scenario: reference source and logging source.
enum FIXTURE_FAULT { FAULT_NONE,FAULT_COPY,FAULT_BAR,FAULT_POINT,FAULT_FILL,FAULT_ATR,FAULT_QUOTE,FAULT_POSITION_RESTORE,FAULT_ORDER_RESTORE };
FIXTURE_FAULT fixture_fault=FAULT_NONE;
int fixture_sends=0,fixture_checks=0,fixture_failures=0;
bool fixture_ran=false,fixture_deadline=false;

bool FixtureOrderSend(const MqlTradeRequest &request,MqlTradeResult &result)
{ fixture_sends++; return OrderSend(request,result); }
double FixtureSymbolInfoDouble(const string symbol,const ENUM_SYMBOL_INFO_DOUBLE prop)
{ if(fixture_fault==FAULT_POINT && prop==SYMBOL_POINT) return 0; return SymbolInfoDouble(symbol,prop); }
bool FixtureSymbolInfoDouble(const string symbol,const ENUM_SYMBOL_INFO_DOUBLE prop,double &value)
{ if(fixture_fault==FAULT_POINT && prop==SYMBOL_POINT) { value=0; return true; } return SymbolInfoDouble(symbol,prop,value); }
long FixtureSymbolInfoInteger(const string symbol,const ENUM_SYMBOL_INFO_INTEGER prop)
{ if(fixture_fault==FAULT_FILL && prop==SYMBOL_FILLING_MODE) return 0; return SymbolInfoInteger(symbol,prop); }
bool FixtureSymbolInfoInteger(const string symbol,const ENUM_SYMBOL_INFO_INTEGER prop,long &value)
{ if(fixture_fault==FAULT_FILL && prop==SYMBOL_FILLING_MODE) { value=0; return true; } return SymbolInfoInteger(symbol,prop,value); }
int FixtureCopyRates(const string symbol,const ENUM_TIMEFRAMES tf,const int start,const int count,MqlRates &rates[])
{ if(fixture_fault==FAULT_COPY) { ArrayResize(rates,0); return -1; } return CopyRates(symbol,tf,start,count,rates); }
int FixtureCopyRates(const string symbol,const ENUM_TIMEFRAMES tf,const datetime start,const datetime end,MqlRates &rates[])
{ return CopyRates(symbol,tf,start,end,rates); }
datetime FixtureTime(const string symbol,const ENUM_TIMEFRAMES tf,const int shift)
{ if(fixture_fault==FAULT_BAR) return 0; return iTime(symbol,tf,shift); }
int FixtureATR(const string symbol,const ENUM_TIMEFRAMES tf,const int period)
{ if(fixture_fault==FAULT_ATR) return INVALID_HANDLE; return iATR(symbol,tf,period); }
bool FixtureTick(const string symbol,MqlTick &tick)
{ if(fixture_fault==FAULT_QUOTE) { ZeroMemory(tick); return false; } return SymbolInfoTick(symbol,tick); }
bool FixturePositionSelect(const ulong ticket)
{ if(fixture_fault==FAULT_POSITION_RESTORE) return false; return PositionSelectByTicket(ticket); }
bool FixtureOrderSelect(const ulong ticket)
{ if(fixture_fault==FAULT_ORDER_RESTORE) return false; return OrderSelect(ticket); }

#define OrderSend FixtureOrderSend
#define SymbolInfoDouble FixtureSymbolInfoDouble
#define SymbolInfoInteger FixtureSymbolInfoInteger
#define CopyRates FixtureCopyRates
#define iTime FixtureTime
#define iATR FixtureATR
#define SymbolInfoTick FixtureTick
#define PositionSelectByTicket FixturePositionSelect
#define OrderSelect FixtureOrderSelect
#define OnInit ActualOnInit
#define OnTick ActualOnTick
#define OnDeinit ActualOnDeinit
#define OnTradeTransaction ActualOnTradeTransaction
#ifdef FIXTURE_REFERENCE
#include "../before/ORB_EA.mq5"
#else
#include "../../../../ORB_EA.mq5"
#endif
#undef OrderSend
#undef SymbolInfoDouble
#undef SymbolInfoInteger
#undef CopyRates
#undef iTime
#undef iATR
#undef SymbolInfoTick
#undef PositionSelectByTicket
#undef OrderSelect
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

void Check(const bool pass,const string label)
{
   fixture_checks++; if(!pass) fixture_failures++;
   Print("LOG_FIXTURE_",pass?"PASS ":"FAIL ",label);
}
void ProbeEvaluate(const string label)
{
   int sends=fixture_sends,positions=PositionsTotal(),orders=OrdersTotal();
   Evaluate(TimeCurrent(),false); Evaluate(TimeCurrent(),false);
   Check(fixture_sends==sends && PositionsTotal()==positions && OrdersTotal()==orders,label+": no order request or exposure change");
   PrintFormat("LOG_FIXTURE_SNAPSHOT %s requests_before=%d requests_after=%d positions=%d orders=%d",label,sends,fixture_sends,PositionsTotal(),OrdersTotal());
}
ulong FixturePosition(CTrade &trade,const ulong magic,const string label)
{
   MqlTick tick; if(!SymbolInfoTick(_Symbol,tick)) { Check(false,label+": quote"); return 0; }
   trade.SetExpertMagicNumber(magic);
   if(!trade.SetTypeFillingBySymbol(_Symbol)) { Check(false,label+": filling"); return 0; }
   int sends=fixture_sends;
   bool sent=trade.PositionOpen(_Symbol,ORDER_TYPE_BUY,0.01,tick.ask,NormalizeDouble(tick.bid-0.02,_Digits),NormalizeDouble(tick.ask+0.02,_Digits),label);
   Check(sent && trade.ResultRetcode()==TRADE_RETCODE_DONE && fixture_sends==sends+1,label+": explicit protected tester fixture, request counter positive control");
   for(int i=0;i<PositionsTotal();i++)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && (ulong)PositionGetInteger(POSITION_MAGIC)==magic) return ticket;
   }
   Check(false,label+": position exists"); return 0;
}
void CloseFixture(CTrade &trade,const ulong ticket)
{ Check(trade.PositionClose(ticket) && trade.ResultRetcode()==TRADE_RETCODE_DONE,"explicit tester fixture cleanup close"); }
void ProbeInit(const FIXTURE_FAULT fault,const string label)
{
   ActualOnDeinit(REASON_REMOVE);
   g_atr_handle=INVALID_HANDLE;g_daily_handle=INVALID_HANDLE;g_ema_handle=INVALID_HANDLE;
   int sends=fixture_sends;
   fixture_fault=fault;
   int result=ActualOnInit();
   fixture_fault=FAULT_NONE;
   Check(result==INIT_FAILED && fixture_sends==sends,label+": expected init rejection with no request");
   ActualOnDeinit(REASON_REMOVE);
   g_atr_handle=INVALID_HANDLE;g_daily_handle=INVALID_HANDLE;g_ema_handle=INVALID_HANDLE;
   Check(ActualOnInit()==INIT_SUCCEEDED,label+": normal source init still succeeds");
}
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER)) return INIT_FAILED;
   return ActualOnInit();
}
void OnTick()
{
   if(!fixture_ran && TimeCurrent()>=D'2026.10.14 09:00')
   {
      fixture_ran=true;
      DailyReset(TimeCurrent());RefreshHistory(TimeCurrent());UpdateSessions(TimeCurrent());
      CTrade fixture;
#ifdef FIXTURE_PENDING
      MqlTick tick;
      if(!SymbolInfoTick(_Symbol,tick)) { Check(false,"pending fixture quote"); return; }
      fixture.SetExpertMagicNumber(InpMagic+90000);
      if(!fixture.SetTypeFillingBySymbol(_Symbol)) { Check(false,"pending fixture filling"); return; }
      double price=NormalizeDouble(tick.bid-0.03,_Digits);
      int sends=fixture_sends;
      bool sent=fixture.BuyLimit(0.01,price,_Symbol,NormalizeDouble(price-0.02,_Digits),NormalizeDouble(price+0.02,_Digits),ORDER_TIME_GTC,0,"LOG_FIXTURE_PENDING");
      Check(sent && fixture_sends==sends+1 && OrdersTotal()==1,"explicit protected pending tester fixture, request counter positive control");
      ulong order=fixture.ResultOrder();
      ProbeEvaluate("L2 pending order");
      fixture_fault=FAULT_ORDER_RESTORE;ProbeEvaluate("L2 forced order restore failure");fixture_fault=FAULT_NONE;
      Check(fixture.OrderDelete(order) && OrdersTotal()==0,"pending fixture cleanup");
#else
      ProbeInit(FAULT_POINT,"L4 invalid point");
      ProbeInit(FAULT_FILL,"L4 filling unsupported");
      ProbeInit(FAULT_ATR,"L4 indicator handle");
      fixture_fault=FAULT_COPY;ProbeEvaluate("L1 missing bars");fixture_fault=FAULT_NONE;
      fixture_fault=FAULT_BAR;ProbeEvaluate("L1 missing current bar");fixture_fault=FAULT_NONE;
      int sends=fixture_sends;
      g_halt=true;OpenTrade(g_sessions[0],1,TimeCurrent());OpenTrade(g_sessions[0],1,TimeCurrent());g_halt=false;
      Check(fixture_sends==sends,"L2 halt: no order request");
      g_history_ok=false;OpenTrade(g_sessions[0],1,TimeCurrent());OpenTrade(g_sessions[0],1,TimeCurrent());g_history_ok=true;
      Check(fixture_sends==sends,"L2 history: no order request");
      ulong ticket=FixturePosition(fixture,InpMagic+90000,"LOG_FIXTURE_OTHER");
      if(ticket==0) return;
      ProbeEvaluate("L2 other magic position");
      fixture_fault=FAULT_POSITION_RESTORE;ProbeEvaluate("L2 forced position restore failure");fixture_fault=FAULT_NONE;
      CloseFixture(fixture,ticket);
      ticket=FixturePosition(fixture,InpMagic,"LOG_FIXTURE_OWN");if(ticket==0) return;
      ProbeEvaluate("L2 own magic position");
      if(!PositionSelectByTicket(ticket)) { Check(false,"L3 own selection");return; }
      MqlTick tick;if(!SymbolInfoTick(_Symbol,tick)) { Check(false,"L3 quote");return; }
      sends=fixture_sends;
      ImproveStop(ticket,1,NormalizeDouble(tick.ask+0.01,_Digits));
      ImproveStop(ticket,1,NormalizeDouble(tick.ask+0.01,_Digits));
      Check(fixture_sends==sends,"L3 invalid stop: no order request");
      CloseFixture(fixture,ticket);
      ticket=FixturePosition(fixture,InpMagic,"LOG_FIXTURE_QUOTE");if(ticket==0) return;
      if(!PositionSelectByTicket(ticket)) { Check(false,"L3 second selection");return; }
      sends=fixture_sends;fixture_fault=FAULT_QUOTE;
      ImproveStop(ticket,1,PositionGetDouble(POSITION_PRICE_OPEN));
      ImproveStop(ticket,1,PositionGetDouble(POSITION_PRICE_OPEN));
      fixture_fault=FAULT_NONE;
      Check(fixture_sends==sends,"L3 missing quote: no order request");
      CloseFixture(fixture,ticket);
#endif
   }
#ifndef FIXTURE_PENDING
   if(fixture_ran && !fixture_deadline && TimeCurrent()>=D'2026.10.14 12:05')
   {
      fixture_deadline=true;
      int sends=fixture_sends;
      OpenTrade(g_sessions[0],1,TimeCurrent());OpenTrade(g_sessions[0],1,TimeCurrent());
      Check(fixture_sends==sends,"L2 deadline: no order request");
   }
#endif
}
void OnDeinit(const int reason)
{
   Check(fixture_ran && PositionsTotal()==0 && OrdersTotal()==0,"all fixture exposure cleaned up");
   PrintFormat("LOG_FIXTURE_RESULT checks=%d failures=%d requests=%d",fixture_checks,fixture_failures,fixture_sends);
   ActualOnDeinit(reason);
}
