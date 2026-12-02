#property strict
#property version "1.03"
#property description "Opening Range Breakout; closed-bar signals, bounded risk and restart recovery."
#include <Trade/Trade.mqh>
#include <ORB_Common.mqh>
#include <ORB_Sizing.mqh>
#include "ORB_RecoveryGrace.mqh"
#include "ORB_ReconciliationClock.mqh"

enum ORB_BUFFER { BUFFER_POINTS=0, BUFFER_ATR=1 };
enum ORB_STOP { STOP_RANGE=0, STOP_MIDPOINT=1, STOP_ATR=2 };
enum ORB_TARGET { TARGET_R=0, TARGET_RANGE=1, TARGET_SESSION=2 };
enum ORB_TRAIL { TRAIL_OFF=0, TRAIL_ATR=1, TRAIL_RANGE=2 };
enum ORB_SIZE { SIZE_EQUITY=0, SIZE_FIXED=1 };
enum ORB_STATE { WAITING=0, BUILDING=1, ARMED=2, IN_TRADE=3, DONE=4 };
enum ORB_HALT_CAUSE { HALT_UNKNOWN=0, HALT_DAILY_LOSS=1, HALT_CONSECUTIVE=2 };

input group "01 Identity and signal"
input ulong InpMagic=26021001;                  // Unique per symbol/instance
input ENUM_TIMEFRAMES InpSignalTF=PERIOD_M5;    // Closed-candle confirmation timeframe
input bool InpTouchEntry=false;                // Optional intrabar crossing (Bid chart price)
input int InpRangeMinutes=30;                  // [5..120, step 5] exact closed M1 bars
input int InpMaxTrades=0;                      // 0=unlimited; positive=cap per session/local date
input ORB_BUFFER InpBufferMode=BUFFER_POINTS;
input double InpBufferPoints=10;               // [0..100, step 5] broker points, not pips
input int InpATRPeriod=14;                     // [7..28, step 7] signal and daily ATR
input double InpBufferATR=0.10;                // [0..0.5, step .05] closed signal ATR

input group "02 Broker clock (explicit in live AND tester)"
input int InpBrokerUTCMinutes=120;             // STANDARD offset [ -720..840 ], minutes
input ORB_DST InpBrokerDST=ORB_DST_EU;          // Verify broker's actual historical rule

input group "03 Session A"
input bool InpSessionA=true;
input ORB_ZONE InpZoneA=ORB_SERVER;            // SERVER, UTC, London or New York wall time
input string InpStartA="08:00";
input string InpEndA="17:00";
input string InpCutoffA="12:00";               // Cancel entries at this time

input group "04 Session B (optional)"
input bool InpSessionB=false;
input ORB_ZONE InpZoneB=ORB_NEW_YORK;
input string InpStartB="09:30";
input string InpEndB="16:00";
input string InpCutoffB="12:00";

input group "05 Stops, targets and management"
input ORB_STOP InpStopMode=STOP_RANGE;
input double InpStopATR=1.5;                   // [1..3, step .25]
input ORB_TARGET InpTargetMode=TARGET_R;
input double InpTargetR=2.0;                   // [1..3, step .25]
input double InpTargetRange=2.0;               // [1..3, step .25]
input bool InpBreakEven=true;
input double InpBreakEvenR=1.0;                // [.5..2, step .25]
input double InpBreakEvenCostPoints=0.0;       // Estimated cost buffer in broker points; 0 preserves entry-price BE
input bool InpPartial=false;
input double InpPartialR=1.0;                  // [.5..2, step .25]
input double InpPartialPercent=50.0;           // [10..75, step 5]
input ORB_TRAIL InpTrailing=TRAIL_OFF;
input double InpTrailATR=1.0;                  // [.5..3, step .25]
input double InpTrailRange=0.5;                // [.25..1, step .25]
input bool InpHardExit=true;
input string InpExitTime="";                  // Empty=session end; else HH:MM in each session zone
input bool InpHoldLosingToSL=true;             // Defer EA closes of protected losing positions

input group "06 Risk and execution"
input ORB_SIZE InpSizing=SIZE_EQUITY;
input double InpRiskPercent=0.5;               // [.1..1, step .1] equity at hard SL (before costs)
input double InpFixedLots=0.01;
input double InpMaxDailyLoss=0.0;              // 0=disabled; otherwise account equity drawdown percent
input int InpMaxConsecutiveLosses=3;           // [1..5, step 1] completed trades, reset next broker day
input ulong InpDeviationPoints=20;
input int InpRetries=2;                        // [0..3, step 1] additional transient attempts
input int InpRetryDelayMs=200;                 // [0..500, step 100]

input group "07 Trend, range and volatility filters"
input bool InpEMAFilter=true;
input ENUM_TIMEFRAMES InpTrendTF=PERIOD_H1;
input int InpEMAPeriod=200;                    // Keep fixed in first walk-forward
input bool InpVWAPFilter=false;                // Session M1 typical price weighted by tick volume
input bool InpRangeFilter=false;
input double InpRangeMinATR=0.05;              // Daily ATR multiples [.02...2, step .02]
input double InpRangeMaxATR=0.80;               // Daily ATR multiples [.3..1.5, step .1]
input bool InpVolatilityFilter=false;
input int InpVolatilityDays=60;                // [40..120, step 20]
input double InpVolatilityLow=10;              // Percentile [0..30, step 5]
input double InpVolatilityHigh=90;             // Percentile [70..100, step 5]

input group "08 Spread, news, weekday and gap filters"
input bool InpSpreadFilter=true;
input double InpMaxSpreadPoints=40;            // Broker points; configure for actual symbol
input bool InpNewsFilter=false;                // Enable only with working calendar/manual fallback
input int InpNewsBeforeMinutes=30;
input int InpNewsAfterMinutes=30;
input string InpNewsCurrencies="";             // Empty=symbol base/profit; else e.g. USD,EUR
input string InpManualBlackouts="";            // Server times: HH:MM-HH:MM;YYYY.MM.DD HH:MM/YYYY.MM.DD HH:MM
input bool InpWeekdayFilter=true;
input bool InpMonday=true;
input bool InpTuesday=true;
input bool InpWednesday=true;
input bool InpThursday=true;
input bool InpFriday=true;
input bool InpSaturday=false;
input bool InpSunday=false;
input bool InpGapFilter=false;
input double InpGapMaxATR=0.50;                 // Daily open vs prior close [.2..1, step .1]

input group "09 Display and diagnostics"
input int InpVerbosity=1;                      // 0=errors/risk, 1=decisions, 2=all filter passes
input bool InpPanel=true;
input bool InpPush=false;
input bool InpAlerts=false;

// ---------------- Logger ----------------
void Log(const int level,const string message)
{ if(level<=InpVerbosity) Print("ORB [",_Symbol," / ",InpMagic,"] ",message); }

bool Filter(const bool pass,const string name)
{ Log(pass ? 2 : 1,(pass ? "PASS " : "BLOCK ")+name); return pass; }

void Notify(const string message)
{
   Log(1,message);
   if(MQLInfoInteger(MQL_TESTER)) return;
   if(InpPush && !SendNotification(message)) Log(0,"SendNotification failed: "+IntegerToString(GetLastError()));
   if(InpAlerts) Alert(message);
}

// CTrade reduction with explicit position ticket, valid on hedging and netting.
// Closing deals intentionally have no new SL/TP; they reduce existing exposure.
class CORBTrade : public CTrade
{
public:
   // Same ticket-close request as CTrade::PositionClose, with an audit comment.
   bool CloseTagged(const ulong ticket,const ulong deviation,const string comment)
   {
      if(IsStopped(__FUNCTION__) || !PositionSelectByTicket(ticket)) return false;
      string symbol=PositionGetString(POSITION_SYMBOL);
      ClearStructures();
      if(!FillingCheck(symbol)) return false;
      bool buy=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
      m_request.type=(buy ? ORDER_TYPE_SELL : ORDER_TYPE_BUY);
      m_request.price=SymbolInfoDouble(symbol,buy ? SYMBOL_BID : SYMBOL_ASK);
      m_request.action=TRADE_ACTION_DEAL;
      m_request.position=ticket; m_request.symbol=symbol;
      m_request.volume=PositionGetDouble(POSITION_VOLUME); m_request.magic=m_magic;
      m_request.deviation=(deviation==ULONG_MAX ? m_deviation : deviation);
      m_request.comment=comment;
      return OrderSend(m_request,m_result);
   }

   bool Reduce(const ulong ticket,const double volume)
   {
      if(!PositionSelectByTicket(ticket) || volume<=0 || volume>=PositionGetDouble(POSITION_VOLUME)) return false;
      string symbol=PositionGetString(POSITION_SYMBOL);
      MqlTick tick; if(!SymbolInfoTick(symbol,tick)) return false;
      bool buy=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
      ClearStructures();
      m_request.action=TRADE_ACTION_DEAL;
      m_request.position=ticket; m_request.symbol=symbol; m_request.magic=m_magic;
      m_request.volume=volume; m_request.type=(buy ? ORDER_TYPE_SELL : ORDER_TYPE_BUY);
      m_request.price=(buy ? tick.bid : tick.ask); m_request.deviation=m_deviation;
      m_request.type_filling=m_type_filling; m_request.comment="ORB partial";
      if(!OrderCheck(m_request,m_check_result)) return false;
      return OrderSend(m_request,m_result);
   }
};

struct Session
{
   int id;
   ORB_Window w;
   string tag,reason;
   double high,low;
   bool ready,valid;
   int trades,touch_side;
   datetime attempt_bar;
   ORB_STATE state;
};

struct TradeRecord
{
   ulong id,order;
   datetime opened,closed;
   string tag;
   double net,vin,vout,entry_price;
};

struct Blackout { bool daily; datetime from,to; int first,last; };
CORBTrade g_trade;
Session g_sessions[4];
TradeRecord g_records[];
Blackout g_blackouts[];
int g_start[2],g_end[2],g_cutoff[2],g_exit=-1;
int g_atr_handle=INVALID_HANDLE,g_daily_handle=INVALID_HANDLE,g_ema_handle=INVALID_HANDLE;
double g_atr=0,g_daily_atr=0,g_realized=0,g_baseline=0;
datetime g_day=0,g_bar=0,g_minute=0,g_retry_bar=0;
datetime g_news_expiry=0;
bool g_halt=false,g_history_ok=false,g_dirty=true,g_news_ok=false;
bool g_recovery_waiting=false;
bool g_reconciliation_waiting=false;
ulong g_last_history_attempt_ms=0;
ulong g_history_retry_delay_ms=500;
ulong g_pending_deals[];
int g_history_limit_streak=0;
int g_streak=0;
int g_halt_cause=HALT_UNKNOWN;
string g_prefix,g_objects,g_news_reason;

string Key(const string suffix) { return g_prefix+suffix; }
double Saved(const string suffix,const double fallback=0)
{ string k=Key(suffix); return GlobalVariableCheck(k) ? GlobalVariableGet(k) : fallback; }
void Save(const string suffix,const double value) { GlobalVariableSet(Key(suffix),value); }
string PositionKey(const ulong id,const string field) { return "P"+(string)id+field; }
bool ManagedSelected()
{ return PositionGetString(POSITION_SYMBOL)==_Symbol && (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagic; }

int RecordIndex(const ulong id)
{ for(int i=0;i<ArraySize(g_records);i++) if(g_records[i].id==id) return i; return -1; }
bool RecoverPosition(const ulong ticket);
bool PositionAlive(const ulong id);
int PendingDealIndex(const ulong ticket)
{ for(int i=0;i<ArraySize(g_pending_deals);i++) if(g_pending_deals[i]==ticket) return i; return -1; }
void QueuePendingDeal(const ulong ticket)
{
   if(ticket==0 || PendingDealIndex(ticket)>=0) return;
   int n=ArraySize(g_pending_deals); ArrayResize(g_pending_deals,n+1); g_pending_deals[n]=ticket;
   Save("D"+(string)ticket,(double)ORB_ReconciliationClockMs()); GlobalVariablesFlush();
}
void RemovePendingDeal(const int index)
{
   if(index<0 || index>=ArraySize(g_pending_deals)) return;
   string key=Key("D"+(string)g_pending_deals[index]);
   if(GlobalVariableCheck(key)) GlobalVariableDel(key);
   for(int i=index;i<ArraySize(g_pending_deals)-1;i++) g_pending_deals[i]=g_pending_deals[i+1];
   ArrayResize(g_pending_deals,ArraySize(g_pending_deals)-1);
   GlobalVariablesFlush();
}
void LoadPendingDeals()
{
   ArrayResize(g_pending_deals,0);
   string root=Key("D");
   for(int i=GlobalVariablesTotal()-1;i>=0;i--)
   {
      string name=GlobalVariableName(i);
      if(StringFind(name,root)!=0) continue;
      long value=StringToInteger(StringSubstr(name,StringLen(root)));
      if(value<=0 || PendingDealIndex((ulong)value)>=0) continue;
      int n=ArraySize(g_pending_deals); ArrayResize(g_pending_deals,n+1); g_pending_deals[n]=(ulong)value;
   }
}
int SelectedHistoryDealIndex(const ulong ticket)
{
   int total=HistoryDealsTotal();
   for(int i=0;i<total;i++) if(HistoryDealGetTicket(i)==ticket) return i;
   return -1;
}
void SortPendingDealsByHistoryTime()
{
   for(int i=0;i<ArraySize(g_pending_deals)-1;i++)
      for(int j=i+1;j<ArraySize(g_pending_deals);j++)
      {
         double ti=1.0e30,tj=1.0e30; long value=0;
         int si=SelectedHistoryDealIndex(g_pending_deals[i]);
         if(si>=0 && HistoryDealGetInteger(g_pending_deals[i],DEAL_TIME_MSC,value)) ti=(double)value;
         int sj=SelectedHistoryDealIndex(g_pending_deals[j]);
         if(sj>=0 && HistoryDealGetInteger(g_pending_deals[j],DEAL_TIME_MSC,value)) tj=(double)value;
         if(tj<ti || (tj==ti && g_pending_deals[j]<g_pending_deals[i]))
         { ulong tmp=g_pending_deals[i]; g_pending_deals[i]=g_pending_deals[j]; g_pending_deals[j]=tmp; }
      }
}
bool NotifyPendingDeal(const ulong ticket,const int r,const ulong id,const ENUM_DEAL_ENTRY entry,const ENUM_DEAL_TYPE side)
{
   if(Saved("N"+(string)ticket)>0) return true;
   if(r<0) return false;
   bool alive=PositionAlive(id);
   if(alive)
   {
      bool recovered=false;
      for(int i=0;i<PositionsTotal();i++)
      {
         ulong position_ticket=PositionGetTicket(i);
         if(position_ticket>0 && ManagedSelected() && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id)
            recovered=RecoverPosition(position_ticket);
      }
      if(!recovered) return false;
   }
   else if((entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_INOUT) && g_records[r].closed==0)
      return false;
   double fill=0,volume=0,sl=0,tp=0;
   if(!HistoryDealGetDouble(ticket,DEAL_PRICE,fill) || !HistoryDealGetDouble(ticket,DEAL_VOLUME,volume) ||
      !HistoryOrderGetDouble(g_records[r].order,ORDER_SL,sl) || !HistoryOrderGetDouble(g_records[r].order,ORDER_TP,tp))
      return false;
   string action=(entry==DEAL_ENTRY_IN ? "OPEN " : (alive ? "PARTIAL CLOSE " : "CLOSE "));
   bool long_position=(entry==DEAL_ENTRY_IN ? side==DEAL_TYPE_BUY : side==DEAL_TYPE_SELL);
   string message=StringFormat("ORB %s %s%s entry=%s fill=%s SL=%s TP=%s lots=%.8f",_Symbol,action,
      long_position ? "LONG" : "SHORT",DoubleToString(g_records[r].entry_price,_Digits),
      DoubleToString(fill,_Digits),DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),volume);
   Save("N"+(string)ticket,1); GlobalVariablesFlush();
   Notify(message);
   return true;
}
bool ReconcilePendingDeals()
{
   g_reconciliation_waiting=false;
   SortPendingDealsByHistoryTime();
   bool pending=false;
   for(int i=ArraySize(g_pending_deals)-1;i>=0;i--)
   {
      ulong ticket=g_pending_deals[i];
      int selected=SelectedHistoryDealIndex(ticket);
      if(selected<0) { pending=true; continue; }
      ulong deal=HistoryDealGetTicket(selected);
      string symbol=""; long magic=0,position_value=0,entry_value=0,type_value=0;
      if(!HistoryDealGetString(deal,DEAL_SYMBOL,symbol) ||
         !HistoryDealGetInteger(deal,DEAL_MAGIC,magic) ||
         !HistoryDealGetInteger(deal,DEAL_POSITION_ID,position_value) ||
         !HistoryDealGetInteger(deal,DEAL_ENTRY,entry_value) ||
         !HistoryDealGetInteger(deal,DEAL_TYPE,type_value))
      { pending=true; continue; }
      ulong id=(ulong)position_value;
      int r=RecordIndex(id);
      if(symbol!=_Symbol || (magic!=(long)InpMagic && r<0))
      { RemovePendingDeal(i); continue; }
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)entry_value;
      ENUM_DEAL_TYPE type=(ENUM_DEAL_TYPE)type_value;
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL)
      { RemovePendingDeal(i); continue; }
      double deal_price=0,deal_volume=0,deal_profit=0,deal_swap=0,deal_commission=0,deal_fee=0;
      long deal_time_msc=0;
      double original_sl=0,original_tp=0;
      if(!HistoryDealGetDouble(deal,DEAL_PRICE,deal_price) ||
         !HistoryDealGetDouble(deal,DEAL_VOLUME,deal_volume) ||
         !HistoryDealGetDouble(deal,DEAL_PROFIT,deal_profit) ||
         !HistoryDealGetDouble(deal,DEAL_SWAP,deal_swap) ||
         !HistoryDealGetDouble(deal,DEAL_COMMISSION,deal_commission) ||
         !HistoryDealGetDouble(deal,DEAL_FEE,deal_fee) ||
         !HistoryDealGetInteger(deal,DEAL_TIME_MSC,deal_time_msc) ||
         deal_price<=0 || deal_volume<=0 || deal_time_msc<=0)
      { pending=true; continue; }
      if(r<0) { pending=true; continue; }
      if(!HistoryOrderGetDouble(g_records[r].order,ORDER_SL,original_sl) ||
         !HistoryOrderGetDouble(g_records[r].order,ORDER_TP,original_tp))
      { pending=true; continue; }
      if((entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_INOUT) && original_sl<=0)
      {
         pending=true; continue;
      }
      if(PositionAlive(id))
      {
         bool recovered=false;
         for(int p=0;p<PositionsTotal();p++)
         {
            ulong position_ticket=PositionGetTicket(p);
            if(position_ticket>0 && ManagedSelected() && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id)
               recovered=RecoverPosition(position_ticket);
         }
         if(!recovered) { pending=true; continue; }
      }
      else if((entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_INOUT) && g_records[r].closed==0)
      { pending=true; continue; }
   }
   if(pending)
   {
      g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false;
      return false;
   }
   // Send alerts only after every queued owned event is reconciled. Time-sort
   // keeps delayed OPEN/CLOSE notifications in the same order as the deals.
   for(int i=0;i<ArraySize(g_pending_deals);)
   {
      ulong ticket=g_pending_deals[i];
      int selected=SelectedHistoryDealIndex(ticket);
      if(selected<0) { pending=true; i++; continue; }
      ulong deal=HistoryDealGetTicket(selected);
      long position_value=0,entry_value=0,type_value=0;
      if(!HistoryDealGetInteger(deal,DEAL_POSITION_ID,position_value) ||
         !HistoryDealGetInteger(deal,DEAL_ENTRY,entry_value) ||
         !HistoryDealGetInteger(deal,DEAL_TYPE,type_value))
      { pending=true; i++; continue; }
      ulong id=(ulong)position_value; int r=RecordIndex(id);
      if(r<0 || !NotifyPendingDeal(ticket,r,id,(ENUM_DEAL_ENTRY)entry_value,(ENUM_DEAL_TYPE)type_value))
      { pending=true; i++; continue; }
      RemovePendingDeal(i);
   }
   if(pending)
   {
      g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false;
      return false;
   }
   return true;
}
bool HistoryRefreshDue(const ulong now_ms)
{
   return g_last_history_attempt_ms==0 || now_ms<g_last_history_attempt_ms ||
          now_ms-g_last_history_attempt_ms>=g_history_retry_delay_ms;
}
bool RefreshAndReconcile(const datetime now,const bool force=false)
{
   ulong tick_ms=ORB_ReconciliationClockMs();
   if(!force && !HistoryRefreshDue(tick_ms))
   {
      if(ArraySize(g_pending_deals)>0)
      { g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false; }
      return false;
   }
   bool selected=RefreshHistory(now);
   g_last_history_attempt_ms=ORB_ReconciliationClockMs();
   if(!selected)
   {
      g_history_retry_delay_ms=(ulong)MathMin((double)g_history_retry_delay_ms*2.0,5000.0);
      if(ArraySize(g_pending_deals)>0)
      { g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false; }
      return false;
   }
   bool reconciled=ReconcilePendingDeals();
   if(reconciled)
   {
      g_history_retry_delay_ms=500;
      if(g_history_limit_streak>0 && !g_halt)
      {
         g_halt=true; g_halt_cause=HALT_CONSECUTIVE;
         Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),g_halt_cause); GlobalVariablesFlush();
         Log(0,StringFormat("CONSECUTIVE LOSS LIMIT: streak=%d threshold=%d; halt until next broker day",g_history_limit_streak,InpMaxConsecutiveLosses));
      }
   }
   else g_history_retry_delay_ms=(ulong)MathMin((double)g_history_retry_delay_ms*2.0,5000.0);
   return reconciled;
}
bool PositionAlive(const ulong id)
{
   for(int i=0;i<PositionsTotal();i++)
      if(PositionGetTicket(i)>0 && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id) return true;
   return false;
}

// ---------------- Risk ledger / restart reconstruction ----------------
bool HistoryReadFailed(const string stage)
{
   g_history_ok=false; g_dirty=true;
   Log(0,"History snapshot incomplete at "+stage+": previous ledger retained; entries blocked");
   return false;
}
int SnapshotRecordIndex(TradeRecord &records[],const ulong id)
{ for(int i=0;i<ArraySize(records);i++) if(records[i].id==id) return i; return -1; }
bool RefreshHistory(const datetime now)
{
   if(!HistorySelect(0,now)) return HistoryReadFailed("selection");
   TradeRecord records[];
   double realized=0;
   int streak=0,limit_streak=0;
   int total=HistoryDealsTotal();
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      string symbol=""; long magic=0,entry_value=0,type_value=0;
      if(d==0 || !HistoryDealGetString(d,DEAL_SYMBOL,symbol)) return HistoryReadFailed("deal symbol");
      if(symbol!=_Symbol) continue;
      if(!HistoryDealGetInteger(d,DEAL_MAGIC,magic)) return HistoryReadFailed("deal magic");
      if((ulong)magic!=InpMagic) continue;
      if(!HistoryDealGetInteger(d,DEAL_ENTRY,entry_value) || !HistoryDealGetInteger(d,DEAL_TYPE,type_value))
         return HistoryReadFailed("entry type");
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)entry_value;
      ENUM_DEAL_TYPE type=(ENUM_DEAL_TYPE)type_value;
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) continue;
      if(entry!=DEAL_ENTRY_IN && entry!=DEAL_ENTRY_INOUT) continue;
      long id_value=0,order_value=0,opened_value=0;
      string tag="";
      if(!HistoryDealGetInteger(d,DEAL_POSITION_ID,id_value) || id_value<=0 ||
         !HistoryDealGetInteger(d,DEAL_ORDER,order_value) || order_value<=0 ||
         !HistoryDealGetInteger(d,DEAL_TIME,opened_value) || opened_value<=0 ||
         !HistoryDealGetString(d,DEAL_COMMENT,tag)) return HistoryReadFailed("entry identity");
      ulong id=(ulong)id_value;
      if(SnapshotRecordIndex(records,id)>=0) continue;
      if(StringFind(tag,"ORB|")!=0 && !HistoryOrderGetString((ulong)order_value,ORDER_COMMENT,tag))
         return HistoryReadFailed("entry order comment");
      int n=ArraySize(records);
      if(ArrayResize(records,n+1)!=n+1) return HistoryReadFailed("entry allocation");
      ZeroMemory(records[n]);
      records[n].id=id; records[n].order=(ulong)order_value;
      records[n].opened=(datetime)opened_value; records[n].tag=tag;
   }
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      long id_value=0;
      if(d==0 || !HistoryDealGetInteger(d,DEAL_POSITION_ID,id_value)) return HistoryReadFailed("deal position");
      int n=SnapshotRecordIndex(records,(ulong)id_value);
      if(n<0) continue; // Include manual/broker closing deals of an owned position.
      double profit=0,swap=0,commission=0,fee=0,volume=0,price=0;
      long time_value=0,entry_value=0;
      if(!HistoryDealGetDouble(d,DEAL_PROFIT,profit) || !MathIsValidNumber(profit) ||
         !HistoryDealGetDouble(d,DEAL_SWAP,swap) || !MathIsValidNumber(swap) ||
         !HistoryDealGetDouble(d,DEAL_COMMISSION,commission) || !MathIsValidNumber(commission) ||
         !HistoryDealGetDouble(d,DEAL_FEE,fee) || !MathIsValidNumber(fee) ||
         !HistoryDealGetInteger(d,DEAL_TIME,time_value) || time_value<=0 ||
         !HistoryDealGetInteger(d,DEAL_ENTRY,entry_value)) return HistoryReadFailed("owned deal values");
      double money=profit+swap+commission+fee;
      if(!MathIsValidNumber(money)) return HistoryReadFailed("owned deal total");
      records[n].net+=money;
      datetime t=(datetime)time_value;
      if(t>=g_day) realized+=money;
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)entry_value;
      if(entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY)
      {
         if(!HistoryDealGetDouble(d,DEAL_VOLUME,volume) || !MathIsValidNumber(volume) || volume<=0)
            return HistoryReadFailed("owned deal volume");
      }
      if(entry==DEAL_ENTRY_IN)
      {
         if(!HistoryDealGetDouble(d,DEAL_PRICE,price) || !MathIsValidNumber(price) || price<=0)
            return HistoryReadFailed("entry price");
         records[n].vin+=volume;
         records[n].entry_price+=price*volume;
      }
      if(entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY)
      { records[n].vout+=volume; records[n].closed=(datetime)MathMax((double)records[n].closed,(double)t); }
   }
   for(int i=0;i<ArraySize(records);i++)
   {
      if(records[i].vin>0) records[i].entry_price/=records[i].vin;
      if(!MathIsValidNumber(records[i].net) || !MathIsValidNumber(records[i].entry_price) ||
         !MathIsValidNumber(records[i].vin) || !MathIsValidNumber(records[i].vout))
         return HistoryReadFailed("record totals");
   }
   if(!MathIsValidNumber(realized)) return HistoryReadFailed("realized total");
   // Sort completed round trips by final close time, including partial-close P&L.
   datetime times[]; double profits[]; int count=0;
   for(int i=0;i<ArraySize(records);i++)
   {
      if(records[i].closed<g_day || PositionAlive(records[i].id)) continue;
      if(ArrayResize(times,count+1)!=count+1 || ArrayResize(profits,count+1)!=count+1)
         return HistoryReadFailed("streak allocation");
      int j=count;
      while(j>0 && times[j-1]>records[i].closed)
      { times[j]=times[j-1]; profits[j]=profits[j-1]; j--; }
      times[j]=records[i].closed; profits[j]=records[i].net; count++;
   }
   for(int i=0;i<count;i++)
   {
      if(profits[i]<-0.0000001) streak++; else streak=0;
      if(streak>=InpMaxConsecutiveLosses && limit_streak==0) limit_streak=streak;
   }
   // Swap only after every required read and calculation succeeded. A failed
   // snapshot cannot erase the previous ledger or persist an incorrect halt.
   if(!ArraySwap(g_records,records)) return HistoryReadFailed("ledger commit");
   g_realized=realized; g_streak=streak; g_history_limit_streak=limit_streak;
   g_history_ok=true; g_dirty=false; return true;
}

void ClearDisabledDailyHalt()
{
   if(InpMaxDailyLoss>0 || !g_halt || g_halt_cause!=HALT_DAILY_LOSS) return;
   g_halt=false; g_halt_cause=HALT_UNKNOWN;
   string date=ORB_DateKey(g_day);
   Save("H"+date,0); Save("HC"+date,HALT_UNKNOWN); GlobalVariablesFlush();
   Log(0,"Daily equity loss limit disabled: cleared its saved halt; other limits and session counts retained");
}

void DailyReset(const datetime now)
{
   datetime day=ORB_Midnight(now);
   if(day==g_day) return;
   g_day=day;
   string date=ORB_DateKey(day);
   g_baseline=Saved("E"+date,0);
   if(g_baseline<=0)
   { g_baseline=AccountInfoDouble(ACCOUNT_EQUITY); Save("E"+date,g_baseline); GlobalVariablesFlush(); }
   g_halt=(Saved("H"+date)>0); g_halt_cause=(int)Saved("HC"+date,HALT_UNKNOWN);
   ClearDisabledDailyHalt();
   g_streak=0; g_dirty=true;
   Log(1,StringFormat("Broker day %s equity baseline %.2f",date,g_baseline));
}

// ---------------- Session / Range ----------------
bool Enabled(const int id) { return id==0 ? InpSessionA : InpSessionB; }
ORB_ZONE Zone(const int id) { return id==0 ? InpZoneA : InpZoneB; }
datetime EntryDeadline(const Session &s)
{ return InpHardExit ? (datetime)MathMin(s.w.cutoff,s.w.exit_time) : s.w.cutoff; }

int ConfirmedSessionTrades(const Session &s)
{
   int count=0;
   for(int i=0;i<ArraySize(g_records);i++)
   {
      bool tag=(StringFind(g_records[i].tag,s.tag)==0);
      bool fallback=(StringFind(g_records[i].tag,"ORB|")!=0 &&
                     g_records[i].opened>=s.w.range_end && g_records[i].opened<s.w.cutoff);
      if(tag || fallback) count++;
   }
   return count;
}

int SessionTrades(const Session &s)
{ return MathMax(ConfirmedSessionTrades(s),(int)Saved("C"+s.tag)); }

bool SessionEntryBlocked(const Session &s)
{
   if(InpMaxTrades>0 && s.trades>=InpMaxTrades) return true;
   if(Saved("U"+s.tag)>0) return true;
   // A crash may leave a reservation before any fill is present in history.
   // Do not bypass that protection when a finite count cap is removed.
   return Saved("C"+s.tag)>ConfirmedSessionTrades(s);
}

int SessionIndex(const string tag,const datetime opened)
{
   for(int i=0;i<4;i++)
      if(g_sessions[i].valid && (StringFind(tag,g_sessions[i].tag)==0 ||
         (StringFind(tag,"ORB|")!=0 && opened>=g_sessions[i].w.range_end && opened<g_sessions[i].w.cutoff))) return i;
   return -1;
}

void UpdateSessions(const datetime now)
{
   for(int id=0;id<2;id++)
   {
      datetime local=ORB_LocalNow(now,Zone(id),InpBrokerUTCMinutes,InpBrokerDST);
      for(int back=0;back<2;back++)
      {
         int i=id*2+back;
         datetime day=ORB_Midnight(local)-back*86400;
         string tag="ORB|"+IntegerToString(id)+"|"+ORB_DateKey(day);
         if(g_sessions[i].tag!=tag)
         {
            ZeroMemory(g_sessions[i]);
            g_sessions[i].id=id; g_sessions[i].tag=tag;
            g_sessions[i].touch_side=99; // First tick establishes touch crossing baseline.
            g_sessions[i].valid=Enabled(id) && ORB_MakeWindow(day,Zone(id),InpBrokerUTCMinutes,InpBrokerDST,
                      g_start[id],g_end[id],g_cutoff[id],InpRangeMinutes,g_exit,g_sessions[i].w);
            g_sessions[i].attempt_bar=(datetime)Saved("A"+tag);
            if(Enabled(id) && !g_sessions[i].valid) Log(0,tag+" invalid schedule/DST transition: skipped");
         }
         if(!g_sessions[i].valid) continue;
         g_sessions[i].trades=SessionTrades(g_sessions[i]);
         if(!g_sessions[i].ready && now>=g_sessions[i].w.range_end && now<g_sessions[i].w.end)
         {
            int bars=0; string reason="";
            if(ORB_Range(_Symbol,g_sessions[i].w.start,g_sessions[i].w.range_end,
                         g_sessions[i].high,g_sessions[i].low,bars,reason))
            {
               g_sessions[i].ready=true;
               Log(1,StringFormat("%s range high=%s low=%s server [%s,%s)",tag,
                   DoubleToString(g_sessions[i].high,_Digits),DoubleToString(g_sessions[i].low,_Digits),
                   TimeToString(g_sessions[i].w.start,TIME_DATE|TIME_MINUTES),
                   TimeToString(g_sessions[i].w.range_end,TIME_DATE|TIME_MINUTES)));
            }
            else if(g_sessions[i].reason!=reason) { Log(1,tag+" "+reason); g_sessions[i].reason=reason; }
         }
         bool in_trade=false;
         for(int p=0;p<PositionsTotal();p++)
            if(PositionGetTicket(p)>0 && ManagedSelected() &&
               SessionIndex(PositionGetString(POSITION_COMMENT),(datetime)PositionGetInteger(POSITION_TIME))==i) in_trade=true;
         if(in_trade) g_sessions[i].state=IN_TRADE;
         else if(now>=EntryDeadline(g_sessions[i]) || SessionEntryBlocked(g_sessions[i]) || g_halt) g_sessions[i].state=DONE;
         else if(now<g_sessions[i].w.start) g_sessions[i].state=WAITING;
         else if(now<g_sessions[i].w.range_end || !g_sessions[i].ready) g_sessions[i].state=BUILDING;
         else g_sessions[i].state=ARMED;
      }
   }
}

bool BufferValue(const int handle,const int shift,double &value)
{
   double data[1];
   if(handle==INVALID_HANDLE || CopyBuffer(handle,0,shift,1,data)!=1 ||
      !MathIsValidNumber(data[0]) || data[0]==EMPTY_VALUE || data[0]<=0) return false;
   value=data[0]; return true;
}

void UpdateIndicators()
{
   if(!BufferValue(g_atr_handle,1,g_atr)) g_atr=0;
   if(!BufferValue(g_daily_handle,1,g_daily_atr)) g_daily_atr=0;
}

// ---------------- Filters ----------------
bool ParseBlackouts()
{
   ArrayResize(g_blackouts,0);
   if(InpManualBlackouts=="") return true;
   string items[]; int n=StringSplit(InpManualBlackouts,';',items);
   for(int i=0;i<n;i++)
   {
      string item=items[i]; StringTrimLeft(item); StringTrimRight(item);
      Blackout b; ZeroMemory(b);
      int split=StringFind(item,"/");
      if(split>=0)
      {
         string a=StringSubstr(item,0,split),z=StringSubstr(item,split+1);
         StringTrimRight(a); StringTrimLeft(z);
         b.from=StringToTime(a); b.to=StringToTime(z); b.daily=false;
         if(StringLen(a)!=16 || StringLen(z)!=16 || b.from<=0 || b.to<=b.from ||
            TimeToString(b.from,TIME_DATE|TIME_MINUTES)!=a || TimeToString(b.to,TIME_DATE|TIME_MINUTES)!=z) return false;
      }
      else
      {
         if(StringLen(item)!=11 || StringSubstr(item,5,1)!="-" ||
            !ORB_HHMM(StringSubstr(item,0,5),b.first) || !ORB_HHMM(StringSubstr(item,6,5),b.last) || b.first==b.last) return false;
         b.daily=true;
      }
      int k=ArraySize(g_blackouts); ArrayResize(g_blackouts,k+1); g_blackouts[k]=b;
   }
   return true;
}

bool ManualBlocked(const datetime now)
{
   MqlDateTime d; TimeToStruct(now,d); int m=d.hour*60+d.min;
   for(int i=0;i<ArraySize(g_blackouts);i++)
   {
      if(!g_blackouts[i].daily && now>=g_blackouts[i].from && now<g_blackouts[i].to) return true;
      if(g_blackouts[i].daily)
      {
         int a=g_blackouts[i].first,b=g_blackouts[i].last;
         if(a<b ? (m>=a && m<b) : (m>=a || m<b)) return true;
      }
   }
   return false;
}

bool NewsAllowed(const datetime now)
{
   if(!InpNewsFilter) return true;
   if(ManualBlocked(now)) return Filter(false,"manual news blackout");
   if(now<g_news_expiry) return Filter(g_news_ok,g_news_reason);
   g_news_expiry=now+60;
   string currencies=InpNewsCurrencies;
   if(currencies=="") currencies=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE)+","+SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT);
   string codes[]; int count=StringSplit(currencies,',',codes);
   bool available=!MQLInfoInteger(MQL_TESTER),blocked=false;
   for(int i=0;i<count && available;i++)
   {
      StringTrimLeft(codes[i]); StringTrimRight(codes[i]);
      MqlCalendarValue values[];
      ResetLastError();
      int n=CalendarValueHistory(values,now-InpNewsAfterMinutes*60,now+InpNewsBeforeMinutes*60+60,NULL,codes[i]);
      if(n<0) { available=false; break; }
      for(int j=0;j<n;j++)
      {
         MqlCalendarEvent event;
         if(!CalendarEventById(values[j].event_id,event)) { available=false; break; }
         if(event.importance==CALENDAR_IMPORTANCE_HIGH &&
            now>=values[j].time-InpNewsBeforeMinutes*60 && now<=values[j].time+InpNewsAfterMinutes*60+60) blocked=true;
      }
   }
   g_news_ok=available ? !blocked : ArraySize(g_blackouts)>0;
   g_news_reason=available ? "high-impact calendar window" :
                  (g_news_ok ? "calendar unavailable: manual blackout fallback" : "calendar unavailable and no manual fallback");
   return Filter(g_news_ok,g_news_reason);
}

bool WeekdayAllowed(const datetime day)
{
   MqlDateTime d; TimeToStruct(day,d);
   switch(d.day_of_week)
   {
      case 0: return InpSunday; case 1: return InpMonday; case 2: return InpTuesday;
      case 3: return InpWednesday; case 4: return InpThursday; case 5: return InpFriday; case 6: return InpSaturday;
   }
   return false;
}

double Percentile(double &values[],const double percent)
{
   int n=ArraySize(values); double index=(n-1)*percent/100.0;
   int lower=(int)MathFloor(index),upper=(int)MathCeil(index);
   return values[lower]+(values[upper]-values[lower])*(index-lower);
}

bool EntryFilters(const Session &s,const int direction,const double reference,const datetime now)
{
   if(InpWeekdayFilter && !Filter(WeekdayAllowed(s.w.day),"session weekday")) return false;
   MqlTick tick; if(!SymbolInfoTick(_Symbol,tick)) return Filter(false,"quotes unavailable");
   double spread=(tick.ask-tick.bid)/_Point;
   if(InpSpreadFilter && !Filter(spread<=InpMaxSpreadPoints,
      StringFormat("spread points actual=%.2f max=%.2f",spread,InpMaxSpreadPoints))) return false;
   if(!NewsAllowed(now)) return false;
   if(InpEMAFilter)
   {
      double ema=0;
      if(!BufferValue(g_ema_handle,1,ema)) return Filter(false,"EMA history unavailable");
      if(!Filter(direction*(reference-ema)>0,"closed higher-timeframe EMA")) return false;
   }
   if(InpVWAPFilter)
   {
      datetime end=now/60*60;
      MqlRates bars[]; ArraySetAsSeries(bars,false);
      int n=CopyRates(_Symbol,PERIOD_M1,s.w.start,end-1,bars);
      if(n!=(end-s.w.start)/60 || n<=0) return Filter(false,"VWAP M1 coverage incomplete");
      double pv=0,volume=0;
      for(int i=0;i<n;i++)
      {
         if(bars[i].time!=s.w.start+i*60) return Filter(false,"VWAP M1 coverage gap");
         double v=(double)bars[i].tick_volume; pv+=(bars[i].high+bars[i].low+bars[i].close)/3.0*v; volume+=v;
      }
      if(!Filter(volume>0 && direction*(reference-(volume>0 ? pv/volume : reference))>0,"session tick-volume VWAP")) return false;
   }
   if(InpRangeFilter)
   {
      if(g_daily_atr<=0) return Filter(false,"daily ATR history unavailable");
      double ratio=(s.high-s.low)/g_daily_atr;
      if(!Filter(ratio>=InpRangeMinATR && ratio<=InpRangeMaxATR,"range / closed daily ATR")) return false;
   }
   if(InpVolatilityFilter)
   {
      double values[];
      if(g_daily_atr<=0 || CopyBuffer(g_daily_handle,0,2,InpVolatilityDays,values)!=InpVolatilityDays)
         return Filter(false,"daily ATR percentile history unavailable");
      for(int i=0;i<ArraySize(values);i++)
         if(values[i]<=0 || values[i]==EMPTY_VALUE || !MathIsValidNumber(values[i])) return Filter(false,"invalid ATR percentile sample");
      ArraySort(values);
      if(!Filter(g_daily_atr>=Percentile(values,InpVolatilityLow) && g_daily_atr<=Percentile(values,InpVolatilityHigh),"daily ATR percentile band")) return false;
   }
   if(InpGapFilter)
   {
      MqlRates daily[]; ArraySetAsSeries(daily,true);
      if(g_daily_atr<=0 || CopyRates(_Symbol,PERIOD_D1,0,2,daily)!=2) return Filter(false,"gap history unavailable");
      if(!Filter(MathAbs(daily[0].open-daily[1].close)<=InpGapMaxATR*g_daily_atr,"broker D1 opening gap")) return false;
   }
   return true;
}

// ---------------- Risk / Execution ----------------
double PriceFloor(const double price)
{ double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE); return NormalizeDouble(MathFloor(price/tick+1e-9)*tick,_Digits); }
double PriceCeil(const double price)
{ double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE); return NormalizeDouble(MathCeil(price/tick-1e-9)*tick,_Digits); }
double VolumeFloor(const double volume)
{
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   return NormalizeDouble(MathFloor(volume/step+1e-9)*step,8);
}

double MinStopDistance()
{
   long stops=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL);
   long freeze=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL);
   return (double)MathMax(stops,freeze)*_Point+SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
}

bool StopsValid(const int direction,const double sl,const double tp,const MqlTick &tick)
{
   double market=(direction>0 ? tick.bid : tick.ask),distance=MinStopDistance();
   return sl>0 && direction*(market-sl)>=distance && (tp==0 || direction*(tp-market)>=distance);
}

bool TradeDone() { uint r=g_trade.ResultRetcode(); return r==TRADE_RETCODE_DONE || r==TRADE_RETCODE_DONE_PARTIAL; }
bool Retryable()
{
   uint r=g_trade.ResultRetcode();
   return r==TRADE_RETCODE_REQUOTE || r==TRADE_RETCODE_PRICE_CHANGED || r==TRADE_RETCODE_PRICE_OFF ||
          r==TRADE_RETCODE_LOCKED || r==TRADE_RETCODE_TOO_MANY_REQUESTS;
}
bool Uncertain()
{
   uint r=g_trade.ResultRetcode();
   return r==TRADE_RETCODE_TIMEOUT || r==TRADE_RETCODE_PLACED || r==TRADE_RETCODE_CONNECTION;
}

bool SymbolBusy()
{
   // One position per chart symbol even on hedging; never add to someone else's netting position.
   for(int i=0;i<PositionsTotal();i++)
      if(PositionGetTicket(i)>0 && PositionGetString(POSITION_SYMBOL)==_Symbol) return true;
   for(int i=0;i<OrdersTotal();i++)
      if(OrderGetTicket(i)>0 && OrderGetString(ORDER_SYMBOL)==_Symbol) return true;
   return false;
}

// Diagnostic-only memory: no trading state or terminal global variables.
struct ORB_DiagnosticRate { string key; datetime bar; };
ORB_DiagnosticRate g_diagnostics[];
void Diagnostic(const string code,const string cause,const string values,
                const ulong position=0,const bool always=false)
{
   if(!always && InpVerbosity<1) return;
   datetime now=TimeCurrent(),bar=(datetime)((long)now/300*300);
   if(!always)
   {
      string key=code+"|"+cause+"|"+(string)position;
      int index=-1;
      for(int i=0;i<ArraySize(g_diagnostics);i++)
         if(g_diagnostics[i].key==key) { index=i; break; }
      if(index>=0 && (position>0 || g_diagnostics[index].bar==bar)) return;
      if(index<0)
      {
         index=ArraySize(g_diagnostics);
         if(ArrayResize(g_diagnostics,index+1)!=index+1) return;
         g_diagnostics[index].key=key;
      }
      g_diagnostics[index].bar=bar;
   }
   Log(always ? 0 : 1,"DIAG "+code+" cause="+cause+" broker_time="+
       TimeToString(now,TIME_DATE|TIME_SECONDS)+" "+values);
}

void DiagnosticEntry(const string stage,const datetime now,const datetime deadline=0)
{
   string context="stage="+stage+" halt="+(string)g_halt+" halt_cause="+(string)g_halt_cause+
                  " history_ok="+(string)g_history_ok+" history_dirty="+(string)g_dirty;
   if(g_halt) Diagnostic("L2","halt",context);
   if(!g_history_ok) Diagnostic("L2","history_unavailable",context);
   if(g_dirty) Diagnostic("L2","history_reconciliation_pending",context);
   if(g_halt || !g_history_ok || g_dirty) return;
   // Restore native selection after collecting exposure details for the log.
   ulong selected_position=(ulong)PositionGetInteger(POSITION_TICKET);
   ulong selected_order=(ulong)OrderGetInteger(ORDER_TICKET);
   string cause="",details="";
   for(int i=0;i<PositionsTotal();i++)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket>0 && PositionGetString(POSITION_SYMBOL)==_Symbol)
      {
         ulong magic=(ulong)PositionGetInteger(POSITION_MAGIC);
         cause=(magic==InpMagic ? "own_magic_position" : "other_magic_position");
         details=StringFormat("symbol_busy=true ticket=%I64u position=%I64u exposure_magic=%I64u lots=%.8f",
                 ticket,(ulong)PositionGetInteger(POSITION_IDENTIFIER),magic,PositionGetDouble(POSITION_VOLUME));
         break;
      }
   }
   if(cause=="") for(int i=0;i<OrdersTotal();i++)
   {
      ulong ticket=OrderGetTicket(i);
      if(ticket>0 && OrderGetString(ORDER_SYMBOL)==_Symbol)
      {
         cause="pending_order";
         details=StringFormat("symbol_busy=true order=%I64u order_magic=%I64u order_type=%d lots=%.8f",
                 ticket,(ulong)OrderGetInteger(ORDER_MAGIC),(int)OrderGetInteger(ORDER_TYPE),OrderGetDouble(ORDER_VOLUME_CURRENT));
         break;
      }
   }
   if(selected_position>0 && !PositionSelectByTicket(selected_position))
   { Diagnostic("L2","position_restore_failed",StringFormat("stage=%s ticket=%I64u last_error=%d",stage,selected_position,GetLastError())); return; }
   if(selected_order>0 && !OrderSelect(selected_order))
   { Diagnostic("L2","order_restore_failed",StringFormat("stage=%s order=%I64u last_error=%d",stage,selected_order,GetLastError())); return; }
   if(cause!="") Diagnostic("L2",cause,context+" "+details);
   if(deadline>0 && now>=deadline)
      Diagnostic("L2","deadline",context+" deadline="+TimeToString(deadline,TIME_DATE|TIME_SECONDS));
}

bool CalculateOrder(const Session &s,const int direction,double &entry,double &sl,double &tp,double &lots)
{
   MqlTick tick; if(!SymbolInfoTick(_Symbol,tick) || tick.ask<=0 || tick.bid<=0) return Filter(false,"invalid quotes");
   if(InpSpreadFilter && (tick.ask-tick.bid)/_Point>InpMaxSpreadPoints)
      return Filter(false,StringFormat("spread recheck points actual=%.2f max=%.2f",(tick.ask-tick.bid)/_Point,InpMaxSpreadPoints));
   entry=(direction>0 ? tick.ask : tick.bid);
   sl=(direction>0 ? s.low : s.high);
   if(InpStopMode==STOP_MIDPOINT) sl=(s.high+s.low)/2.0;
   if(InpStopMode==STOP_ATR)
   {
      if(g_atr<=0) return Filter(false,"stop ATR unavailable");
      sl=entry-direction*g_atr*InpStopATR;
   }
   sl=(direction>0 ? PriceFloor(sl) : PriceCeil(sl));
   if(direction*(entry-sl)<=0) return Filter(false,"SL on wrong side of entry");
   double risk=MathAbs(entry-sl);
   tp=0;
   if(InpTargetMode!=TARGET_SESSION)
   {
      double reward=(InpTargetMode==TARGET_R ? risk*InpTargetR : (s.high-s.low)*InpTargetRange);
      tp=(direction>0 ? PriceCeil(entry+reward) : PriceFloor(entry-reward));
   }
   if(!StopsValid(direction,sl,tp,tick)) return Filter(false,"SL/TP violates broker stops/freeze distance; order skipped");
   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double budget=0,minimum_loss=0,final_loss=0,raw_lots=InpFixedLots;
   lots=InpFixedLots;
   if(InpSizing==SIZE_EQUITY)
   {
      budget=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;
      ORB_SIZE_RESULT result=ORB_RiskVolume(_Symbol,direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,
                                          entry,sl,budget,raw_lots,lots,minimum_loss,final_loss);
      if(result==ORB_SIZE_INVALID) return Filter(false,"OrderCalcProfit unavailable/invalid");
      if(result==ORB_SIZE_LIMIT) return Filter(false,"symbol volume limit below minimum");
      if(result==ORB_SIZE_MINIMUM) return Filter(false,StringFormat(
         "risk-sized volume below broker minimum; never round risk upward mode=%s raw=%.8f rounded=%.8f min=%.8f step=%.8f risk_budget=%.2f min_SL_loss=%.2f currency=%s",
         EnumToString(InpSizing),raw_lots,lots,minimum,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),budget,minimum_loss,AccountInfoString(ACCOUNT_CURRENCY)));
      Log(2,StringFormat("SIZING budget=%.8f final_volume=%.8f native_SL_loss=%.8f entry=%s SL=%s currency=%s",
                        budget,lots,final_loss,DoubleToString(entry,_Digits),DoubleToString(sl,_Digits),AccountInfoString(ACCOUNT_CURRENCY)));
   }
   else lots=VolumeFloor(MathMin(lots,maximum));
   if(lots<minimum) return Filter(false,StringFormat(
      "risk-sized volume below broker minimum; never round risk upward mode=%s raw=%.8f rounded=%.8f min=%.8f step=%.8f risk_budget=%.2f min_SL_loss=%.2f currency=%s",
      EnumToString(InpSizing),raw_lots,lots,minimum,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),budget,minimum_loss,AccountInfoString(ACCOUNT_CURRENCY)));
   double limit=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_LIMIT);
   if(limit>0 && lots>limit) lots=VolumeFloor(limit);
   if(lots<minimum) return Filter(false,"symbol volume limit below minimum");
   double margin=0;
   if(!OrderCalcMargin(direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,_Symbol,lots,entry,margin) ||
      margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)) return Filter(false,"insufficient/unavailable free margin");
   return true;
}

void ReserveTrade(Session &s,const bool uncertain)
{
   s.trades=(uncertain && InpMaxTrades>0 ? InpMaxTrades : s.trades+1);
   if(uncertain) Save("U"+s.tag,1);
   Save("C"+s.tag,s.trades); GlobalVariablesFlush(); g_dirty=true;
}

void OpenTrade(Session &s,const int direction,const datetime now)
{
   if(g_halt || !g_history_ok || SymbolBusy() || SessionEntryBlocked(s) || now>=EntryDeadline(s))
   { DiagnosticEntry("open",now,EntryDeadline(s)); return; }
   if(!MQLInfoInteger(MQL_TRADE_ALLOWED) || !TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) ||
      !AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
   { Log(1,"Trading permission unavailable"); return; }
   for(int attempt=0;attempt<=InpRetries && !IsStopped();attempt++)
   {
      // Re-read market, sizing and margin after each confirmed transient rejection.
      if(SymbolBusy() || SessionEntryBlocked(s) || TimeCurrent()>=EntryDeadline(s) || g_halt)
      { DiagnosticEntry("retry",TimeCurrent(),EntryDeadline(s)); return; }
      double entry=0,sl=0,tp=0,lots=0;
      if(!CalculateOrder(s,direction,entry,sl,tp,lots)) return;
      // Crash-safe reservation before the request can reach the server.
      Save("C"+s.tag,s.trades+1); GlobalVariablesFlush();
      bool sent=g_trade.PositionOpen(_Symbol,direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,lots,entry,sl,tp,s.tag);
      if(sent && TradeDone())
      {
         ReserveTrade(s,false);
         Log(1,StringFormat("Accepted %s %s entry=%s SL=%s TP=%s lots=%.8f",s.tag,
              direction>0 ? "BUY" : "SELL",DoubleToString(g_trade.ResultPrice(),_Digits),
              DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),g_trade.ResultVolume()));
         return;
      }
      Log(0,StringFormat("Entry attempt %d retcode=%u %s",attempt+1,g_trade.ResultRetcode(),g_trade.ResultRetcodeDescription()));
      if(Uncertain())
      {
         ReserveTrade(s,true);
         Log(0,"Ambiguous entry result: session disabled to prevent duplicate exposure; reconcile account before re-enabling");
         return;
      }
      // Definite rejection permits releasing this reservation before retry/return.
      Save("C"+s.tag,s.trades); GlobalVariablesFlush();
      if(!Retryable() || attempt==InpRetries) return;
      Sleep(InpRetryDelayMs);
   }
}

// ---------------- Signal (one fresh crossing; no replay of old bars on attach) ----------------
int ClosedDirection(const Session &s,const MqlRates &closed,const MqlRates &previous,
                    const datetime bar_start,const datetime now,const double buffer)
{
   if(now<s.w.range_end || now>=s.w.cutoff || closed.time<s.w.range_end ||
      closed.time+PeriodSeconds(InpSignalTF)!=bar_start || now-bar_start>=60) return 0;
   if(closed.close>s.high+buffer && previous.close<=s.high+buffer) return 1;
   if(closed.close<s.low-buffer && previous.close>=s.low-buffer) return -1;
   return 0;
}

bool Evaluate(const datetime now,const bool touch)
{
   if(g_halt || !g_history_ok || g_dirty) return true;
   bool busy=SymbolBusy();
   if(busy && !touch) { DiagnosticEntry("evaluate",now); return true; }
   double buffer=(InpBufferMode==BUFFER_POINTS ? InpBufferPoints*_Point : g_atr*InpBufferATR);
   if(InpBufferMode==BUFFER_ATR && g_atr<=0) return true;
   MqlRates bars[]; ArraySetAsSeries(bars,true);
   if(!touch && CopyRates(_Symbol,InpSignalTF,0,3,bars)!=3)
   { Diagnostic("L1","confirmation_bars_unavailable",StringFormat("timeframe=%d requested=3 array_size=%d last_error=%d",(int)InpSignalTF,ArraySize(bars),GetLastError())); return false; }
   MqlTick tick; if(touch && !SymbolInfoTick(_Symbol,tick)) return true;
   datetime current_bar=iTime(_Symbol,InpSignalTF,0);
   if(current_bar<=0)
   { Diagnostic("L1","current_bar_unavailable",StringFormat("timeframe=%d current_bar=%I64d last_error=%d",(int)InpSignalTF,(long)current_bar,GetLastError())); return false; }
   for(int i=0;i<4;i++)
   {
      if(!g_sessions[i].valid || !g_sessions[i].ready || now<g_sessions[i].w.range_end ||
         now>=EntryDeadline(g_sessions[i]) || SessionEntryBlocked(g_sessions[i])) continue;
      int direction=0;
      double price=(touch ? tick.bid : bars[1].close);
      if(touch)
      {
         int side=(price>g_sessions[i].high+buffer ? 1 : (price<g_sessions[i].low-buffer ? -1 : 0));
         if(g_sessions[i].touch_side!=99 && side!=0 && side!=g_sessions[i].touch_side) direction=side;
         g_sessions[i].touch_side=side;
      }
      else
      {
         direction=ClosedDirection(g_sessions[i],bars[1],bars[2],bars[0].time,now,buffer);
      }
      // Keep touch baselines current while a position is open; never replay a
      // crossing that occurred before the position finished closing.
      if(busy || direction==0 || g_sessions[i].attempt_bar==current_bar) continue;
      g_sessions[i].attempt_bar=current_bar; Save("A"+g_sessions[i].tag,(double)current_bar);
      if(!EntryFilters(g_sessions[i],direction,price,now)) continue;
      Log(1,g_sessions[i].tag+(touch ? " touch crossing " : " confirmed close crossing ")+(direction>0 ? "LONG" : "SHORT"));
      OpenTrade(g_sessions[i],direction,now);
      if(SymbolBusy()) return true;
   }
   return true;
}

// ---------------- Trade Manager ----------------
string CloseComment(const string reason)
{
   if(reason=="session hard time exit") return "ORB|TIMEEXIT";
   if(reason=="daily halt") return "ORB|DAILYLOSS";
   if(reason=="consecutive-loss halt") return "ORB|STREAKHALT";
   if(reason=="persisted risk halt") return "ORB|RISKHALT";
   return "ORB|SAFETYCLOSE";
}

string CloseThreshold(const string reason,const ulong id)
{
   if(reason=="session hard time exit")
      return "server_time="+TimeToString((datetime)Saved(PositionKey(id,"E")),TIME_DATE|TIME_SECONDS);
   if(reason=="daily halt")
      return StringFormat("equity<=%.2f baseline=%.2f loss_limit_pct=%.2f current_equity=%.2f",
                         g_baseline*(1.0-InpMaxDailyLoss/100.0),g_baseline,InpMaxDailyLoss,AccountInfoDouble(ACCOUNT_EQUITY));
   if(reason=="consecutive-loss halt")
      return StringFormat("loss_streak>=%d current_streak=%d",InpMaxConsecutiveLosses,g_streak);
   if(reason=="persisted risk halt") return "saved_daily_halt=1 original_cause_unavailable";
   return reason;
}

// The selected position belongs to this instance. A broker SL remains mandatory.
// Keep a protected loser through risk/time exits; those exits may run once it
// recovers to a non-losing quote. Recheck before every close attempt below.
bool HoldLosingSelected(const string reason)
{
   if(!InpHoldLosingToSL || PositionGetDouble(POSITION_SL)<=0) return false;
   MqlTick tick={};
   bool quoted=SymbolInfoTick(_Symbol,tick) && tick.bid>0 && tick.ask>0 && tick.ask>=tick.bid;
   int direction=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
   double entry=PositionGetDouble(POSITION_PRICE_OPEN),market=(direction>0 ? tick.bid : tick.ask);
   double floating=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);
   if(quoted && direction*(market-entry)>=0 && floating>=0) return false;
   Diagnostic("EXIT_HOLD",reason+(quoted ? " losing protected position" : " quote unavailable"),
       StringFormat("position=%I64u ticket=%I64u entry=%s bid=%s ask=%s SL=%s TP=%s floating=%.2f; broker SL/TP retained",
          (ulong)PositionGetInteger(POSITION_IDENTIFIER),(ulong)PositionGetInteger(POSITION_TICKET),
          DoubleToString(entry,_Digits),DoubleToString(tick.bid,_Digits),DoubleToString(tick.ask,_Digits),
          DoubleToString(PositionGetDouble(POSITION_SL),_Digits),DoubleToString(PositionGetDouble(POSITION_TP),_Digits),floating),
       (ulong)PositionGetInteger(POSITION_IDENTIFIER));
   return true;
}

bool CloseManaged(const ulong ticket,const string reason)
{
   if(reason=="daily halt" && InpMaxDailyLoss==0) return false;
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return false;
   if(HoldLosingSelected(reason)) return false;
   ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
   if((datetime)Saved(PositionKey(id,"X"))==TimeCurrent()) return false;
   Save(PositionKey(id,"X"),(double)TimeCurrent());
   for(int attempt=0;attempt<=InpRetries && !IsStopped();attempt++)
   {
      if(!PositionSelectByTicket(ticket)) return true;
      if(!ManagedSelected()) return false;
      if(HoldLosingSelected(reason)) return false;
      double entry=PositionGetDouble(POSITION_PRICE_OPEN),volume=PositionGetDouble(POSITION_VOLUME);
      string comment=CloseComment(reason),threshold=CloseThreshold(reason,id);
      bool sent=g_trade.CloseTagged(ticket,InpDeviationPoints,comment);
      if(sent && TradeDone())
      {
         Log(1,StringFormat("Close: %s position=%I64u comment=%s entry=%s exit=%s lots=%.8f threshold=%s",reason,id,comment,
             DoubleToString(entry,_Digits),DoubleToString(g_trade.ResultPrice(),_Digits),volume,threshold));
         g_dirty=true; return true;
      }
      Log(0,StringFormat("Close failed: %s position=%I64u entry=%s threshold=%s retcode=%u %s",reason,id,
          DoubleToString(entry,_Digits),threshold,g_trade.ResultRetcode(),g_trade.ResultRetcodeDescription()));
      if(!Retryable() || attempt==InpRetries) return false;
      Sleep(InpRetryDelayMs);
   }
   return false;
}

bool RecoverPosition(const ulong ticket)
{
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return false;
   ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
   double risk=Saved(PositionKey(id,"R"));
   if(risk>0 && Saved(PositionKey(id,"E"))>0) return true;
   double entry=PositionGetDouble(POSITION_PRICE_OPEN);
   datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
   string tag=PositionGetString(POSITION_COMMENT);
   int r=RecordIndex(id),s=SessionIndex(tag,opened);
   double original_sl=0;
   if(r>=0) original_sl=HistoryOrderGetDouble(g_records[r].order,ORDER_SL);
   if(original_sl<=0 || s<0 || !g_sessions[s].ready)
   {
      // Recover an older session using its original entry's local date, even after a long outage.
      ORB_Window w; bool found=false;
      for(int j=0;j<2 && !found;j++)
      {
         if(!Enabled(j)) continue;
         datetime day=ORB_Midnight(ORB_LocalNow(opened,Zone(j),InpBrokerUTCMinutes,InpBrokerDST));
         for(int back=0;back<2 && !found;back++)
         {
            if(!ORB_MakeWindow(day-back*86400,Zone(j),InpBrokerUTCMinutes,InpBrokerDST,
                g_start[j],g_end[j],g_cutoff[j],InpRangeMinutes,g_exit,w)) continue;
            string expected="ORB|"+IntegerToString(j)+"|"+ORB_DateKey(w.day);
            if(StringFind(tag,expected)!=0 && !(StringFind(tag,"ORB|")!=0 && opened>=w.range_end && opened<w.cutoff)) continue;
            double hi=0,lo=0; int n=0; string why="";
            if(!ORB_Range(_Symbol,w.start,w.range_end,hi,lo,n,why)) continue;
            Save(PositionKey(id,"W"),hi-lo);
            Save(PositionKey(id,"E"),(double)(InpHardExit ? w.exit_time : w.end));
            found=true;
         }
      }
      if(!found || original_sl<=0) return false;
   }
   else
   {
      Save(PositionKey(id,"W"),g_sessions[s].high-g_sessions[s].low);
      Save(PositionKey(id,"E"),(double)(InpHardExit ? g_sessions[s].w.exit_time : g_sessions[s].w.end));
   }
   bool buy=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
   risk=(buy ? entry-original_sl : original_sl-entry);
   if(risk<=0) return false;
   Save(PositionKey(id,"R"),risk);
   Save(PositionKey(id,"V"),r>=0 ? g_records[r].vin : PositionGetDouble(POSITION_VOLUME));
   // History makes partial close idempotent if the terminal crashed before saving its flag.
   if(r>=0 && g_records[r].vout>0) Save(PositionKey(id,"P"),1);
   GlobalVariablesFlush();
   Log(1,StringFormat("Recovered position %I64u original risk=%s",id,DoubleToString(risk,_Digits)));
   return true;
}

void PartialClose(const ulong ticket,const ulong id)
{
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return;
   double volume=PositionGetDouble(POSITION_VOLUME),minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double close=VolumeFloor(Saved(PositionKey(id,"V"),volume)*InpPartialPercent/100.0);
   if(close<minimum || volume-close<minimum)
   { Save(PositionKey(id,"P"),1); Log(1,"Partial skipped: broker minimum/step cannot leave a valid remainder"); return; }
   // Persist BEFORE sending: at most one partial action, even on a crash/timeout.
   Save(PositionKey(id,"P"),1); GlobalVariablesFlush();
   for(int attempt=0;attempt<=InpRetries && !IsStopped();attempt++)
   {
      bool sent=g_trade.Reduce(ticket,close);
      if(sent && TradeDone()) { g_dirty=true; Log(1,"Partial close confirmed"); return; }
      Log(0,"Partial close failed: "+g_trade.ResultRetcodeDescription());
      if(Uncertain()) return;
      if(!Retryable() || attempt==InpRetries) { Save(PositionKey(id,"P"),0); return; }
      Sleep(InpRetryDelayMs);
   }
}

void ImproveStop(const ulong ticket,const int direction,double candidate)
{
   for(int attempt=0;attempt<=InpRetries && !IsStopped();attempt++)
   {
      if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return;
      double old=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP);
      candidate=(direction>0 ? PriceFloor(candidate) : PriceCeil(candidate));
      if(direction*(candidate-old)<SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)*0.9) return;
      MqlTick tick; if(!SymbolInfoTick(_Symbol,tick) || !StopsValid(direction,candidate,tp,tick))
      { Diagnostic("L3","missing quote or invalid stop",StringFormat("position=%I64u ticket=%I64u tick_bid=%s tick_ask=%s tick_time=%s candidate_SL=%s TP=%s current_SL=%s stops_level_points=%I64d",
          (ulong)PositionGetInteger(POSITION_IDENTIFIER),ticket,DoubleToString(tick.bid,_Digits),DoubleToString(tick.ask,_Digits),TimeToString(tick.time,TIME_DATE|TIME_SECONDS),
          DoubleToString(candidate,_Digits),DoubleToString(tp,_Digits),DoubleToString(old,_Digits),SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)),(ulong)PositionGetInteger(POSITION_IDENTIFIER)); return; }
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      if(attempt==0 && (datetime)Saved(PositionKey(id,"S"))==TimeCurrent()) return;
      Save(PositionKey(id,"S"),(double)TimeCurrent());
      if(g_trade.PositionModify(ticket,candidate,tp) && (TradeDone() || g_trade.ResultRetcode()==TRADE_RETCODE_NO_CHANGES))
      { Log(1,"SL improved to "+DoubleToString(candidate,_Digits)); return; }
      Log(1,"SL modification skipped/rejected: "+g_trade.ResultRetcodeDescription());
      if(!Retryable() || attempt==InpRetries) return;
      Sleep(InpRetryDelayMs);
   }
}

bool RiskMultipleReached(const int direction,const double market,const double entry,
                         const double risk,const double multiple,const double tick_size)
{
   // Decimal quote differences can fall infinitesimally below an exact R.
   // Tolerance is one ten-millionth of a tick, never a whole price increment.
   return risk>0 && tick_size>0 && direction*(market-entry)+tick_size*1e-7>=risk*multiple;
}

// Cost buffer is a user-supplied estimate, not a guarantee of net profit.
// Round away from entry so a configured positive buffer is not rounded down.
double BreakEvenPrice(const int direction,const double entry,const double cost_points)
{
   if(cost_points<=0) return entry;
   double target=entry+direction*cost_points*_Point;
   return direction>0 ? PriceCeil(target) : PriceFloor(target);
}

void ManagePositions(const datetime now)
{
   g_recovery_waiting=false;
   ClearDisabledDailyHalt();
   if(InpMaxDailyLoss>0 && g_baseline>0 && AccountInfoDouble(ACCOUNT_EQUITY)<=g_baseline*(1.0-InpMaxDailyLoss/100.0) && !g_halt)
   {
      g_halt=true; g_halt_cause=HALT_DAILY_LOSS;
      Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),g_halt_cause); GlobalVariablesFlush();
      Log(0,StringFormat("DAILY EQUITY LOSS LIMIT: equity=%.2f baseline=%.2f threshold=%.2f loss_limit_pct=%.2f; %s",
          AccountInfoDouble(ACCOUNT_EQUITY),g_baseline,g_baseline*(1.0-InpMaxDailyLoss/100.0),InpMaxDailyLoss,
          InpHoldLosingToSL ? "halt new entries until next broker day; keep protected losing positions under management" :
                             "close owned exposure and halt until next broker day"));
   }
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || !ManagedSelected()) continue;
      if(g_halt)
      {
         string reason=(g_halt_cause==HALT_DAILY_LOSS ? "daily halt" :
                        (g_halt_cause==HALT_CONSECUTIVE ? "consecutive-loss halt" : "persisted risk halt"));
         if(!HoldLosingSelected(reason)) { CloseManaged(ticket,reason); continue; }
      }
      if(PositionGetDouble(POSITION_SL)<=0) { CloseManaged(ticket,"missing mandatory hard SL"); continue; }
      ulong position_id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      double protected_sl=PositionGetDouble(POSITION_SL);
      if(!RecoverPosition(ticket))
      {
         // History may lag the fill or original order even after a successful
         // HistorySelect. Keep the broker SL in place and retry briefly before
         // invoking the existing fail-safe close.
         string retry_key=PositionKey(position_id,"Q");
         double stored_start=(double)Saved(retry_key,0);
         ulong recovery_started=(ulong)stored_start;
         ulong tick_ms=ORB_ReconciliationClockMs();
         if(ORB_RecoveryGraceActive(tick_ms,protected_sl,recovery_started))
         {
            g_dirty=true;
            g_recovery_waiting=true;
            if((double)recovery_started!=stored_start)
            { Save(retry_key,(double)recovery_started); GlobalVariablesFlush(); }
            datetime minute_mark=now-(now%60);
            string log_key=PositionKey(position_id,"QL");
            if((datetime)Saved(log_key)!=minute_mark)
            {
               Save(log_key,(double)minute_mark);
               ulong age_seconds=(tick_ms>=recovery_started ? (tick_ms-recovery_started)/1000 : 0);
               Log(0,StringFormat("Position recovery pending history; broker SL retained position=%I64u retry_age=%I64u seconds",
                                  position_id,age_seconds));
            }
            continue;
         }
         CloseManaged(ticket,"original risk/session cannot be recovered safely"); continue;
      }
      string recovery_key=Key(PositionKey(position_id,"Q"));
      if(GlobalVariableCheck(recovery_key)) GlobalVariableDel(recovery_key);
      if(!PositionSelectByTicket(ticket)) continue;
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      datetime end=(datetime)Saved(PositionKey(id,"E"));
      if((InpHardExit || InpTargetMode==TARGET_SESSION) && now>=end && !HoldLosingSelected("session hard time exit"))
      { CloseManaged(ticket,"session hard time exit"); continue; }
      int direction=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
      double entry=PositionGetDouble(POSITION_PRICE_OPEN),sl=PositionGetDouble(POSITION_SL);
      MqlTick tick; if(!SymbolInfoTick(_Symbol,tick)) continue;
      double market=(direction>0 ? tick.bid : tick.ask),risk=Saved(PositionKey(id,"R"));
      double tick_size=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
      if(InpPartial && RiskMultipleReached(direction,market,entry,risk,InpPartialR,tick_size) &&
         Saved(PositionKey(id,"P"))==0) PartialClose(ticket,id);
      double candidate=sl;
      bool reached=(Saved(PositionKey(id,"B"))>0);
      if(!reached && RiskMultipleReached(direction,market,entry,risk,InpBreakEvenR,tick_size))
      { Save(PositionKey(id,"B"),1); GlobalVariablesFlush(); reached=true; }
      if(InpBreakEven && reached)
      {
         double break_even=BreakEvenPrice(direction,entry,InpBreakEvenCostPoints);
         candidate=(direction>0 ? MathMax(candidate,break_even) : MathMin(candidate,break_even));
      }
      // Trailing begins only once break-even is actually installed at the broker.
      if(InpTrailing!=TRAIL_OFF && reached && direction*(sl-entry)>=-SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)*0.1)
      {
         double distance=(InpTrailing==TRAIL_ATR ? g_atr*InpTrailATR : Saved(PositionKey(id,"W"))*InpTrailRange);
         if(distance>0)
         {
            double trail=market-direction*distance;
            candidate=(direction>0 ? MathMax(candidate,trail) : MathMin(candidate,trail));
         }
      }
      ImproveStop(ticket,direction,candidate);
   }
}

// ---------------- Panel ----------------
string StateName(const ORB_STATE state)
{
   switch(state)
   {
      case WAITING: return "waiting"; case BUILDING: return "building range";
      case ARMED: return "armed"; case IN_TRADE: return "in trade"; case DONE: return "done";
   }
   return "unknown";
}

void RangeLine(const string name,const double price,const color colour)
{
   if(ObjectFind(0,name)<0) ObjectCreate(0,name,OBJ_HLINE,0,0,price);
   ObjectSetDouble(0,name,OBJPROP_PRICE,price); ObjectSetInteger(0,name,OBJPROP_COLOR,colour);
   ObjectSetInteger(0,name,OBJPROP_SELECTABLE,false);
}

void DrawPanel()
{
   if(!InpPanel) return;
   double floating=0;
   for(int p=0;p<PositionsTotal();p++)
      if(PositionGetTicket(p)>0 && ManagedSelected()) floating+=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);
   string text=StringFormat("ORB %s | daily realized + floating %.2f %s\nEquity change %.2f%% | loss streak %d | %s\n",
          _Symbol,g_realized+floating,AccountInfoString(ACCOUNT_CURRENCY),
          g_baseline>0 ? 100.0*(AccountInfoDouble(ACCOUNT_EQUITY)/g_baseline-1) : 0.0,g_streak,g_halt ? "HALTED" : "active");
   for(int i=0;i<4;i++)
   {
      string high_name=g_objects+IntegerToString(i)+"H",low_name=g_objects+IntegerToString(i)+"L";
      if(!g_sessions[i].valid || (i%2==1 && TimeCurrent()>=g_sessions[i].w.end))
      { ObjectDelete(0,high_name); ObjectDelete(0,low_name); continue; }
      text+=g_sessions[i].tag+" "+StateName(g_sessions[i].state)+" trades="+IntegerToString(g_sessions[i].trades)+"\n";
      if(g_sessions[i].ready)
      {
         RangeLine(high_name,g_sessions[i].high,clrLimeGreen);
         RangeLine(low_name,g_sessions[i].low,clrTomato);
      }
      else { ObjectDelete(0,high_name); ObjectDelete(0,low_name); }
   }
   string rows[]; int n=StringSplit(text,'\n',rows);
   for(int i=0;i<8;i++)
   {
      string name=g_objects+"panel"+IntegerToString(i);
      if(i>=n || rows[i]=="") { ObjectDelete(0,name); continue; }
      if(ObjectFind(0,name)<0) ObjectCreate(0,name,OBJ_LABEL,0,0,0);
      ObjectSetInteger(0,name,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(0,name,OBJPROP_XDISTANCE,10); ObjectSetInteger(0,name,OBJPROP_YDISTANCE,20+i*17);
      ObjectSetInteger(0,name,OBJPROP_COLOR,clrDodgerBlue); ObjectSetInteger(0,name,OBJPROP_FONTSIZE,10);
      ObjectSetString(0,name,OBJPROP_TEXT,rows[i]);
   }
}

// ---------------- Validation / lifecycle ----------------
bool ValidateInputs()
{
   if((!InpSessionA && !InpSessionB) || InpMagic==0 || InpRangeMinutes<1 || InpRangeMinutes>720 ||
      InpMaxTrades<0 || PeriodSeconds(InpSignalTF)<60 || PeriodSeconds(InpSignalTF)>3600 ||
      InpBrokerUTCMinutes < -720 || InpBrokerUTCMinutes>840 || InpATRPeriod<2 || InpEMAPeriod<2 ||
      InpRiskPercent<=0 || InpRiskPercent>5 || InpFixedLots<=0 || InpMaxDailyLoss<0 || InpMaxDailyLoss>100 ||
      InpMaxConsecutiveLosses<1 || InpRetries<0 || InpRetries>3 || InpRetryDelayMs<0 || InpRetryDelayMs>500 ||
      InpStopATR<=0 || InpTargetR<=0 || InpTargetRange<=0 || InpBreakEvenR<=0 || InpBreakEvenCostPoints<0 || !MathIsValidNumber(InpBreakEvenCostPoints) || InpPartialR<=0 ||
      InpPartialPercent<=0 || InpPartialPercent>=100 || InpTrailATR<=0 || InpTrailRange<=0 ||
      InpBufferPoints<0 || InpBufferATR<0 || InpRangeMinATR<0 || InpRangeMaxATR<=InpRangeMinATR ||
      InpVolatilityDays<5 || InpVolatilityDays>1000 || InpVolatilityLow<0 || InpVolatilityHigh>100 ||
      InpVolatilityLow>=InpVolatilityHigh || InpMaxSpreadPoints<=0 || InpNewsBeforeMinutes<0 ||
      InpNewsAfterMinutes<0 || InpNewsBeforeMinutes>1440 || InpNewsAfterMinutes>1440 || InpGapMaxATR<=0 ||
      InpVerbosity<0 || InpVerbosity>2) return false;
   if(InpEMAFilter && PeriodSeconds(InpTrendTF)<=PeriodSeconds(InpSignalTF)) return false;
   if(InpTrailing!=TRAIL_OFF && !InpBreakEven) { Log(0,"Trailing requires break-even enabled"); return false; }
   if(InpExitTime!="" && !ORB_HHMM(InpExitTime,g_exit)) return false;
   if(!ORB_HHMM(InpStartA,g_start[0]) || !ORB_HHMM(InpEndA,g_end[0]) || !ORB_HHMM(InpCutoffA,g_cutoff[0]) ||
      !ORB_HHMM(InpStartB,g_start[1]) || !ORB_HHMM(InpEndB,g_end[1]) || !ORB_HHMM(InpCutoffB,g_cutoff[1])) return false;
   for(int i=0;i<2;i++)
   {
      if(!Enabled(i)) continue;
      ORB_Window w;
      if(!ORB_MakeWindow(D'2026.02.02',Zone(i),InpBrokerUTCMinutes,InpBrokerDST,
          g_start[i],g_end[i],g_cutoff[i],InpRangeMinutes,g_exit,w)) return false;
   }
   if(!ParseBlackouts()) { Log(0,"Malformed manual blackout input"); return false; }
   if(InpNewsCurrencies!="")
   {
      string codes[]; int n=StringSplit(InpNewsCurrencies,',',codes);
      for(int i=0;i<n;i++)
      {
         StringTrimLeft(codes[i]); StringTrimRight(codes[i]);
         if(StringLen(codes[i])!=3) return false;
         for(int j=0;j<3;j++) if(StringGetCharacter(codes[i],j)<'A' || StringGetCharacter(codes[i],j)>'Z') return false;
      }
   }
   return true;
}

int OnInit()
{
   if(!ValidateInputs()) { Log(0,"Invalid inputs; see README constraints"); return INIT_PARAMETERS_INCORRECT; }
   if(SymbolInfoDouble(_Symbol,SYMBOL_POINT)<=0 || SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)<=0 ||
      SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP)<=0 || SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)<=0)
   { Diagnostic("L4","invalid_symbol_increments",StringFormat("point=%.12f tick_size=%.12f volume_step=%.8f volume_min=%.8f",
       SymbolInfoDouble(_Symbol,SYMBOL_POINT),SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)),0,true); return INIT_FAILED; }
   // Bound the namespace under MT5's 63-character global-variable name limit.
   string identity=AccountInfoString(ACCOUNT_SERVER)+"|"+_Symbol+"|"+
                   (string)AccountInfoInteger(ACCOUNT_LOGIN)+"|"+(string)InpMagic;
   uint hash=2166136261,second=5381;
   for(int i=0;i<StringLen(identity);i++)
   { uint ch=(uint)StringGetCharacter(identity,i); hash=(hash^ch)*16777619; second=second*33+ch; }
   g_prefix=StringFormat("O%08X%08X.",hash,second);
   g_objects="ORB_"+(string)InpMagic+"_";
   if(MQLInfoInteger(MQL_TESTER)) { g_prefix="T"+g_prefix; GlobalVariablesDeleteAll(g_prefix); }
   g_trade.SetExpertMagicNumber(InpMagic); g_trade.SetDeviationInPoints(InpDeviationPoints);
   g_trade.SetAsyncMode(false); g_trade.SetMarginMode(); g_trade.LogLevel(LOG_LEVEL_ERRORS);
   if(!g_trade.SetTypeFillingBySymbol(_Symbol))
   { Diagnostic("L4","filling_type_unavailable",StringFormat("filling_mode=%I64d last_error=%d",SymbolInfoInteger(_Symbol,SYMBOL_FILLING_MODE),GetLastError()),0,true); return INIT_FAILED; }
   g_atr_handle=iATR(_Symbol,InpSignalTF,InpATRPeriod);
   g_daily_handle=iATR(_Symbol,PERIOD_D1,InpATRPeriod);
   if(InpEMAFilter) g_ema_handle=iMA(_Symbol,InpTrendTF,InpEMAPeriod,0,MODE_EMA,PRICE_CLOSE);
   if(g_atr_handle==INVALID_HANDLE || g_daily_handle==INVALID_HANDLE || (InpEMAFilter && g_ema_handle==INVALID_HANDLE))
   { Diagnostic("L4","invalid_indicator_handle",StringFormat("ATR_handle=%d daily_ATR_handle=%d EMA_handle=%d EMA_enabled=%s last_error=%d",g_atr_handle,g_daily_handle,g_ema_handle,(string)InpEMAFilter,GetLastError()),0,true); return INIT_FAILED; }
   datetime now=TimeCurrent();
   MqlDateTime date; TimeToStruct(now,date);
   if(date.year<2007) { Log(0,"Only dates from 2007 onward are supported by DST rules"); return INIT_FAILED; }
   LoadPendingDeals();
   DailyReset(now); RefreshAndReconcile(now,true); UpdateIndicators(); UpdateSessions(now);
   g_bar=iTime(_Symbol,InpSignalTF,0); // Never act on a confirmation that pre-dates attachment.
   g_minute=now/60; DrawPanel();
   Log(1,"Initialized: explicit broker offset "+IntegerToString(InpBrokerUTCMinutes)+" minutes, "+EnumToString(InpBrokerDST));
   Log(1,"Protected losing positions held through EA exits: "+(string)InpHoldLosingToSL);
   Log(1,InpMaxDailyLoss==0 ? "Daily equity loss limit: DISABLED" :
         StringFormat("Daily equity loss limit: %.2f%%",InpMaxDailyLoss));
   Log(1,InpMaxTrades==0 ? "Session entry count: UNLIMITED; fresh signals and one position per symbol still required" :
         StringFormat("Session entry count limit: %d",InpMaxTrades));
   if(!InpNewsFilter) Log(1,"News filter disabled by input");
   return INIT_SUCCEEDED;
}

void OnTick()
{
   datetime now=TimeCurrent(); DailyReset(now);
   if(g_dirty && RefreshAndReconcile(now,false)) UpdateSessions(now);
   bool minute=(now/60!=g_minute);
   datetime bar=iTime(_Symbol,InpSignalTF,0);
   bool new_bar=(bar>0 && bar!=g_bar);
   if(minute || new_bar)
   {
      g_minute=now/60; UpdateIndicators(); UpdateSessions(now);
   }
   ManagePositions(now);
   if(g_dirty && !g_recovery_waiting && !g_reconciliation_waiting && HistoryRefreshDue(ORB_ReconciliationClockMs()))
   { if(RefreshAndReconcile(now,false)) UpdateSessions(now); }
   if(new_bar)
   {
      g_bar=bar;
      g_retry_bar=InpTouchEntry ? 0 : bar;
   }
   // Retry only unavailable confirmation data, and only within the existing
   // one-minute freshness window. An attach never schedules the current bar.
   if(!InpTouchEntry && g_retry_bar>0)
   {
      if(now<g_retry_bar || now-g_retry_bar>=60) g_retry_bar=0;
      else if(bar==g_retry_bar && Evaluate(now,false)) g_retry_bar=0;
   }
   if(InpTouchEntry) Evaluate(now,true);
   if(minute || new_bar) DrawPanel();
}

void OnTradeTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result)
{
   if(trans.type!=TRADE_TRANSACTION_DEAL_ADD || trans.deal==0 || trans.symbol!=_Symbol) return;
   QueuePendingDeal(trans.deal);
   g_dirty=true;
   g_history_ok=false; g_reconciliation_waiting=true;
   if(!RefreshAndReconcile(TimeCurrent(),true)) return;
   int selected=SelectedHistoryDealIndex(trans.deal);
   if(selected<0) { g_dirty=true; g_history_ok=false; g_reconciliation_waiting=true; return; }
   ulong id=(ulong)HistoryDealGetInteger(trans.deal,DEAL_POSITION_ID);
   int r=RecordIndex(id);
   if(r<0)
   {
      if((ulong)HistoryDealGetInteger(trans.deal,DEAL_MAGIC)==InpMagic)
      { g_dirty=true; g_history_ok=false; g_reconciliation_waiting=true; }
      return;
   }
   ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(trans.deal,DEAL_ENTRY);
   ENUM_DEAL_TYPE side=(ENUM_DEAL_TYPE)HistoryDealGetInteger(trans.deal,DEAL_TYPE);
   if(side!=DEAL_TYPE_BUY && side!=DEAL_TYPE_SELL) return;
   if(!NotifyPendingDeal(trans.deal,r,id,entry,side))
   {
      QueuePendingDeal(trans.deal);
      g_dirty=true; g_history_ok=false; g_reconciliation_waiting=true;
      return;
   }
   UpdateSessions(TimeCurrent()); DrawPanel();
}

void OnDeinit(const int reason)
{
   GlobalVariablesFlush();
   if(g_atr_handle!=INVALID_HANDLE) IndicatorRelease(g_atr_handle);
   if(g_daily_handle!=INVALID_HANDLE) IndicatorRelease(g_daily_handle);
   if(g_ema_handle!=INVALID_HANDLE) IndicatorRelease(g_ema_handle);
   if(g_objects!="") ObjectsDeleteAll(0,g_objects);
}
