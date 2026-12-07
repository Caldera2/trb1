// Standalone price observer. Frozen trading and position events are never registered.
#define OnInit V42UnusedInit
#define OnTick V42UnusedTick
#define OnTradeTransaction V42UnusedTransaction
#define OnDeinit V42UnusedDeinit
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnTradeTransaction
#undef OnDeinit
#include "ORB_V42_Diagnostics.mqh"

input bool InpV42TesterSmoke=false;
input long InpV42From=0;  // Inclusive broker-wall epoch seconds
input long InpV42Until=0; // Exclusive broker-wall epoch seconds

// Later start protects the sealed period even during normal rolling context warm-up.
const datetime V42_FORWARD_START=D'2027.09.01';
const datetime V42_HOLDOUT_START=D'2026.12.01';
#define V42_QUOTE_CAP 8192
struct V42Quote { long stamp; double bid,ask; };
V42Quote tape[V42_QUOTE_CAP];
int journal=INVALID_HANDLE, exposure=INVALID_HANDLE, v42_tape_file=INVALID_HANDLE;
int quote_count=0;
datetime open_bar=0;
long last_quote=0,total_quotes=0,rows_written=0;
bool record_failed=false;
string run_prefix="";

bool V42EpochAllowed(const bool tester,const bool smoke, const datetime from,const datetime until)
{
   if(from<=0 || from>=until) return false;
   if(tester) return smoke && until<=V42_HOLDOUT_START && until-from<=10*86400;
   return !smoke && from>=V42_FORWARD_START;
}

bool V42SimpleName(const string value)
{
   if(StringLen(value)<1 || StringLen(value)>48) return false;
   for(int i=0;i<StringLen(value);i++)
   {
      ushort c=StringGetCharacter(value,i);
      if(!(c>='a' && c<='z') && !(c>='A' && c<='Z') && !(c>='0' && c<='9') && c!='_' && c!='-')
         return false;
   }
   return true;
}

bool V42Instrument()
{
   return _Symbol=="EURUSD" || _Symbol=="GBPUSD" || _Symbol=="USDJPY" || _Symbol=="XAUUSD" || _Symbol=="XAGUSD";
}

void V42RouteExposure(const V3Model model,const int nominal_session_id,const int direction,
                      const datetime now,const bool scheduled,const bool available,const string reason)
{
   if(exposure!=INVALID_HANDLE && FileWrite(exposure,(long)now,(long)open_bar,_Symbol,
        V3_MODEL_NAMES[model],nominal_session_id,direction,scheduled,available,reason)==0)
      record_failed=true;
}

void V42RefreshSessions(const datetime now)
{
   for(int id=0;id<2;id++)
   {
      datetime local=ORB_LocalNow(now,Zone(id),InpBrokerUTCMinutes,InpBrokerDST);
      for(int prior=0;prior<2;prior++)
      {
         int slot=id*2+prior;
         datetime day=ORB_Midnight(local)-prior*86400;
         string tag="ORB|"+IntegerToString(id)+"|"+ORB_DateKey(day);
         if(g_sessions[slot].tag!=tag)
         {
            ZeroMemory(g_sessions[slot]);
            g_sessions[slot].id=id;
            g_sessions[slot].tag=tag;
            g_sessions[slot].valid=Enabled(id) && ORB_MakeWindow(day,Zone(id),InpBrokerUTCMinutes,InpBrokerDST,
                    g_start[id],g_end[id],g_cutoff[id],InpRangeMinutes,g_exit,g_sessions[slot].w);
         }
         if(g_sessions[slot].valid && !g_sessions[slot].ready && now>=g_sessions[slot].w.range_end &&
            now<g_sessions[slot].w.end)
         {
            int read=0;
            g_sessions[slot].ready=ORB_Range(_Symbol,g_sessions[slot].w.start,g_sessions[slot].w.range_end,
                g_sessions[slot].high,g_sessions[slot].low,read,g_sessions[slot].reason);
         }
      }
   }
}

void V42FlushTape()
{
   if(v42_tape_file==INVALID_HANDLE || quote_count==0) return;
   uint written=FileWriteArray(v42_tape_file,tape,0,quote_count);
   if(written!=(uint)quote_count) record_failed=true;
   total_quotes+=written;
   quote_count=0;
   FileFlush(v42_tape_file);
}

bool V42RecordQuote(const MqlTick &tick)
{
   if(tick.time_msc<last_quote || !MathIsValidNumber(tick.bid) || !MathIsValidNumber(tick.ask) ||
      tick.bid<=0 || tick.ask<tick.bid)
   {
      record_failed=true;
      return false;
   }
   last_quote=tick.time_msc;
   tape[quote_count].stamp=tick.time_msc;
   tape[quote_count].bid=tick.bid;
   tape[quote_count].ask=tick.ask;
   if(++quote_count==V42_QUOTE_CAP) V42FlushTape();
   return !record_failed;
}

void V42WriteSignal(V3Signal &signal,const MqlTick &tick)
{
   Session session=V42SignalSession(signal,tick.time);
   datetime formed=V42SignalFormation(signal);
   V3Level levels[];
   V42SignalLevels(signal,tick.time,levels);
   string native=V3Quality(signal,g_v3_context,levels,tick);
   V42Geometry detail=V42Diagnose(signal,tick,native);
   if(native=="")
   {
      if(InpRangeFilter && !session.ready) native="range_filter_unavailable";
      else if(!EntryFilters(session,signal.direction,signal.reference,tick.time)) native="legacy_risk_filter";
      else native="shadow_eligible";
   }
   string method=EnumToString(signal.method);
   double min_size=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double contract=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE);
   string currency=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT);
   double conversion=(currency=="JPY" ? signal.entry : 1);
   double min_risk=0;
   if((currency=="USD" || currency=="JPY") && conversion>0 && detail.risk>0)
      min_risk=detail.risk*min_size*contract/conversion;
   if(FileWrite(journal,_Symbol,InpV42IndependentRouting ? "independent" : "original",V3_MODEL_NAMES[signal.model],
        (string)signal.id,signal.direction,signal.session_id,(long)session.w.start,
        (long)signal.origin,(long)formed,tick.time_msc,(long)signal.expiry,(long)signal.end,method,
        V3_REGIME_NAMES[signal.regime],native,detail.cause,detail.structural_crossed,detail.clipped,
        signal.reference,signal.entry,signal.trigger,signal.invalidation,signal.stop,signal.target,
        detail.projected_target,detail.required_reward,g_v3_context.atr,g_v3_context.trend,signal.displacement,
        tick.bid,tick.ask,tick.ask-tick.bid,signal.spread_r,signal.spread_reward,MinStopDistance(),
        min_size,contract,currency,min_risk,_Point,SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE),
        InpMaxSpreadPoints,InpV3SpreadRisk,InpV32SpreadReward,InpV3MaxChaseATR,InpV3LimitDistanceATR,
        "Shadow")==0) record_failed=true;
   else rows_written++;
}

void V42Scan(const MqlTick &tick)
{
   datetime now=tick.time;
   V42RefreshSessions(now);
   bool original_open=false;
   for(int i=0;i<4;i++)
      original_open=original_open || V42OpeningAvailable(g_sessions[i],now,open_bar-300);
   if(!original_open && !V42RouteAt(now))
   {
      V42RoutingExposure(now,open_bar-300,false,false);
      return;
   }
   MqlRates bars[],setup[];
   ArraySetAsSeries(bars,true);
   ArraySetAsSeries(setup,true);
   int m5=(int)MathMax(V32FrameBars(),MathMax(InpICTSetupBars+InpICTStructureBars+22,
                                           InpICTSetupBars+InpV32ATRPeriod+5));
   int m15=(int)MathMax(V32FrameBars(),InpICTStructureBars+12);
   bool market=CopyRates(_Symbol,PERIOD_M5,0,m5,bars)==m5 &&
               bars[1].time>=g_attach_bar && now>=bars[0].time && now-bars[0].time<60 &&
               V3Contiguous(bars,MathMax(6,InpICTStructureBars+1),300) && V3BuildContext(bars,now,g_v3_context,g_v3_levels);
   bool setup_ready=market && CopyRates(_Symbol,PERIOD_M15,0,m15,setup)==m15;
   if(!setup_ready) ArrayResize(setup,0);
   V42RoutingExposure(now,market ? bars[1].time : open_bar-300,market,setup_ready);
   if(!market)
   {
      for(int slot=0;slot<4;slot++) ResetRetest(g_sessions[slot]);
      return;
   }
   V3Signal signals[];
   for(int slot=0;slot<4;slot++) V3SessionSignals(slot,bars,setup,now,signals);
   V42RouteSignals(bars,setup,now,signals);
   for(int i=0;i<ArraySize(signals);i++)
   {
      if(signals[i].mode!=V32_SHADOW) { record_failed=true; break; }
      V42WriteSignal(signals[i],tick);
   }
}

int OnInit()
{
   bool tester=MQLInfoInteger(MQL_TESTER)!=0;
   if(!V42EpochAllowed(tester,InpV42TesterSmoke,(datetime)InpV42From,(datetime)InpV42Until) ||
      MQLInfoInteger(MQL_OPTIMIZATION) || (!tester && (AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO ||
      AccountInfoString(ACCOUNT_SERVER)!="Headway-Demo")) ||
      InpEntryModel!=ENTRY_V3 || InpV3AllowDemo || InpV32ShadowMask!=((1<<V3_MODEL_COUNT)-1) ||
      InpV32RestrictedMask!=0 || InpV32ValidatedCells!="" || InpV31Fault!=0 || InpV33ExitCase!=0 ||
      InpV31ResearchCase!=0 || InpV32ResearchCase!=0 || InpV32ATRPeriod!=14 || InpRiskPercent!=0.5 ||
      !V42Instrument() || !V42SimpleName(InpV3JournalRun) || !ValidateInputs() || !V3Validate() ||
      SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)<=0 || _Point<=0)
      return INIT_PARAMETERS_INCORRECT;
   if(!tester && TimeCurrent()<InpV42From) return INIT_PARAMETERS_INCORRECT;
   if(InpV3SMTSymbol!="" && !SymbolSelect(InpV3SMTSymbol,true)) return INIT_FAILED;
   g_atr_handle=iATR(_Symbol,InpSignalTF,InpATRPeriod);
   g_daily_handle=iATR(_Symbol,PERIOD_D1,InpATRPeriod);
   if(InpEMAFilter) g_ema_handle=iMA(_Symbol,InpTrendTF,InpEMAPeriod,0,MODE_EMA,PRICE_CLOSE);
   if(g_atr_handle==INVALID_HANDLE || g_daily_handle==INVALID_HANDLE || (InpEMAFilter && g_ema_handle==INVALID_HANDLE))
      return INIT_FAILED;
   run_prefix="TRB1_V42_"+InpV3JournalRun+"_"+_Symbol+"_";
   if(FileIsExist(run_prefix+"signals.csv") || FileIsExist(run_prefix+"exposure.csv") ||
      FileIsExist(run_prefix+"quotes.bin") || FileIsExist(run_prefix+"complete.csv")) return INIT_FAILED;
   journal=FileOpen(run_prefix+"signals.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   exposure=FileOpen(run_prefix+"exposure.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   v42_tape_file=FileOpen(run_prefix+"quotes.bin",FILE_WRITE|FILE_BIN|FILE_SHARE_READ);
   if(journal==INVALID_HANDLE || exposure==INVALID_HANDLE || v42_tape_file==INVALID_HANDLE) return INIT_FAILED;
   FileWrite(journal,"symbol","arm","strategy","setup","direction","session","session_start","origin","formation_closed",
       "decision_msc","expiry","end","method","regime","native_reason","geometry_reason","structural_crossed",
       "target_clipped","reference","entry","trigger","structural_stop","stop","target","projected_target",
       "required_reward","atr","trend","displacement","bid","ask","spread","spread_to_risk","spread_to_reward",
       "min_stop_distance","minimum_lot","contract","currency","minimum_lot_risk_usd","point","tick_size",
       "spread_points_cap","spread_stop_cap","spread_reward_cap","max_chase_atr","limit_distance_atr","qualification");
   FileWrite(exposure,"decision","bar","symbol","strategy","nominal_session","direction","scheduled","available","reason");
   return INIT_SUCCEEDED;
}

void OnTick()
{
   MqlTick tick={};
   if(record_failed || !SymbolInfoTick(_Symbol,tick) ||
      tick.time_msc<(long)InpV42From*1000 || tick.time_msc>=(long)InpV42Until*1000 || !V42RecordQuote(tick)) return;
   datetime bar=iTime(_Symbol,PERIOD_M5,0);
   if(bar<=0 || bar==open_bar) return;
   if(open_bar==0)
   {
      open_bar=bar;
      g_attach_bar=bar;
      return;
   }
   open_bar=bar;
   UpdateIndicators();
   V42Scan(tick);
   FileFlush(journal);
   FileFlush(exposure);
}

void OnDeinit(const int reason)
{
   V42FlushTape();
   bool opened=journal!=INVALID_HANDLE && exposure!=INVALID_HANDLE && v42_tape_file!=INVALID_HANDLE;
   if(journal!=INVALID_HANDLE) FileClose(journal);
   if(exposure!=INVALID_HANDLE) FileClose(exposure);
   if(v42_tape_file!=INVALID_HANDLE) FileClose(v42_tape_file);
   if(opened)
   {
      int marker=FileOpen(run_prefix+"complete.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(marker!=INVALID_HANDLE)
      {
         FileWrite(marker,"from","until","quote_count","last_quote","signal_count","status");
         FileWrite(marker,(long)InpV42From,(long)InpV42Until,total_quotes,last_quote,rows_written,
                   record_failed ? "write_failed" : "closed");
         FileClose(marker);
      }
   }
   if(g_atr_handle!=INVALID_HANDLE) IndicatorRelease(g_atr_handle);
   if(g_daily_handle!=INVALID_HANDLE) IndicatorRelease(g_daily_handle);
   if(g_ema_handle!=INVALID_HANDLE) IndicatorRelease(g_ema_handle);
}
