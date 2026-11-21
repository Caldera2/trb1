// Actual production close/management functions, with entirely virtual exposure.
// Every OrderSend in the included EA AND Trade library is intercepted below.
// No native execution API is called. Production OnInit/OnTick are never run.
int test_checks=0,test_failures=0,test_requests=0,test_modifications=0;
bool test_present=true,test_quote=true,test_requote=false;
ulong test_ticket=9000000000000,test_magic=26021001;
long test_side=POSITION_TYPE_BUY;
double test_entry=1.1,test_sl=1.09,test_tp=1.12,test_bid=1.099,test_ask=1.0992;
double test_profit=-10,test_swap=0,test_equity=1000;
datetime test_now=D'2026.11.10 19:00';

bool TestSend(const MqlTradeRequest &request,MqlTradeResult &result)
{
   test_requests++; ZeroMemory(result);
   if(request.action==TRADE_ACTION_SLTP)
   { test_modifications++; test_sl=request.sl; result.retcode=TRADE_RETCODE_DONE; return true; }
   if(test_requote)
   {
      test_requote=false; test_bid=test_entry-0.001; test_ask=test_entry-0.0008; test_profit=-10;
      result.retcode=TRADE_RETCODE_REQUOTE; return false;
   }
   test_present=false; result.retcode=TRADE_RETCODE_DONE;
   result.price=test_side==POSITION_TYPE_BUY ? test_bid : test_ask;
   return true;
}
int TestPositionsTotal() { return test_present ? 1 : 0; }
ulong TestPositionTicket(const int index) { return test_present && index==0 ? test_ticket : 0; }
bool TestPositionSelect(const ulong ticket) { return test_present && ticket==test_ticket; }
double TestPositionDouble(const ENUM_POSITION_PROPERTY_DOUBLE prop)
{
   if(prop==POSITION_PRICE_OPEN) return test_entry;
   if(prop==POSITION_SL) return test_sl;
   if(prop==POSITION_TP) return test_tp;
   if(prop==POSITION_PROFIT) return test_profit;
   if(prop==POSITION_SWAP) return test_swap;
   if(prop==POSITION_VOLUME) return 0.1;
   if(prop==POSITION_PRICE_CURRENT) return test_side==POSITION_TYPE_BUY ? test_bid : test_ask;
   return 0;
}
bool TestPositionDouble(const ENUM_POSITION_PROPERTY_DOUBLE prop,double &value)
{ value=TestPositionDouble(prop); return true; }
long TestPositionInteger(const ENUM_POSITION_PROPERTY_INTEGER prop)
{
   if(prop==POSITION_TICKET || prop==POSITION_IDENTIFIER) return (long)test_ticket;
   if(prop==POSITION_MAGIC) return (long)test_magic;
   if(prop==POSITION_TYPE) return test_side;
   if(prop==POSITION_TIME) return (long)(test_now-3600);
   return 0;
}
bool TestPositionInteger(const ENUM_POSITION_PROPERTY_INTEGER prop,long &value)
{ value=TestPositionInteger(prop); return true; }
string TestPositionString(const ENUM_POSITION_PROPERTY_STRING prop)
{ return prop==POSITION_SYMBOL ? _Symbol : "ORB|0|20261110"; }
bool TestPositionString(const ENUM_POSITION_PROPERTY_STRING prop,string &value)
{ value=TestPositionString(prop); return true; }
bool TestTick(const string symbol,MqlTick &tick)
{
   ZeroMemory(tick); if(!test_quote) return false;
   tick.bid=test_bid; tick.ask=test_ask; tick.time=test_now; return true;
}
double TestAccountDouble(const ENUM_ACCOUNT_INFO_DOUBLE prop)
{ return prop==ACCOUNT_EQUITY ? test_equity : AccountInfoDouble(prop); }
datetime TestNow() { return test_now; }

#define OrderSend TestSend
#define PositionsTotal TestPositionsTotal
#define PositionGetTicket TestPositionTicket
#define PositionSelectByTicket TestPositionSelect
#define PositionGetDouble TestPositionDouble
#define PositionGetInteger TestPositionInteger
#define PositionGetString TestPositionString
#define SymbolInfoTick TestTick
#define AccountInfoDouble TestAccountDouble
#define TimeCurrent TestNow
#define OnInit UnusedProductionOnInit
#define OnTick UnusedProductionOnTick
#define OnDeinit UnusedProductionOnDeinit
#define OnTradeTransaction UnusedProductionOnTradeTransaction
#include "../ORB_EA.mq5"
#undef OrderSend
#undef PositionsTotal
#undef PositionGetTicket
#undef PositionSelectByTicket
#undef PositionGetDouble
#undef PositionGetInteger
#undef PositionGetString
#undef SymbolInfoTick
#undef AccountInfoDouble
#undef TimeCurrent
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

void Check(const bool pass,const string label)
{
   test_checks++; if(!pass) test_failures++;
   Print("HOLD_TEST_",pass ? "PASS " : "FAIL ",label);
}
void Reset(const bool buy=true,const bool winning=false)
{
   test_ticket++; test_present=true; test_quote=true; test_requote=false;
   test_requests=0; test_modifications=0; test_magic=InpMagic;
   test_side=buy ? POSITION_TYPE_BUY : POSITION_TYPE_SELL;
   test_sl=buy ? 1.09 : 1.11; test_tp=buy ? 1.12 : 1.08;
   test_bid=winning ? 1.101 : 1.099; test_ask=test_bid+0.0002;
   if(!buy) { test_bid=winning ? 1.0988 : 1.1008; test_ask=test_bid+0.0002; }
   test_profit=winning ? 10 : -10; test_swap=0; test_equity=1000;
   g_halt=false; g_halt_cause=HALT_UNKNOWN; g_baseline=1000;
   g_day=ORB_Midnight(test_now); g_history_ok=true;
   Save("H"+ORB_DateKey(g_day),0); Save("HC"+ORB_DateKey(g_day),HALT_UNKNOWN);
   Save("E"+ORB_DateKey(g_day),1000);
   Save(PositionKey(test_ticket,"R"),0.01);
   Save(PositionKey(test_ticket,"E"),(double)(test_now+3600));
}

void OnStart()
{
   int actual_positions_before=PositionsTotal(),actual_orders_before=OrdersTotal();
   // Only unique test globals are written; the attached EAs' state is untouched.
   g_prefix="HOLD_UNIT_"+(string)GetTickCount64()+".";
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPoints);
   Check(InpHoldLosingToSL,"requested hold mode defaults on");
   for(int side=0;side<2;side++)
   {
      bool buy=side==0; string label=buy ? "BUY" : "SELL";
      Reset(buy); Check(!CloseManaged(test_ticket,"daily halt") && test_requests==0,label+" loser: no daily close request");
      Reset(buy); Check(!CloseManaged(test_ticket,"session hard time exit") && test_requests==0,label+" loser: no time close request");
      Reset(buy); Check(!CloseManaged(test_ticket,"consecutive-loss halt") && test_requests==0,label+" loser: no streak close request");
      Reset(buy); Check(!CloseManaged(test_ticket,"persisted risk halt") && test_requests==0,label+" loser: no unknown-halt close request");
      Reset(buy); Check(!CloseManaged(test_ticket,"original risk/session cannot be recovered safely") && test_requests==0,label+" protected loser: recovery close deferred");
      Reset(buy,true); Check(CloseManaged(test_ticket,"session hard time exit") && test_requests==1 && !test_present,label+" winner: original time exit still works");
      Reset(buy); test_sl=0;
      Check(CloseManaged(test_ticket,"missing mandatory hard SL") && test_requests==1 && !test_present,label+" missing SL: safety close still works");
      Reset(buy); test_equity=970; ManagePositions(test_now);
      Check(g_halt && g_halt_cause==HALT_DAILY_LOSS && test_present && test_requests==0,label+" daily limit latches without flattening loser");
      Check(Saved("H"+ORB_DateKey(g_day))==1 && Saved("HC"+ORB_DateKey(g_day))==HALT_DAILY_LOSS,label+" daily halt persisted");
      Evaluate(test_now,false); Check(test_requests==0,label+" daily halt still blocks entry evaluator");
      g_day=0; g_halt=false; g_halt_cause=HALT_UNKNOWN; DailyReset(test_now);
      ManagePositions(test_now);
      Check(g_halt && g_halt_cause==HALT_DAILY_LOSS && test_present && test_requests==0,label+" restored daily halt keeps loser open");
      Reset(buy); Save(PositionKey(test_ticket,"E"),(double)(test_now-60)); ManagePositions(test_now);
      Check(test_present && test_requests==0,label+" loser held past hard-exit time");
   }
   Reset(); test_quote=false;
   Check(!CloseManaged(test_ticket,"daily halt") && test_requests==0,"missing quote cannot trigger a protected close");
   Reset(true,true); test_ask=test_bid-0.001;
   Check(!CloseManaged(test_ticket,"daily halt") && test_requests==0,"crossed invalid quote defers close");
   Reset(true,true); test_profit=0.2; test_swap=-0.5;
   Check(!CloseManaged(test_ticket,"session hard time exit") && test_requests==0,"negative P&L including swap defers close");
   Reset(); test_bid=test_entry; test_ask=test_entry+0.0002; test_profit=0;
   Check(CloseManaged(test_ticket,"session hard time exit") && test_requests==1,"break-even position can take deferred time exit");
   Reset(true,true); test_requote=true;
   Check(!CloseManaged(test_ticket,"daily halt") && test_requests==1 && test_present,"retry rechecks loss after requote and sends no second close");
   Reset(); g_halt=true; g_halt_cause=HALT_DAILY_LOSS; test_bid=1.1102; test_ask=1.1104; test_profit=-0.1;
   ManagePositions(test_now);
   Check(test_present && Saved(PositionKey(test_ticket,"B"))==1 && test_modifications==1 && test_sl>=test_entry,
         "held position still receives break-even stop management while daily halt is active");
   Reset(); test_magic=InpMagic+1; test_sl=0; g_halt=true; ManagePositions(test_now);
   Check(test_present && test_requests==0,"other magic never managed or closed");
   int file=FileOpen("ORB_Hold_Losing_Test.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file!=INVALID_HANDLE)
   {
      FileWrite(file,StringFormat("HOLD_TEST_RESULT checks=%d failures=%d native_order_requests=0",test_checks,test_failures));
      FileWrite(file,StringFormat("LIVE_AUDIT login=%I64d demo=%s connected=%s balance=%.2f equity=%.2f positions_before=%d positions_after=%d orders_before=%d orders_after=%d",
         AccountInfoInteger(ACCOUNT_LOGIN),(string)(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO),
         (string)TerminalInfoInteger(TERMINAL_CONNECTED),AccountInfoDouble(ACCOUNT_BALANCE),AccountInfoDouble(ACCOUNT_EQUITY),
         actual_positions_before,PositionsTotal(),actual_orders_before,OrdersTotal()));
      for(long chart=ChartFirst();chart>=0;chart=ChartNext(chart))
         FileWrite(file,StringFormat("CHART id=%I64d symbol=%s period=%d expert=%s window=%I64d",chart,ChartSymbol(chart),
            (int)ChartPeriod(chart),ChartGetString(chart,CHART_EXPERT_NAME),ChartGetInteger(chart,CHART_WINDOW_HANDLE)));
      FileClose(file);
   }
   PrintFormat("HOLD_TEST_RESULT checks=%d failures=%d native_order_requests=0",test_checks,test_failures);
   GlobalVariablesDeleteAll(g_prefix);
}
