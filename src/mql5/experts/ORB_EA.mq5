#property strict
#property version "3.30"
#property description "Opening Range Breakout and TRB1 V3 strategy research."
#include <Trade/Trade.mqh>
#include "../common/ORB_Common.mqh"
#include "../risk/ORB_Sizing.mqh"

enum ORB_BUFFER { BUFFER_POINTS=0, BUFFER_ATR=1 };
enum ORB_STOP { STOP_RANGE=0, STOP_MIDPOINT=1, STOP_ATR=2 };
enum ORB_TARGET { TARGET_R=0, TARGET_RANGE=1, TARGET_SESSION=2 };
enum ORB_TRAIL { TRAIL_OFF=0, TRAIL_ATR=1, TRAIL_RANGE=2 };
enum ORB_SIZE { SIZE_EQUITY=0, SIZE_FIXED=1 };
enum ORB_ENTRY_MODEL { ENTRY_BASELINE=0, ENTRY_MOMENTUM=1, ENTRY_RETEST=2, ENTRY_MULTI=3, ENTRY_V3=4 };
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

input group "10 Experimental ORB V2 (off by default)"
input ORB_ENTRY_MODEL InpEntryModel=ENTRY_BASELINE;
input double InpMomentumBody=0.60;             // Fraction of candle high-low
input double InpMomentumClose=0.75;            // Directional close location
input int InpRetestBars=6;                      // Subsequent closed signal candles
input double InpRetestToleranceATR=0.10;        // Touch/penetration tolerance at breakout boundary
input double InpMaxEntryExtensionATR=0.0;       // 0=off; executable price distance from ORB boundary
input bool InpFailedBreakoutExit=false;         // Opt-in; overrides hold-losing ONLY for this exit
input int InpFailureBars=2;                     // Consecutive full post-entry closed candles
input double InpFailureToleranceATR=0.0;       // Close beyond boundary into range; 0=strict crossing

input group "11 Parallel SMC / ICT research models (ENTRY_MULTI only)"
input bool InpMultiBaseline=true;
input bool InpMultiMomentum=true;
input bool InpMultiRetest=true;
input bool InpMultiContinuation=true;
input bool InpMultiFVG=true;
input bool InpMultiOrderBlock=true;
input bool InpMultiOTE=true;
input bool InpMultiSweepMSS=true;
input bool InpMultiSilverBullet=true;
input bool InpMultiIFVG=true;
input bool InpMultiBreaker=true;
input bool InpMultiPO3=true;
input int InpICTStructureBars=8;                // Prior closed bars, excludes displacement
input int InpICTSetupBars=12;                   // Maximum age of displacement
input double InpICTDisplacementATR=0.8;         // Directional body / pre-displacement ATR
input double InpICTMinGapATR=0.05;
input double InpICTSweepATR=0.05;               // Minimum penetration of reference liquidity
input bool InpICTStructuralStop=false;         // Model swing/zone invalidation
input double InpICTStopPadATR=0.10;
input bool InpICTLiquidityTarget=false;         // Nearest known prior-day/swing liquidity
input double InpICTMinTargetR=1.5;
input bool InpICTRequireHTFBias=false;          // Closed H1 higher highs/lows bias
input bool InpICTRequireKillzone=false;         // NY-local 02-05 or 07-11 only
input int InpICTMinAgreement=1;                 // 1 permits independent setups

input group "12 TRB1 V3 research (ENTRY_V3, M5 only)"
input int InpV3Score=65;                        // Base quality floor; each model adds its offset
input int InpV3ConflictPoints=4;                // Stand down when opposing scores differ by at most this
input int InpV3AdvancedMask=511;                // 1 SMT; 2 Judas; 4 Turtle; 8 MMBM; 16 MMSM; 32 BPR; 64 volume; 128 rejection; 256 mitigation
input string InpV3SMTSymbol="";                 // Broker comparison symbol; empty disables SMT
input bool InpV3SMTInverse=false;               // True for an inversely related comparison symbol
input bool InpV3M1Confirm=false;
input double InpV3EqualATR=0.15;
input double InpV3MinVolatility=0.60;          // Recent ATR / earlier ATR
input int InpV3LimitBars=4;
input double InpV3LimitDistanceATR=4.0;
input double InpV3MaxChaseATR=1.5;
input double InpV3SpreadRisk=0.20;              // Max spread as fraction of initial stop distance
input double InpV3ScaleOutPercent=25.0;         // Percent of original volume per stage; zero disables it
input int InpV3PortfolioPositions=3;           // Account-wide open positions plus pending orders
input double InpV3PortfolioRisk=2.0;            // Initial loss to stop as percent of current equity
input double InpV3CurrencyRisk=1.0;             // Combined risk in positions/orders sharing either currency
input double InpV3PortfolioDailyLoss=2.0;
input bool InpV3AllowDemo=false;                // Tester enabled; chart order submission requires a demo account
input string InpV3JournalRun="";                // Optional journal suffix, e.g. frozen_EURUSD

input group "13 TRB1 V3.1 Strategy Tester research controls"
input int InpV31ResearchCase=0;                 // Registered treatments, see V3.1 notes
input int InpV31Fault=0;                        // 1/2=prepared/response, 3/4=full only, 5/6=partial only
input bool InpV31Excursions=false;               // Observe the next 60 minutes after a stagnation exit

input group "14 TRB1 V3.2 qualification and instrument settings"
input uint InpV32ShadowMask=16384;                // Bit 14 is Turtle Soup
input uint InpV32RestrictedMask=0;                // Restricted models require an approved cell
input string InpV32ValidatedCells="";            // Model/Symbol/L-or-S/Regime/A-or-B, comma separated
input string InpV32ExitProfiles="";              // Model=Policy, comma separated
input int InpV32ATRPeriod=14;                     // Closed-bar ATR for V3 signals and management
input double InpV32MetalRisk=1.0;                 // Percent of equity across precious-metal positions and pending orders
input double InpV32SpreadReward=0.15;             // Maximum spread as a fraction of available reward
input bool InpV32TurtleConfirmed=false;            // Require a second closed candle for Turtle Soup
input int InpV32ResearchCase=0;                   // Tester-only treatment
input bool InpV32JournalTrace=false;              // Detailed diagnostics and post-cancellation quotes
input long InpV32DemoLogin=0;                     // Dedicated demo login for V3 execution
input string InpV32DemoServer="";                 // Dedicated demo server for V3 execution
input int InpV33ExitCase=0;                       // Tester: 0 preset, 1 liquidity, 2 volatility trail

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
   bool m_exit_attempted;
public:
   bool ExitAttempted() { return m_exit_attempted; }
   // Same ticket-close request as CTrade::PositionClose, with an audit comment.
   bool CloseTagged(const ulong ticket,const ulong deviation,const string comment)
   {
      m_exit_attempted=false;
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
      m_exit_attempted=true;
      return OrderSend(m_request,m_result);
   }

   bool Reduce(const ulong ticket,const double volume,const string comment="ORB partial")
   {
      m_exit_attempted=false;
      if(!PositionSelectByTicket(ticket) || volume<=0 || volume>=PositionGetDouble(POSITION_VOLUME)) return false;
      string symbol=PositionGetString(POSITION_SYMBOL);
      MqlTick tick; if(!SymbolInfoTick(symbol,tick)) return false;
      bool buy=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
      ClearStructures();
      m_request.action=TRADE_ACTION_DEAL;
      m_request.position=ticket; m_request.symbol=symbol; m_request.magic=m_magic;
      m_request.volume=volume; m_request.type=(buy ? ORDER_TYPE_SELL : ORDER_TYPE_BUY);
      m_request.price=(buy ? tick.bid : tick.ask); m_request.deviation=m_deviation;
      m_request.type_filling=m_type_filling; m_request.comment=comment;
      if(!OrderCheck(m_request,m_check_result)) return false;
      m_exit_attempted=true;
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
   int pending_direction;
   datetime pending_bar,pending_last_bar;
   double pending_tolerance,pending_buffer;
   ORB_STATE state;
};

struct TradeRecord
{
   ulong id,order;
   datetime opened,closed;
   long opened_msc,closed_msc;
   string tag,exit_reason;
   double net,gross,vin,vout,entry_price,exit_price;
};

struct Blackout { bool daily; datetime from,to; int first,last; };
CORBTrade g_trade;
Session g_sessions[4];
TradeRecord g_records[];
Blackout g_blackouts[];
int g_start[2],g_end[2],g_cutoff[2],g_exit=-1;
int g_atr_handle=INVALID_HANDLE,g_daily_handle=INVALID_HANDLE,g_ema_handle=INVALID_HANDLE;
double g_atr=0,g_daily_atr=0,g_realized=0,g_baseline=0;
datetime g_day=0,g_bar=0,g_minute=0,g_attach_bar=0;
datetime g_news_expiry=0;
bool g_halt=false,g_history_ok=false,g_dirty=true,g_news_ok=false;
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
bool PositionAlive(const ulong id)
{
   for(int i=0;i<PositionsTotal();i++)
      if(PositionGetTicket(i)>0 && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id) return true;
   return false;
}

// ---------------- Risk ledger / restart reconstruction ----------------
bool RefreshHistory(const datetime now)
{
   if(!HistorySelect(0,now)) { g_history_ok=false; Log(0,"History unavailable: entries blocked"); return false; }
   ArrayResize(g_records,0); g_realized=0; g_streak=0;
   int total=HistoryDealsTotal();
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      if(HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || (ulong)HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic) continue;
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(d,DEAL_ENTRY);
      ENUM_DEAL_TYPE type=(ENUM_DEAL_TYPE)HistoryDealGetInteger(d,DEAL_TYPE);
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) continue;
      if(entry!=DEAL_ENTRY_IN && entry!=DEAL_ENTRY_INOUT) continue;
      ulong id=(ulong)HistoryDealGetInteger(d,DEAL_POSITION_ID);
      if(RecordIndex(id)>=0) continue;
      int n=ArraySize(g_records); ArrayResize(g_records,n+1); ZeroMemory(g_records[n]);
      g_records[n].id=id; g_records[n].order=(ulong)HistoryDealGetInteger(d,DEAL_ORDER);
      g_records[n].opened=(datetime)HistoryDealGetInteger(d,DEAL_TIME);
      g_records[n].opened_msc=HistoryDealGetInteger(d,DEAL_TIME_MSC);
      g_records[n].tag=HistoryDealGetString(d,DEAL_COMMENT);
      if(StringFind(g_records[n].tag,"ORB|")!=0)
         g_records[n].tag=HistoryOrderGetString(g_records[n].order,ORDER_COMMENT);
   }
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      int n=RecordIndex((ulong)HistoryDealGetInteger(d,DEAL_POSITION_ID));
      if(n<0) continue; // Include manual/broker closing deals of an owned position.
      double money=HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_SWAP)+
                   HistoryDealGetDouble(d,DEAL_COMMISSION)+HistoryDealGetDouble(d,DEAL_FEE);
      g_records[n].net+=money;
      g_records[n].gross+=HistoryDealGetDouble(d,DEAL_PROFIT);
      datetime t=(datetime)HistoryDealGetInteger(d,DEAL_TIME);
      if(t>=g_day) g_realized+=money;
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(d,DEAL_ENTRY);
      if(entry==DEAL_ENTRY_IN)
      {
         double volume=HistoryDealGetDouble(d,DEAL_VOLUME);
         g_records[n].vin+=volume;
         g_records[n].entry_price+=HistoryDealGetDouble(d,DEAL_PRICE)*volume;
      }
      if(entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY)
      {
         g_records[n].vout+=HistoryDealGetDouble(d,DEAL_VOLUME);
         if(t>=g_records[n].closed)
         {
            g_records[n].closed=t;
            g_records[n].closed_msc=HistoryDealGetInteger(d,DEAL_TIME_MSC);
            g_records[n].exit_price=HistoryDealGetDouble(d,DEAL_PRICE);
            g_records[n].exit_reason=HistoryDealGetString(d,DEAL_COMMENT);
         }
      }
   }
   for(int i=0;i<ArraySize(g_records);i++)
      if(g_records[i].vin>0) g_records[i].entry_price/=g_records[i].vin;
   // Sort completed round trips by final close time, including partial-close P&L.
   datetime times[]; double profits[]; int count=0;
   for(int i=0;i<ArraySize(g_records);i++)
   {
      if(g_records[i].closed<g_day || PositionAlive(g_records[i].id)) continue;
      ArrayResize(times,count+1); ArrayResize(profits,count+1);
      int j=count;
      while(j>0 && times[j-1]>g_records[i].closed)
      { times[j]=times[j-1]; profits[j]=profits[j-1]; j--; }
      times[j]=g_records[i].closed; profits[j]=g_records[i].net; count++;
   }
   for(int i=0;i<count;i++)
   {
      if(profits[i]<-0.0000001) g_streak++; else g_streak=0;
      if(g_streak>=InpMaxConsecutiveLosses && !g_halt)
      {
         g_halt=true; g_halt_cause=HALT_CONSECUTIVE;
         Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),g_halt_cause); GlobalVariablesFlush();
         Log(0,StringFormat("CONSECUTIVE LOSS LIMIT: streak=%d threshold=%d; halt until next broker day",g_streak,InpMaxConsecutiveLosses));
      }
   }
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
                  " history_ok="+(string)g_history_ok;
   if(g_halt) Diagnostic("L2","halt",context);
   if(!g_history_ok) Diagnostic("L2","history_unavailable",context);
   if(g_halt || !g_history_ok) return;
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

bool CalculateOrder(const Session &s,const int direction,double &entry,double &sl,double &tp,double &lots,const double signal_buffer=0,const double structural_sl=0,const double liquidity_tp=0)
{
   MqlTick tick; if(!SymbolInfoTick(_Symbol,tick) || tick.ask<=0 || tick.bid<=0) return Filter(false,"invalid quotes");
   if(InpSpreadFilter && (tick.ask-tick.bid)/_Point>InpMaxSpreadPoints)
      return Filter(false,StringFormat("spread recheck points actual=%.2f max=%.2f",(tick.ask-tick.bid)/_Point,InpMaxSpreadPoints));
   entry=(direction>0 ? tick.ask : tick.bid);
   double boundary=(direction>0 ? s.high : s.low);
   if(InpEntryModel==ENTRY_MULTI &&
      (tick.time<=0 || TimeCurrent()<tick.time || TimeCurrent()-tick.time>=60))
      return Filter(false,"ICT executable quote stale");
   if(InpEntryModel!=ENTRY_BASELINE || InpMaxEntryExtensionATR>0)
   {
      if(tick.ask<tick.bid || direction*(tick.bid-boundary)<=signal_buffer)
         return Filter(false,"V2 breakout no longer valid at execution");
      if(InpMaxEntryExtensionATR>0 && (g_atr<=0 || direction*(entry-boundary)>InpMaxEntryExtensionATR*g_atr))
         return Filter(false,"V2 executable entry extension exceeds ATR cap");
   }
   sl=(direction>0 ? s.low : s.high);
   if(InpStopMode==STOP_MIDPOINT) sl=(s.high+s.low)/2.0;
   if(InpStopMode==STOP_ATR)
   {
      if(g_atr<=0) return Filter(false,"stop ATR unavailable");
      sl=entry-direction*g_atr*InpStopATR;
   }
   if(InpEntryModel==ENTRY_MULTI && InpICTStructuralStop && structural_sl>0) sl=structural_sl;
   sl=(direction>0 ? PriceFloor(sl) : PriceCeil(sl));
   if(direction*(entry-sl)<=0) return Filter(false,"SL on wrong side of entry");
   double risk=MathAbs(entry-sl);
   tp=0;
   if(InpTargetMode!=TARGET_SESSION)
   {
      double reward=(InpTargetMode==TARGET_R ? risk*InpTargetR : (s.high-s.low)*InpTargetRange);
      tp=(direction>0 ? PriceCeil(entry+reward) : PriceFloor(entry-reward));
   }
   if(InpEntryModel==ENTRY_MULTI && InpICTLiquidityTarget && liquidity_tp>0)
   {
      tp=(direction>0 ? PriceFloor(liquidity_tp) : PriceCeil(liquidity_tp));
      if(direction*(tp-entry)<InpICTMinTargetR*risk) return Filter(false,"ICT liquidity target below minimum R");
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

void OpenTrade(Session &s,const int direction,const datetime now,const double signal_buffer=0,const double structural_sl=0,const double liquidity_tp=0,const int model_mask=0)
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
      if(!CalculateOrder(s,direction,entry,sl,tp,lots,signal_buffer,structural_sl,liquidity_tp)) return;
      // Crash-safe reservation before the request can reach the server.
      Save("C"+s.tag,s.trades+1); GlobalVariablesFlush();
      string comment=s.tag;
      if(model_mask>0) comment+="|M"+IntegerToString(model_mask);
      bool sent=g_trade.PositionOpen(_Symbol,direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,lots,entry,sl,tp,comment);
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

// Pure closed-bar predicates, shared with the no-order self-test.
bool MomentumCandle(const MqlRates &bar,const int direction,const double body_fraction,const double close_fraction)
{
   double span=bar.high-bar.low;
   if((direction!=1 && direction!=-1) || span<=0 || bar.open<bar.low || bar.open>bar.high ||
      bar.close<bar.low || bar.close>bar.high) return false;
   double body=direction*(bar.close-bar.open);
   double location=(direction>0 ? bar.close-bar.low : bar.high-bar.close);
   return body>0 && body>=body_fraction*span && location>=close_fraction*span;
}

// -1 invalidation, 0 wait, 1 confirmed retest. A candle must approach the
// boundary, not penetrate beyond tolerance, and close directionally beyond buffer.
int RetestDecision(const MqlRates &bar,const int direction,const double boundary,
                   const double tolerance,const double buffer)
{
   if(direction!=1 && direction!=-1) return -1;
   double extreme=(direction>0 ? bar.low : bar.high);
   double distance=direction*(extreme-boundary);
   if(distance < -tolerance || direction*(bar.close-boundary)<=0) return -1;
   if(distance<=tolerance && direction*(bar.close-boundary)>buffer &&
      direction*(bar.close-bar.open)>0) return 1;
   return 0;
}

bool FailureClose(const double close,const int direction,const double boundary,const double tolerance)
{ return (direction==1 || direction==-1) && direction*(close-boundary)<-tolerance; }

void ResetRetest(Session &s)
{ s.pending_direction=0; s.pending_bar=0; s.pending_last_bar=0; s.pending_tolerance=0; s.pending_buffer=0; }

int RetestSignal(Session &s,const MqlRates &bar,const int fresh,const double buffer)
{
   int seconds=PeriodSeconds(InpSignalTF);
   if(s.pending_direction!=0)
   {
      long elapsed=bar.time-s.pending_bar;
      if(elapsed<=0) return 0;
      if(elapsed>InpRetestBars*seconds || elapsed%seconds!=0 || bar.time-s.pending_last_bar!=seconds) ResetRetest(s);
      else
      {
         s.pending_last_bar=bar.time;
         int direction=s.pending_direction;
         double boundary=(direction>0 ? s.high : s.low);
         int decision=RetestDecision(bar,direction,boundary,s.pending_tolerance,s.pending_buffer);
         if(decision==1) { ResetRetest(s); return direction; }
         if(decision<0) ResetRetest(s);
      }
   }
   if(fresh!=0 && s.pending_direction==0 && g_atr>0)
   {
      s.pending_direction=fresh; s.pending_bar=bar.time; s.pending_last_bar=bar.time;
      s.pending_tolerance=InpRetestToleranceATR*g_atr; s.pending_buffer=buffer;
      Log(1,s.tag+" V2 retest armed");
   }
   return 0;
}

// Deterministic ORB-anchored approximations of discretionary SMC/ICT models.
// Every detector emits only a fresh closed-bar confirmation. Bitmask records
// confluence; it does not multiply orders or lot size.
enum ORB_MODEL_BIT
{
   MODEL_BASE=1, MODEL_MOMENTUM=2, MODEL_RETEST=4, MODEL_CONTINUATION=8,
   MODEL_FVG=16, MODEL_OB=32, MODEL_OTE=64, MODEL_SWEEP=128,
   MODEL_SILVER=256, MODEL_IFVG=512, MODEL_BREAKER=1024, MODEL_PO3=2048
};

int ModelCount(int mask)
{
   int count=0;
   while(mask>0) { count+=mask&1; mask=mask>>1; }
   return count;
}

bool ICTGap(const MqlRates &older,const MqlRates &newer,const int direction,
            const double min_width,double &lo,double &hi)
{
   if(direction==1) { lo=older.high; hi=newer.low; }
   else if(direction==-1) { lo=newer.high; hi=older.low; }
   else return false;
   return lo>0 && hi>lo && hi-lo>=min_width;
}

bool ICTZoneReject(const MqlRates &bar,const int direction,const double lo,const double hi)
{
   if(hi<=lo || lo<=0 || bar.low>hi || bar.high<lo) return false;
   if(direction==1) return bar.close>hi && bar.close>bar.open && bar.low>=lo;
   if(direction==-1) return bar.close<lo && bar.close<bar.open && bar.high<=hi;
   return false;
}

bool ICTSweep(const MqlRates &bar,const int direction,const double level,const double min_depth)
{
   if(direction==1) return bar.low<level-min_depth && bar.close>level;
   if(direction==-1) return bar.high>level+min_depth && bar.close<level;
   return false;
}

bool ICTOTE(const int direction,const double origin,const double extreme,double &lo,double &hi)
{
   double span=direction*(extreme-origin);
   if((direction!=1 && direction!=-1) || span<=0) return false;
   double a=extreme-direction*0.62*span,b=extreme-direction*0.79*span;
   lo=MathMin(a,b); hi=MathMax(a,b);
   return lo>0 && hi>lo;
}

bool ICTNYWindow(const datetime server,const bool silver)
{
   MqlDateTime ny;
   TimeToStruct(ORB_LocalNow(server,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST),ny);
   int m=ny.hour*60+ny.min;
   if(silver) return (m>=180 && m<240)||(m>=600 && m<660)||(m>=840 && m<900);
   return (m>=120 && m<300)||(m>=420 && m<660);
}

bool ICTBias(const int direction)
{
   MqlRates h[]; ArraySetAsSeries(h,true);
   if(CopyRates(_Symbol,PERIOD_H1,1,2,h)!=2 || h[0].time-h[1].time!=3600) return false;
   return direction*(h[0].high-h[1].high)>0 && direction*(h[0].low-h[1].low)>0;
}

bool ICTZoneIntact(const MqlRates &bars[],const int start,const int direction,const double lo,const double hi)
{
   for(int j=start;j>=2;j--)
      if(direction==1 ? bars[j].low<lo : bars[j].high>hi) return false;
   return true;
}

bool ICTFirstZoneTouch(const MqlRates &bars[],const int start,const double lo,const double hi)
{
   for(int j=start;j>=2;j--)
      if(bars[j].low<=hi && bars[j].high>=lo) return false;
   return true;
}

double ICTLiquidityTarget(const MqlRates &bars[],const int direction,const double reference)
{
   double best=0;
   MqlRates daily[]; ArraySetAsSeries(daily,true);
   if(CopyRates(_Symbol,PERIOD_D1,1,1,daily)==1)
   {
      double p=(direction>0 ? daily[0].high : daily[0].low);
      if(direction*(p-reference)>0) best=p;
   }
   // Confirmed 1-left/1-right pivot, excluding signal and live candles.
   for(int j=3;j<MathMin(ArraySize(bars)-1,InpICTStructureBars+3);j++)
   {
      double p=(direction>0 ? bars[j].high : bars[j].low);
      bool pivot=(direction>0 ? p>bars[j-1].high && p>bars[j+1].high :
                                p<bars[j-1].low && p<bars[j+1].low);
      if(pivot && direction*(p-reference)>0 && (best==0 || direction*(p-best)<0)) best=p;
   }
   return best;
}

// One directional candidate from all enabled detectors. Range anchor and
// common guards remain mandatory. Prior ATR at displacement is read by shift;
// no unclosed data or future swing confirmation is used.
int ICTSignals(Session &s,const MqlRates &bars[],const int fresh,const double buffer,
               const datetime now,double &execution_buffer,double &structural_sl,double &liquidity_tp,int &mask)
{
   mask=0; structural_sl=0; liquidity_tp=0;
   int seconds=PeriodSeconds(InpSignalTF);
   int n=ArraySize(bars);
   if(n<3 || bars[1].time<s.w.range_end || bars[1].time<g_attach_bar ||
      bars[1].time+seconds!=bars[0].time || bars[2].time+seconds!=bars[1].time ||
      now<bars[0].time || now-bars[0].time>=60)
   { ResetRetest(s); return 0; }

   int retest=0;
   double retest_buffer=(s.pending_direction!=0 ? s.pending_buffer : buffer);
   if(InpMultiRetest) retest=RetestSignal(s,bars[1],fresh,buffer);
   else ResetRetest(s);
   int direction=(bars[1].close>s.high+buffer ? 1 : (bars[1].close<s.low-buffer ? -1 : 0));
   // A retest retains its original buffered threshold.
   if(direction==0 && retest!=0 && retest*(bars[1].close-(retest>0 ? s.high : s.low))>retest_buffer)
   { direction=retest; execution_buffer=retest_buffer; }
   if(direction==0) return 0;
   double boundary=(direction>0 ? s.high : s.low);
   if(InpICTRequireKillzone && !ICTNYWindow(now,false)) return 0;
   if(InpICTRequireHTFBias && !ICTBias(direction)) return 0;
   if(InpMultiBaseline && fresh==direction) mask|=MODEL_BASE;
   if(InpMultiMomentum && fresh==direction &&
      MomentumCandle(bars[1],direction,InpMomentumBody,InpMomentumClose)) mask|=MODEL_MOMENTUM;
   if(InpMultiRetest && retest==direction)
   {
      mask|=MODEL_RETEST;
      execution_buffer=MathMax(execution_buffer,retest_buffer);
      if(g_atr>0) structural_sl=(direction>0 ? bars[1].low : bars[1].high)-direction*g_atr*InpICTStopPadATR;
   }

   // PO3 approximation: opening range accumulation, an observed raid of
   // the opposite boundary, then a fresh directional displacement breakout.
   double po3_atr=0;
   if(InpMultiPO3 && fresh==direction && BufferValue(g_atr_handle,2,po3_atr) && po3_atr>0 &&
      MomentumCandle(bars[1],direction,InpMomentumBody,InpMomentumClose) &&
      direction*(bars[1].close-bars[1].open)>=InpICTDisplacementATR*po3_atr)
   {
      double level=(direction>0 ? s.low : s.high);
      for(int j=2;j<=MathMin(InpICTSetupBars+1,n-1);j++)
      {
         if(bars[j].time<s.w.range_end || bars[j].time<g_attach_bar ||
            bars[j-1].time-bars[j].time!=seconds) break;
         if(ICTSweep(bars[j],direction,level,InpICTSweepATR*po3_atr))
         {
            mask|=MODEL_PO3;
            structural_sl=(direction>0 ? bars[j].low : bars[j].high)-direction*po3_atr*InpICTStopPadATR;
            break;
         }
      }
   }

   // Scan already-closed impulses, youngest first. A fresh signal must be
   // today's first rejection of that zone; stale/history-gapped patterns fail.
   for(int k=2;k<=InpICTSetupBars+1 && k+InpICTStructureBars<n;k++)
   {
      if(bars[k].time<s.w.range_end || bars[k].time<g_attach_bar) break;
      bool contiguous=true;
      for(int j=1;j<MathMin(n-1,k+InpICTStructureBars+5);j++)
         if(bars[j].time-bars[j+1].time!=seconds) { contiguous=false; break; }
      if(!contiguous) continue;
      double atr=0;
      if(!BufferValue(g_atr_handle,k+1,atr) || atr<=0) continue;
      double prior_hi=-DBL_MAX,prior_lo=DBL_MAX;
      for(int j=k+1;j<=k+InpICTStructureBars;j++)
      { prior_hi=MathMax(prior_hi,bars[j].high); prior_lo=MathMin(prior_lo,bars[j].low); }
      double prior=(direction>0 ? prior_hi : prior_lo);
      bool displacement=MomentumCandle(bars[k],direction,InpMomentumBody,InpMomentumClose) &&
                        direction*(bars[k].close-bars[k].open)>=InpICTDisplacementATR*atr &&
                        direction*(bars[k].close-prior)>0 &&
                        direction*(bars[k].close-boundary)>buffer;
      if(!displacement) continue;

      // Require the impulse to originate at a fresh ORB breakout, not an
      // unrelated trend occurring long after the opening range was broken.
      bool orb_origin=direction*(bars[k+1].close-boundary)<=buffer;
      if(!orb_origin && k+2<n)
         orb_origin=direction*(bars[k+2].close-boundary)<=buffer && direction*(bars[k+1].close-boundary)>buffer;
      if(!orb_origin) continue;
      int local=0;
      double stop=(direction>0 ? bars[1].low : bars[1].high);
      double gap_lo=0,gap_hi=0;
      bool gap=k>=3 && ICTGap(bars[k+1],bars[k-1],direction,InpICTMinGapATR*atr,gap_lo,gap_hi);
      bool fvg=gap && ICTZoneIntact(bars,k-2,direction,gap_lo,gap_hi) &&
               ICTFirstZoneTouch(bars,k-2,gap_lo,gap_hi) && ICTZoneReject(bars[1],direction,gap_lo,gap_hi);
      if(InpMultiFVG && fvg)
      { local|=MODEL_FVG; stop=(direction>0 ? MathMin(stop,gap_lo) : MathMax(stop,gap_hi)); }

      // Compact consolidation after impulse, followed by a new high/low.
      if(InpMultiContinuation && k>=3 && k<=5)
      {
         double hi=-DBL_MAX,lo=DBL_MAX; bool outside=true;
         for(int j=k-1;j>=2;j--)
         {
            hi=MathMax(hi,bars[j].high); lo=MathMin(lo,bars[j].low);
            if(direction*(bars[j].close-boundary)<=0) outside=false;
         }
         double trigger=(direction>0 ? hi : lo);
         if(outside && hi-lo<=atr && direction*(bars[1].close-trigger)>0 &&
            MomentumCandle(bars[1],direction,InpMomentumBody,InpMomentumClose))
         { local|=MODEL_CONTINUATION; stop=(direction>0 ? MathMin(stop,lo) : MathMax(stop,hi)); }
      }

      // Last opposing candle immediately before displacement (bounded search).
      int ob=0;
      for(int j=k+1;j<=MathMin(k+3,n-1);j++)
         if(direction*(bars[j].close-bars[j].open)<0) { ob=j; break; }
      if(InpMultiOrderBlock && ob>0 && ICTZoneIntact(bars,k-1,direction,bars[ob].low,bars[ob].high) &&
         ICTFirstZoneTouch(bars,k-1,bars[ob].low,bars[ob].high) &&
         ICTZoneReject(bars[1],direction,bars[ob].low,bars[ob].high))
      { local|=MODEL_OB; stop=(direction>0 ? MathMin(stop,bars[ob].low) : MathMax(stop,bars[ob].high)); }

      double origin=(direction>0 ? MathMin(bars[k+1].low,bars[k].low) : MathMax(bars[k+1].high,bars[k].high));
      double extreme=(direction>0 ? bars[k].high : bars[k].low);
      double ote_lo=0,ote_hi=0;
      if(InpMultiOTE && ICTOTE(direction,origin,extreme,ote_lo,ote_hi) &&
         ICTZoneIntact(bars,k-1,direction,ote_lo,ote_hi) && ICTFirstZoneTouch(bars,k-1,ote_lo,ote_hi) &&
         ICTZoneReject(bars[1],direction,ote_lo,ote_hi))
      { local|=MODEL_OTE; stop=(direction>0 ? MathMin(stop,origin) : MathMax(stop,origin)); }

      // Sweep of opposite ORB boundary or earlier rolling liquidity, followed
      // by directional structure break/displacement and FVG retest.
      bool swept=false; double sweep_extreme=0;
      for(int j=k+1;j<=MathMin(k+4,n-InpICTStructureBars-1);j++)
      {
         if(bars[j].time<s.w.range_end || bars[j].time<g_attach_bar) break;
         double level=(direction>0 ? s.low : s.high);
         double rolling=(direction>0 ? DBL_MAX : -DBL_MAX);
         for(int q=j+1;q<=j+InpICTStructureBars;q++)
            rolling=(direction>0 ? MathMin(rolling,bars[q].low) : MathMax(rolling,bars[q].high));
         if(ICTSweep(bars[j],direction,level,InpICTSweepATR*atr) ||
            ICTSweep(bars[j],direction,rolling,InpICTSweepATR*atr))
         { swept=true; sweep_extreme=(direction>0 ? bars[j].low : bars[j].high); break; }
      }
      if(InpMultiSweepMSS && swept && fvg)
      { local|=MODEL_SWEEP; stop=(direction>0 ? MathMin(stop,sweep_extreme) : MathMax(stop,sweep_extreme)); }
      if(InpMultiSilverBullet && swept && fvg && ICTNYWindow(bars[k].time,true) && ICTNYWindow(bars[1].time,true) && ICTNYWindow(now,true))
      { local|=MODEL_SILVER; stop=(direction>0 ? MathMin(stop,sweep_extreme) : MathMax(stop,sweep_extreme)); }

      // Inversion FVG: a pre-existing opposing gap is closed through by the
      // structure-breaking impulse, then first retested from the new side.
      if(InpMultiIFVG)
      {
         for(int j=k+1;j<=MathMin(k+4,n-3);j++)
         {
            double il=0,ih=0;
            if(!ICTGap(bars[j+2],bars[j],-direction,InpICTMinGapATR*atr,il,ih)) continue;
            double edge=(direction>0 ? ih : il);
            if(direction*(bars[k].close-edge)<=0 || direction*(bars[k+1].close-edge)>0) continue;
            if(ICTZoneIntact(bars,k-1,direction,il,ih) && ICTFirstZoneTouch(bars,k-1,il,ih) &&
               ICTZoneReject(bars[1],direction,il,ih))
            { local|=MODEL_IFVG; stop=(direction>0 ? MathMin(stop,il) : MathMax(stop,ih)); break; }
         }
      }
      // Breaker approximation: locate a prior opposing order-block candle
      // that supported an opposing displacement, then was broken by the
      // current structure shift and receives its first rejection as a flip.
      if(InpMultiBreaker)
      {
         for(int j=k+2;j<=MathMin(k+5,n-2);j++)
         {
            if(direction*(bars[j].close-bars[j].open)<=0 ||
               !MomentumCandle(bars[j-1],-direction,InpMomentumBody,InpMomentumClose) ||
               direction*(bars[j-1].close-(direction>0 ? bars[j].low : bars[j].high))>=0) continue;
            double bl=bars[j].low,bh=bars[j].high;
            double edge=(direction>0 ? bh : bl);
            if(direction*(bars[k].close-edge)<=0 || direction*(bars[k+1].close-edge)>0) continue;
            if(ICTZoneIntact(bars,k-1,direction,bl,bh) && ICTFirstZoneTouch(bars,k-1,bl,bh) &&
               ICTZoneReject(bars[1],direction,bl,bh))
            { local|=MODEL_BREAKER; stop=(direction>0 ? MathMin(stop,bl) : MathMax(stop,bh)); break; }
         }
      }
      if(local!=0)
      {
         // Youngest matching impulse owns the structure stop; other models
         // add attribution only. No arbitrary risk multiplier from agreement.
         if((mask & (MODEL_CONTINUATION|MODEL_FVG|MODEL_OB|MODEL_OTE|MODEL_SWEEP|MODEL_SILVER|MODEL_IFVG|MODEL_BREAKER))==0)
            structural_sl=stop-direction*atr*InpICTStopPadATR;
         mask|=local;
      }
   }
   if(ModelCount(mask)<InpICTMinAgreement || direction*(bars[1].close-boundary)<=execution_buffer) return 0;
   if(InpICTLiquidityTarget) liquidity_tp=ICTLiquidityTarget(bars,direction,bars[1].close);
   return direction;
}

void Evaluate(const datetime now,const bool touch)
{
   if(g_halt || !g_history_ok)
   {
      for(int i=0;i<4;i++) ResetRetest(g_sessions[i]);
      return;
   }
   // An ambiguous prior submission on either session is a symbol-wide
   // entry block in multi mode; do not use a different model to bypass it.
   if(InpEntryModel==ENTRY_MULTI)
   {
      for(int j=0;j<4;j++)
      {
         if(!g_sessions[j].valid) continue;
         if(Saved("U"+g_sessions[j].tag)>0 ||
            Saved("C"+g_sessions[j].tag)>ConfirmedSessionTrades(g_sessions[j]))
         {
            for(int q=0;q<4;q++) ResetRetest(g_sessions[q]);
            DiagnosticEntry("multi uncertain/reserved order",now); return;
         }
      }
   }
   bool busy=SymbolBusy();
   if(busy && !touch)
   {
      for(int i=0;i<4;i++) ResetRetest(g_sessions[i]);
      DiagnosticEntry("evaluate",now); return;
   }
   double buffer=(InpBufferMode==BUFFER_POINTS ? InpBufferPoints*_Point : g_atr*InpBufferATR);
   if(InpBufferMode==BUFFER_ATR && g_atr<=0)
   {
      for(int i=0;i<4;i++) ResetRetest(g_sessions[i]);
      return;
   }
   MqlRates bars[]; ArraySetAsSeries(bars,true);
   int requested=(InpEntryModel==ENTRY_MULTI ? InpICTSetupBars+2*InpICTStructureBars+9 : 3);
   if(!touch && CopyRates(_Symbol,InpSignalTF,0,requested,bars)!=requested)
   {
      for(int i=0;i<4;i++) ResetRetest(g_sessions[i]);
      Diagnostic("L1","confirmation_bars_unavailable",StringFormat("timeframe=%d requested=%d array_size=%d last_error=%d",(int)InpSignalTF,requested,ArraySize(bars),GetLastError())); return;
   }
   MqlTick tick; if(touch && !SymbolInfoTick(_Symbol,tick)) return;
   datetime current_bar=iTime(_Symbol,InpSignalTF,0);
   if(current_bar<=0)
   { Diagnostic("L1","current_bar_unavailable",StringFormat("timeframe=%d current_bar=%I64d last_error=%d",(int)InpSignalTF,(long)current_bar,GetLastError())); return; }
   for(int i=0;i<4;i++)
   {
      if(!g_sessions[i].valid || !g_sessions[i].ready || now<g_sessions[i].w.range_end ||
         now>=EntryDeadline(g_sessions[i]) || SessionEntryBlocked(g_sessions[i])) continue;
      int direction=0;
      double execution_buffer=buffer,structural_sl=0,liquidity_tp=0;
      int model_mask=0;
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
         if(InpEntryModel==ENTRY_MULTI)
            direction=ICTSignals(g_sessions[i],bars,direction,buffer,now,execution_buffer,structural_sl,liquidity_tp,model_mask);
         if(InpEntryModel==ENTRY_MOMENTUM && direction!=0 &&
            !MomentumCandle(bars[1],direction,InpMomentumBody,InpMomentumClose))
         { Filter(false,"V2 weak directional breakout candle"); direction=0; }
         if(InpEntryModel==ENTRY_RETEST)
         {
            int seconds=PeriodSeconds(InpSignalTF);
            if(bars[1].time<g_sessions[i].w.range_end || bars[1].time+seconds!=bars[0].time ||
               bars[2].time+seconds!=bars[1].time || now-bars[0].time>=60)
            { ResetRetest(g_sessions[i]); continue; }
            if(g_sessions[i].pending_direction!=0) execution_buffer=g_sessions[i].pending_buffer;
            direction=RetestSignal(g_sessions[i],bars[1],direction,buffer);
         }
      }
      // Keep touch baselines current while a position is open; never replay a
      // crossing that occurred before the position finished closing.
      if(busy || direction==0 || g_sessions[i].attempt_bar==current_bar) continue;
      g_sessions[i].attempt_bar=current_bar; Save("A"+g_sessions[i].tag,(double)current_bar);
      if(!EntryFilters(g_sessions[i],direction,price,now)) continue;
      Log(1,g_sessions[i].tag+(touch ? " touch crossing " : " confirmed close crossing ")+(direction>0 ? "LONG" : "SHORT"));
      if(InpEntryModel==ENTRY_MULTI)
         Log(1,StringFormat("%s ICT models mask=%d count=%d structural_sl=%s liquidity_tp=%s",g_sessions[i].tag,model_mask,ModelCount(model_mask),DoubleToString(structural_sl,_Digits),DoubleToString(liquidity_tp,_Digits)));
      OpenTrade(g_sessions[i],direction,now,execution_buffer,structural_sl,liquidity_tp,model_mask);
      if(SymbolBusy() || ((InpEntryModel==ENTRY_RETEST || InpEntryModel==ENTRY_MULTI) && Saved("U"+g_sessions[i].tag)>0))
      {
         for(int j=0;j<4;j++) ResetRetest(g_sessions[j]);
         return;
      }
   }
}

// ---------------- Trade Manager ----------------
string CloseComment(const string reason)
{
   if(reason=="failed breakout") return "ORB|FAILBREAK";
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
   // Strategy invalidation is a separate, explicit opt-in exit. Existing risk,
   // time and recovery holds remain unchanged.
   if(reason=="failed breakout" && InpFailedBreakoutExit) return false;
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
            if(InpFailedBreakoutExit && StringFind(tag,expected)==0) Save(PositionKey(id,"FB"),PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? hi : lo);
             Save(PositionKey(id,"W"),hi-lo);
            Save(PositionKey(id,"E"),(double)(InpHardExit ? w.exit_time : w.end));
            found=true;
         }
      }
      if(!found || original_sl<=0) return false;
   }
   else
   {
      if(InpFailedBreakoutExit && StringFind(tag,g_sessions[s].tag)==0)
         Save(PositionKey(id,"FB"),PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? g_sessions[s].high : g_sessions[s].low);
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

// Recover the exact session boundary from its original entry tag. Never
// substitute the current day's range for an older position.
bool FailureBoundary(const ulong id,const int direction,double &boundary)
{
   boundary=Saved(PositionKey(id,"FB"));
   if(boundary>0) return true;
   datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
   string tag=PositionGetString(POSITION_COMMENT);
   int record=RecordIndex(id);
   if(record>=0 && StringFind(g_records[record].tag,"ORB|")==0) tag=g_records[record].tag;
   for(int j=0;j<2;j++)
   {
      if(!Enabled(j)) continue;
      datetime day=ORB_Midnight(ORB_LocalNow(opened,Zone(j),InpBrokerUTCMinutes,InpBrokerDST));
      for(int back=0;back<2;back++)
      {
         ORB_Window w;
         if(!ORB_MakeWindow(day-back*86400,Zone(j),InpBrokerUTCMinutes,InpBrokerDST,
                           g_start[j],g_end[j],g_cutoff[j],InpRangeMinutes,g_exit,w)) continue;
         string expected="ORB|"+IntegerToString(j)+"|"+ORB_DateKey(w.day);
         if(StringFind(tag,expected)!=0 || opened<w.range_end || opened>=w.cutoff) continue;
         double hi=0,lo=0; int n=0; string why="";
         if(!ORB_Range(_Symbol,w.start,w.range_end,hi,lo,n,why)) return false;
         boundary=(direction>0 ? hi : lo);
         Save(PositionKey(id,"FB"),boundary); GlobalVariablesFlush(); return true;
      }
   }
   return false;
}

bool FailedBreakout(const ulong id,const int direction,const datetime now)
{
   if(!InpFailedBreakoutExit) return false;
   // Latch a confirmed invalidation across retries/restarts.
   if(Saved(PositionKey(id,"FX"))>0) return true;
   datetime current=iTime(_Symbol,InpSignalTF,0);
   if(current<=0 || current==g_bar || now<current || now-current>=60) return false;
   double boundary=0;
   if(!FailureBoundary(id,direction,boundary)) { Log(1,"V2 failure boundary unavailable; retain hard SL"); return false; }
   if(InpFailureToleranceATR>0 && g_atr<=0) return false;
   double tolerance=InpFailureToleranceATR*g_atr;
   datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
   MqlRates bars[]; ArraySetAsSeries(bars,true);
   if(CopyRates(_Symbol,InpSignalTF,1,InpFailureBars,bars)!=InpFailureBars) return false;
   int seconds=PeriodSeconds(InpSignalTF);
   for(int i=0;i<InpFailureBars;i++)
      if(bars[i].time<opened || bars[i].time!=current-(i+1)*seconds ||
         !FailureClose(bars[i].close,direction,boundary,tolerance)) return false;
   Save(PositionKey(id,"FX"),1); GlobalVariablesFlush();
   Log(1,StringFormat("V2 failed breakout position=%I64u boundary=%s bars=%d",id,
                      DoubleToString(boundary,_Digits),InpFailureBars));
   return true;
}

#include "../strategies/ORB_V3.mqh"

void ManagePositions(const datetime now)
{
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
      if((InpEntryModel==ENTRY_V3 || StringFind(PositionGetString(POSITION_COMMENT),"|V")>=0) && V3Manage(ticket,now))
         continue;
      if(PositionGetDouble(POSITION_SL)<=0) { CloseManaged(ticket,"missing mandatory hard SL"); continue; }
      if(!RecoverPosition(ticket)) { CloseManaged(ticket,"original risk/session cannot be recovered safely"); continue; }
      if(!PositionSelectByTicket(ticket)) continue;
      ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
      datetime end=(datetime)Saved(PositionKey(id,"E"));
      if((InpHardExit || InpTargetMode==TARGET_SESSION) && now>=end && !HoldLosingSelected("session hard time exit"))
      { CloseManaged(ticket,"session hard time exit"); continue; }
      int direction=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
      if(FailedBreakout(id,direction,now))
      {
         if(CloseManaged(ticket,"failed breakout")) continue;
         if(!PositionSelectByTicket(ticket) || !ManagedSelected()) continue;
      }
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
   if(InpEntryModel<ENTRY_BASELINE || InpEntryModel>ENTRY_V3 ||
      (InpEntryModel!=ENTRY_BASELINE && InpTouchEntry) ||
      !MathIsValidNumber(InpMomentumBody) || InpMomentumBody<=0 || InpMomentumBody>1 ||
      !MathIsValidNumber(InpMomentumClose) || InpMomentumClose<0.5 || InpMomentumClose>1 ||
      InpRetestBars<1 || InpRetestBars>60 ||
      !MathIsValidNumber(InpRetestToleranceATR) || InpRetestToleranceATR<0 ||
      !MathIsValidNumber(InpMaxEntryExtensionATR) || InpMaxEntryExtensionATR<0 ||
      InpFailureBars<1 || InpFailureBars>20 ||
      !MathIsValidNumber(InpFailureToleranceATR) || InpFailureToleranceATR<0) return false;
   if(InpICTStructureBars<2 || InpICTStructureBars>60 || InpICTSetupBars<3 || InpICTSetupBars>60 ||
      !MathIsValidNumber(InpICTDisplacementATR) || InpICTDisplacementATR<=0 ||
      !MathIsValidNumber(InpICTMinGapATR) || InpICTMinGapATR<0 ||
      !MathIsValidNumber(InpICTSweepATR) || InpICTSweepATR<0 ||
      !MathIsValidNumber(InpICTStopPadATR) || InpICTStopPadATR<0 ||
      !MathIsValidNumber(InpICTMinTargetR) || InpICTMinTargetR<=0 ||
      InpICTMinAgreement<1 || InpICTMinAgreement>12) return false;
   if(InpEntryModel==ENTRY_MULTI && !(InpMultiBaseline || InpMultiMomentum || InpMultiRetest || InpMultiContinuation ||
      InpMultiFVG || InpMultiOrderBlock || InpMultiOTE || InpMultiSweepMSS || InpMultiSilverBullet || InpMultiIFVG || InpMultiBreaker || InpMultiPO3)) return false;
   int enabled_models=(int)InpMultiBaseline+(int)InpMultiMomentum+(int)InpMultiRetest+(int)InpMultiContinuation+
      (int)InpMultiFVG+(int)InpMultiOrderBlock+(int)InpMultiOTE+(int)InpMultiSweepMSS+(int)InpMultiSilverBullet+
      (int)InpMultiIFVG+(int)InpMultiBreaker+(int)InpMultiPO3;
   if(InpEntryModel==ENTRY_MULTI && InpICTMinAgreement>enabled_models) return false;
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
   if(!ValidateInputs() || !V3Validate()) { Log(0,"Invalid inputs; see README constraints"); return INIT_PARAMETERS_INCORRECT; }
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
   if(!V3Init()) return INIT_FAILED;
   datetime now=TimeCurrent();
   MqlDateTime date; TimeToStruct(now,date);
   if(date.year<2007) { Log(0,"Only dates from 2007 onward are supported by DST rules"); return INIT_FAILED; }
   DailyReset(now); RefreshHistory(now); UpdateIndicators(); UpdateSessions(now);
   if(InpEntryModel==ENTRY_V3 && g_history_ok) V3Outcomes();
   g_bar=iTime(_Symbol,InpSignalTF,0); // Never act on a confirmation that pre-dates attachment.
   g_attach_bar=g_bar;
   g_minute=now/60; DrawPanel();
   Log(1,"Initialized: explicit broker offset "+IntegerToString(InpBrokerUTCMinutes)+" minutes, "+EnumToString(InpBrokerDST));
   Log(1,"Protected losing positions held through EA exits: "+(string)InpHoldLosingToSL);
   Log(1,InpMaxDailyLoss==0 ? "Daily equity loss limit: DISABLED" :
         StringFormat("Daily equity loss limit: %.2f%%",InpMaxDailyLoss));
   Log(1,InpMaxTrades==0 ? "Session entry count: UNLIMITED; fresh signals and one position per symbol still required" :
         StringFormat("Session entry count limit: %d",InpMaxTrades));
   if(!InpNewsFilter) Log(1,"News filter disabled by input");
   Log(1,"V2 entry model="+EnumToString(InpEntryModel)+" failure exit="+(string)InpFailedBreakoutExit);
   return INIT_SUCCEEDED;
}

void OnTick()
{
   datetime now=TimeCurrent(); DailyReset(now);
   if(g_dirty)
   {
      if(RefreshHistory(InpEntryModel==ENTRY_V3 ? now+60 : now) && InpEntryModel==ENTRY_V3)
         V3Outcomes();
   }
   bool minute=(now/60!=g_minute);
   datetime bar=iTime(_Symbol,InpSignalTF,0);
   bool new_bar=(bar>0 && bar!=g_bar);
   if(minute || new_bar)
   {
      g_minute=now/60; UpdateIndicators(); UpdateSessions(now);
   }
   if(InpEntryModel==ENTRY_V3)
   {
      V3MonitorPortfolio(now);
      V31ObserveExcursions(now);
      V32ObservePending(now);
   }
   ManagePositions(now);
   if(g_dirty)
   {
      // In a delayed tester fill the resulting deal can be stamped later
      // than the quote that started this OnTick. History contains only deals
      // the terminal has received.
      if(RefreshHistory(InpEntryModel==ENTRY_V3 ? now+60 : now) && InpEntryModel==ENTRY_V3)
         V3Outcomes();
      UpdateSessions(now);
   }
   if(new_bar)
   {
      g_bar=bar;
      if(InpEntryModel==ENTRY_V3) V3Evaluate(now);
      else if(!InpTouchEntry) Evaluate(now,false);
   }
   if(InpTouchEntry) Evaluate(now,true);
   if(minute || new_bar) DrawPanel();
}

void OnTradeTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result)
{
   if(InpEntryModel==ENTRY_V3 && trans.type==TRADE_TRANSACTION_HISTORY_ADD && trans.order>0)
   {
      V31PendingOutcome(trans.order);
      g_dirty=true;
   }
   if(trans.type!=TRADE_TRANSACTION_DEAL_ADD || trans.deal==0) return;
   g_dirty=true;
   datetime through=TimeCurrent();
   if(InpEntryModel==ENTRY_V3 && HistoryDealSelect(trans.deal))
      through=(datetime)MathMax(through,HistoryDealGetInteger(trans.deal,DEAL_TIME));
   if(!RefreshHistory(through)) return;
   ulong id=(ulong)HistoryDealGetInteger(trans.deal,DEAL_POSITION_ID);
   int r=RecordIndex(id); if(r<0) return;
   ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(trans.deal,DEAL_ENTRY);
   ENUM_DEAL_TYPE side=(ENUM_DEAL_TYPE)HistoryDealGetInteger(trans.deal,DEAL_TYPE);
   if(side!=DEAL_TYPE_BUY && side!=DEAL_TYPE_SELL) return;
   double sl=HistoryOrderGetDouble(g_records[r].order,ORDER_SL),tp=HistoryOrderGetDouble(g_records[r].order,ORDER_TP);
   if(InpEntryModel==ENTRY_V3)
   {
      if(entry==DEAL_ENTRY_IN)
      {
         V3Signal plan;
         if(V3Load(V3RecordID(r),plan)) V3CaptureRisk(r,plan);
      }
      V3ReconcileIntent();
      if(entry!=DEAL_ENTRY_IN) V3Outcomes();
   }
   if(entry==DEAL_ENTRY_IN)
   {
      for(int i=0;i<PositionsTotal();i++)
      {
         ulong ticket=PositionGetTicket(i);
         if(ticket>0 && ManagedSelected() && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id && V3RecordID(r)==0)
            RecoverPosition(ticket);
      }
   }
   string action=(entry==DEAL_ENTRY_IN ? "OPEN " : (PositionAlive(id) ? "PARTIAL CLOSE " : "CLOSE "));
   // On closing deals the deal direction is the opposite of the original position.
   bool long_position=(entry==DEAL_ENTRY_IN ? side==DEAL_TYPE_BUY : side==DEAL_TYPE_SELL);
   Notify(StringFormat("ORB %s %s%s entry=%s fill=%s SL=%s TP=%s lots=%.8f",_Symbol,action,
          long_position ? "LONG" : "SHORT",DoubleToString(g_records[r].entry_price,_Digits),
          DoubleToString(HistoryDealGetDouble(trans.deal,DEAL_PRICE),_Digits),DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),
          HistoryDealGetDouble(trans.deal,DEAL_VOLUME)));
   UpdateSessions(TimeCurrent()); DrawPanel();
}

void OnDeinit(const int reason)
{
   if(g_v3_journal!=INVALID_HANDLE && RefreshHistory(TimeCurrent()+60)) V3Outcomes();
   V3Deinit();
   GlobalVariablesFlush();
   if(g_atr_handle!=INVALID_HANDLE) IndicatorRelease(g_atr_handle);
   if(g_daily_handle!=INVALID_HANDLE) IndicatorRelease(g_daily_handle);
   if(g_ema_handle!=INVALID_HANDLE) IndicatorRelease(g_ema_handle);
   if(g_objects!="") ObjectsDeleteAll(0,g_objects);
}
