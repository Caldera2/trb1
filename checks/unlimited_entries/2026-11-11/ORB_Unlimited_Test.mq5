// Actual EA evaluator, order reservation and session logic with virtual fills.
// All OrderSend calls, including those in Trade.mqh, are intercepted.
bool fx_position=false,fx_uncertain=false,fx_reject=false;
int fx_requests=0,fx_checks=0,fx_failures=0;
ulong fx_ticket=9100000000000,fx_magic=26021001;
double fx_entry=1.1005,fx_sl=1.099,fx_tp=1.1035,fx_volume=0.01;
datetime fx_now=D'2026.11.11 09:30';
bool FxSend(const MqlTradeRequest &request,MqlTradeResult &result)
{
   fx_requests++;ZeroMemory(result);
   if(fx_uncertain) { result.retcode=TRADE_RETCODE_TIMEOUT;return false; }
   if(fx_reject) { result.retcode=TRADE_RETCODE_INVALID_VOLUME;return false; }
   result.retcode=TRADE_RETCODE_DONE;result.price=request.price;result.volume=request.volume;
   if(request.action==TRADE_ACTION_DEAL && request.position==0)
   { fx_position=true;fx_ticket++;fx_entry=request.price;fx_sl=request.sl;fx_tp=request.tp;fx_volume=request.volume; }
   else if(request.action==TRADE_ACTION_SLTP) { fx_sl=request.sl;fx_tp=request.tp; }
   else fx_position=false;
   return true;
}
int FxPositionsTotal() { return fx_position ? 1 : 0; }
ulong FxPositionTicket(const int index) { return fx_position && index==0 ? fx_ticket : 0; }
bool FxPositionSelect(const ulong ticket) { return fx_position && ticket==fx_ticket; }
double FxPositionDouble(const ENUM_POSITION_PROPERTY_DOUBLE prop)
{
   if(prop==POSITION_PRICE_OPEN) return fx_entry;
   if(prop==POSITION_SL) return fx_sl;
   if(prop==POSITION_TP) return fx_tp;
   if(prop==POSITION_VOLUME) return fx_volume;
   if(prop==POSITION_PRICE_CURRENT) return 1.1004;
   return 0;
}
bool FxPositionDouble(const ENUM_POSITION_PROPERTY_DOUBLE prop,double &value)
{ value=FxPositionDouble(prop);return true; }
long FxPositionInteger(const ENUM_POSITION_PROPERTY_INTEGER prop)
{
   if(prop==POSITION_TICKET || prop==POSITION_IDENTIFIER) return (long)fx_ticket;
   if(prop==POSITION_MAGIC) return (long)fx_magic;
   if(prop==POSITION_TYPE) return POSITION_TYPE_BUY;
   if(prop==POSITION_TIME) return (long)(fx_now-300);
   return 0;
}
bool FxPositionInteger(const ENUM_POSITION_PROPERTY_INTEGER prop,long &value)
{ value=FxPositionInteger(prop);return true; }
string FxPositionString(const ENUM_POSITION_PROPERTY_STRING prop)
{ return prop==POSITION_SYMBOL ? _Symbol : "ORB|0|20261111"; }
bool FxPositionString(const ENUM_POSITION_PROPERTY_STRING prop,string &value)
{ value=FxPositionString(prop);return true; }
bool FxTick(const string symbol,MqlTick &tick)
{ ZeroMemory(tick);tick.bid=1.1004;tick.ask=1.1005;tick.time=fx_now;return true; }
double FxAccountDouble(const ENUM_ACCOUNT_INFO_DOUBLE prop)
{ return prop==ACCOUNT_EQUITY ? 1000 : AccountInfoDouble(prop); }
datetime FxNow() { return fx_now; }
datetime FxTime(const string symbol,const ENUM_TIMEFRAMES tf,const int shift)
{ return tf==PERIOD_M5 ? fx_now-shift*300 : iTime(symbol,tf,shift); }
int FxCopyRates(const string symbol,const ENUM_TIMEFRAMES tf,const int start,const int count,MqlRates &bars[])
{
   if(tf!=PERIOD_M5 || start!=0 || count!=3) return CopyRates(symbol,tf,start,count,bars);
   ArrayResize(bars,3);
   for(int i=0;i<3;i++) { ZeroMemory(bars[i]);bars[i].time=fx_now-i*300;bars[i].close=(i==2 ? 1.0999 : 1.1003); }
   return 3;
}
int FxCopyRates(const string symbol,const ENUM_TIMEFRAMES tf,const datetime start,const datetime end,MqlRates &bars[])
{ return CopyRates(symbol,tf,start,end,bars); }
int FxCopyBuffer(const int handle,const int buffer,const int shift,const int count,double &values[])
{ ArrayResize(values,count);for(int i=0;i<count;i++) values[i]=1.0;return count; }

#define OrderSend FxSend
#define PositionsTotal FxPositionsTotal
#define PositionGetTicket FxPositionTicket
#define PositionSelectByTicket FxPositionSelect
#define PositionGetDouble FxPositionDouble
#define PositionGetInteger FxPositionInteger
#define PositionGetString FxPositionString
#define SymbolInfoTick FxTick
#define AccountInfoDouble FxAccountDouble
#define TimeCurrent FxNow
#define iTime FxTime
#define CopyRates FxCopyRates
#define CopyBuffer FxCopyBuffer
#define OnInit UnusedActualOnInit
#define OnTick UnusedActualOnTick
#define OnDeinit UnusedActualOnDeinit
#define OnTradeTransaction UnusedActualOnTradeTransaction
#include "../../../ORB_EA.mq5"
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
#undef iTime
#undef CopyRates
#undef CopyBuffer
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

void Check(const bool pass,const string label)
{ fx_checks++;if(!pass) fx_failures++;Print("UNLIMITED_TEST_",pass ? "PASS " : "FAIL ",label); }
void Setup(const int count)
{
   fx_position=false;fx_uncertain=false;fx_reject=false;fx_requests=0;
   fx_now=D'2026.11.11 09:30';fx_magic=InpMagic;
   g_halt=false;g_halt_cause=HALT_UNKNOWN;g_history_ok=true;g_dirty=false;g_day=D'2026.11.11';g_ema_handle=123;
   for(int i=0;i<4;i++) ZeroMemory(g_sessions[i]);
   g_sessions[0].id=0;g_sessions[0].tag="ORB|0|20261111";g_sessions[0].ready=true;g_sessions[0].valid=true;
   g_sessions[0].high=1.1000;g_sessions[0].low=1.0990;g_sessions[0].trades=count;
   g_sessions[0].w.day=g_day;g_sessions[0].w.start=g_day+8*3600;g_sessions[0].w.range_end=g_day+8*3600+1800;
   g_sessions[0].w.cutoff=g_day+12*3600;g_sessions[0].w.end=g_day+17*3600;g_sessions[0].w.exit_time=g_sessions[0].w.end;
   ArrayResize(g_records,count);
   for(int i=0;i<count;i++) { ZeroMemory(g_records[i]);g_records[i].id=100000+(ulong)i;g_records[i].tag=g_sessions[0].tag; }
   Save("C"+g_sessions[0].tag,count);Save("U"+g_sessions[0].tag,0);Save("A"+g_sessions[0].tag,0);
}
void ConfirmFill()
{
   int index=ArraySize(g_records);ArrayResize(g_records,index+1);ZeroMemory(g_records[index]);
   g_records[index].id=fx_ticket;g_records[index].tag=g_sessions[0].tag;g_records[index].opened=fx_now;
   g_records[index].vin=fx_volume;
}
void OnStart()
{
   int real_positions=PositionsTotal(),real_orders=OrdersTotal();
   g_prefix="UNLIMITED_UNIT_"+(string)GetTickCount64()+".";
   g_trade.SetExpertMagicNumber(InpMagic);g_trade.SetDeviationInPoints(InpDeviationPoints);
   g_trade.SetMarginMode();g_trade.SetTypeFillingBySymbol(_Symbol);g_trade.LogLevel(LOG_LEVEL_ERRORS);
   Check(InpMaxTrades==0 && ValidateInputs(),"zero unlimited cap passes actual validation");
   Setup(1000);
   Check(SessionTrades(g_sessions[0])==1000 && !SessionEntryBlocked(g_sessions[0]),"1000 confirmed entries do not exhaust unlimited cap");
   UpdateSessions(fx_now);
   Check(g_sessions[0].state==ARMED,"session re-arms after previous trades");
   Setup(5);Evaluate(fx_now,false);
   Check(fx_requests==1 && fx_position && g_sessions[0].trades==6,"actual evaluator opens sixth protected trade on fresh signal");
   Check(fx_sl>0 && fx_tp>fx_entry && fx_volume>0,"actual entry request includes SL and TP");
   Check(SessionEntryBlocked(g_sessions[0]),"unreconciled accepted reservation blocks duplicate attempts");
   ConfirmFill();Check(!SessionEntryBlocked(g_sessions[0]),"confirmed fill releases reservation gate");
   Evaluate(fx_now,false);
   Check(fx_requests==1,"open symbol position prevents stacking");
   fx_position=false;Evaluate(fx_now,false);
   Check(fx_requests==1,"closing position within same signal bar cannot replay entry");
   Check(Saved("A"+g_sessions[0].tag)==fx_now,"attempted signal bar persisted");
   fx_now+=300;Evaluate(fx_now,false);
   Check(fx_requests==2 && fx_position && g_sessions[0].trades==7,"next fresh crossing can open seventh trade");
   Setup(0);fx_uncertain=true;Evaluate(fx_now,false);
   Check(fx_requests==1 && Saved("U"+g_sessions[0].tag)==1 && SessionEntryBlocked(g_sessions[0]),"ambiguous order blocks unlimited session independently of cap");
   Check(Saved("C"+g_sessions[0].tag)==1,"ambiguous order preserves its reservation count");
   fx_uncertain=false;fx_now+=300;Evaluate(fx_now,false);
   Check(fx_requests==1,"new bar cannot retry an ambiguous session");
   Session restored;ZeroMemory(restored);restored.tag=g_sessions[0].tag;restored.trades=SessionTrades(restored);
   Check(SessionEntryBlocked(restored),"ambiguity latch survives in-memory session reconstruction");
   ConfirmFill();restored.trades=SessionTrades(restored);
   Check(SessionEntryBlocked(restored),"later history fill does not erase explicit ambiguity halt");
   Setup(2);Save("C"+g_sessions[0].tag,3);g_sessions[0].trades=SessionTrades(g_sessions[0]);
   Check(SessionEntryBlocked(g_sessions[0]),"legacy crash reservation remains protected when lifting finite cap");
   Setup(0);fx_reject=true;Evaluate(fx_now,false);
   Check(fx_requests==1 && Saved("C"+g_sessions[0].tag)==0 && Saved("U"+g_sessions[0].tag)==0,"definite rejection releases reservation without ambiguity halt");
   fx_reject=false;fx_now+=300;Evaluate(fx_now,false);
   Check(fx_requests==2 && fx_position,"later fresh signal can enter after a definite rejection");
   Setup(3);g_halt=true;g_halt_cause=HALT_CONSECUTIVE;Evaluate(fx_now,false);
   Check(fx_requests==0,"consecutive-loss halt still blocks entries");
   Setup(3);fx_now=g_sessions[0].w.cutoff;Evaluate(fx_now,false);
   Check(fx_requests==0,"entry cutoff still blocks entries");
   Check(PositionsTotal()==real_positions && OrdersTotal()==real_orders,"real demo exposure unchanged by virtual tests");
   int file=FileOpen("ORB_Unlimited_Test.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file!=INVALID_HANDLE)
   { FileWrite(file,StringFormat("UNLIMITED_TEST_RESULT checks=%d failures=%d native_order_requests=0",fx_checks,fx_failures));FileClose(file); }
   PrintFormat("UNLIMITED_TEST_RESULT checks=%d failures=%d native_order_requests=0",fx_checks,fx_failures);
   GlobalVariablesDeleteAll(g_prefix);
}
