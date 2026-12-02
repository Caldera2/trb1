// Virtual positions and intercepted order requests. Run only in an isolated tester.
int be_checks=0,be_failures=0,be_requests=0,be_accepted=0;
bool be_present=true,be_reject=false,be_quote=true;
ulong be_ticket=9000000000000,be_magic=26021001;
long be_side=POSITION_TYPE_BUY;
double be_entry=1.10000,be_sl=1.09000,be_tp=1.12000,be_bid=1.10000,be_ask=1.10020;
datetime be_now=D'2026.11.10 09:00';

bool BESend(const MqlTradeRequest &request,MqlTradeResult &result)
{
   be_requests++; ZeroMemory(result);
   if(request.action!=TRADE_ACTION_SLTP) { result.retcode=TRADE_RETCODE_REJECT; return false; }
   if(be_reject) { result.retcode=TRADE_RETCODE_INVALID_STOPS; return false; }
   be_sl=request.sl; be_tp=request.tp; be_accepted++; result.retcode=TRADE_RETCODE_DONE; return true;
}
int BEPositionsTotal() { return be_present ? 1 : 0; }
ulong BEPositionTicket(const int index) { return be_present && index==0 ? be_ticket : 0; }
bool BEPositionSelect(const ulong ticket) { return be_present && ticket==be_ticket; }
double BEPositionDouble(const ENUM_POSITION_PROPERTY_DOUBLE prop)
{
   if(prop==POSITION_PRICE_OPEN) return be_entry;
   if(prop==POSITION_SL) return be_sl;
   if(prop==POSITION_TP) return be_tp;
   if(prop==POSITION_VOLUME) return 0.1;
   if(prop==POSITION_PROFIT) return 1;
   if(prop==POSITION_SWAP) return 0;
   return 0;
}
bool BEPositionDouble(const ENUM_POSITION_PROPERTY_DOUBLE prop,double &value)
{ value=BEPositionDouble(prop); return true; }
long BEPositionInteger(const ENUM_POSITION_PROPERTY_INTEGER prop)
{
   if(prop==POSITION_TICKET || prop==POSITION_IDENTIFIER) return (long)be_ticket;
   if(prop==POSITION_MAGIC) return (long)be_magic;
   if(prop==POSITION_TYPE) return be_side;
   if(prop==POSITION_TIME) return (long)(be_now-3600);
   return 0;
}
bool BEPositionInteger(const ENUM_POSITION_PROPERTY_INTEGER prop,long &value)
{ value=BEPositionInteger(prop); return true; }
string BEPositionString(const ENUM_POSITION_PROPERTY_STRING prop)
{ return prop==POSITION_SYMBOL ? _Symbol : "ORB|0|20261110"; }
bool BEPositionString(const ENUM_POSITION_PROPERTY_STRING prop,string &value)
{ value=BEPositionString(prop); return true; }
bool BETick(const string symbol,MqlTick &tick)
{
   ZeroMemory(tick); if(!be_quote) return false;
   tick.bid=be_bid; tick.ask=be_ask; tick.time=be_now; return true;
}
datetime BENow() { return be_now; }

#define OrderSend BESend
#define PositionsTotal BEPositionsTotal
#define PositionGetTicket BEPositionTicket
#define PositionSelectByTicket BEPositionSelect
#define PositionGetDouble BEPositionDouble
#define PositionGetInteger BEPositionInteger
#define PositionGetString BEPositionString
#define SymbolInfoTick BETick
#define TimeCurrent BENow
#define OnInit OriginalOnInit
#define OnTick OriginalOnTick
#define OnDeinit OriginalOnDeinit
#define OnTradeTransaction OriginalOnTradeTransaction
#include "../ORB_EA.mq5"
#undef OrderSend
#undef PositionsTotal
#undef PositionGetTicket
#undef PositionSelectByTicket
#undef PositionGetDouble
#undef PositionGetInteger
#undef PositionGetString
#undef SymbolInfoTick
#undef TimeCurrent
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

void BECheck(const bool pass,const string what)
{ be_checks++; if(!pass) be_failures++; Print("BE_RESEARCH_",pass ? "PASS " : "FAIL ",what); }
void BEReset(const bool buy)
{
   be_ticket++; be_side=buy ? POSITION_TYPE_BUY : POSITION_TYPE_SELL;
   be_present=true; be_reject=false; be_quote=true; be_requests=0; be_accepted=0;
   be_sl=buy ? 1.09000 : 1.11000; be_tp=buy ? 1.12000 : 1.08000;
   be_bid=1.10000; be_ask=1.10020; g_halt=false; g_halt_cause=HALT_UNKNOWN;
   g_history_ok=true; g_baseline=1000;
   Save(PositionKey(be_ticket,"R"),0.01); Save(PositionKey(be_ticket,"E"),(double)(be_now+3600));
}
int OnInit()
{
   g_prefix="BE_RESEARCH_"+(string)GetTickCount64()+".";
   g_trade.SetExpertMagicNumber(InpMagic); g_trade.SetDeviationInPoints(InpDeviationPoints);
   double ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   BECheck(_Symbol=="EURUSD" && ts>0,"expected symbol and tick size");
   for(int k=0;k<2;k++)
   {
      bool buy=k==0; int dir=buy ? 1 : -1; string side=buy ? "buy" : "sell";
      BEReset(buy);
      BECheck(!RiskMultipleReached(dir,be_entry+dir*(0.01-ts),be_entry,0.01,1,ts),side+" below threshold");
      BECheck(RiskMultipleReached(dir,be_entry+dir*0.01,be_entry,0.01,1,ts),side+" exact threshold");
      BECheck(RiskMultipleReached(dir,be_entry+dir*(0.01+ts),be_entry,0.01,1,ts),side+" above threshold");
      BECheck(BreakEvenPrice(dir,be_entry,0)==be_entry,side+" zero cost preserves fill");
      double buffered=BreakEvenPrice(dir,be_entry,10);
      BECheck(dir*(buffered-be_entry)+ts*1e-7>=10*_Point,side+" cost offset rounded outward");
      // The non-executable side crosses first; it must not trigger management.
      if(buy) { be_bid=1.11000-ts; be_ask=1.11020; }
      else { be_bid=1.08980; be_ask=1.09000+ts; }
      ManagePositions(be_now);
      BECheck(Saved(PositionKey(be_ticket,"B"))==0 && be_requests==0,side+" uses executable close-side quote");
      if(buy) { be_bid=1.11000; be_ask=1.11020; } else { be_ask=1.09000; be_bid=1.08980; }
      be_reject=true; ManagePositions(be_now);
      BECheck(Saved(PositionKey(be_ticket,"B"))==1 && be_accepted==0 && be_requests==1,side+" rejection leaves trigger persisted");
      BECheck(MathAbs(be_sl-(buy ? 1.09 : 1.11))<ts*0.1,side+" rejection preserves original stop");
      // Simulate restart: durable position variables survive; retry on a later tick.
      be_reject=false; be_now+=2; ManagePositions(be_now);
      double expected=BreakEvenPrice(dir,be_entry,InpBreakEvenCostPoints);
      BECheck(be_accepted==1 && MathAbs(be_sl-expected)<ts*0.1,side+" retry after simulated restart");
      be_now+=2; ManagePositions(be_now);
      BECheck(be_accepted==1,side+" no duplicate accepted break-even");
      double better=be_entry+dir*20*_Point; be_sl=better;
      be_now+=2; ManagePositions(be_now);
      BECheck(MathAbs(be_sl-better)<ts*0.1 && be_accepted==1,side+" never loosens better stop");
      BEReset(buy); be_quote=false; ManagePositions(be_now);
      BECheck(be_requests==0 && MathAbs(be_sl-(buy ? 1.09 : 1.11))<ts*0.1,side+" missing quote preserves original stop");
   }
   PrintFormat("BE_RESEARCH_RESULT checks=%d failures=%d cost_points=%.2f native_order_requests=0",be_checks,be_failures,InpBreakEvenCostPoints);
   GlobalVariablesDeleteAll(g_prefix);
   return be_failures==0 ? INIT_SUCCEEDED : INIT_FAILED;
}
void OnTick() {}
