// Tester-only synthetic checks of native detector functions. No trading event is called.
MqlRates audit_peer[];
int V41CopyRates(const string symbol,ENUM_TIMEFRAMES period,int start,int count,MqlRates &target[])
{
   if(symbol!="V41_SYNTH_PEER") return CopyRates(symbol,period,start,count,target);
   if(period!=PERIOD_M5 || start!=0 || count!=ArraySize(audit_peer)) return 0;
   if(ArrayResize(target,count)!=count) return 0;
   for(int i=0;i<count;i++) target[i]=audit_peer[i];
   return count;
}
int V41CopyRates(const string symbol,ENUM_TIMEFRAMES period,datetime start,int count,MqlRates &target[])
{ return CopyRates(symbol,period,start,count,target); }
int V41CopyRates(const string symbol,ENUM_TIMEFRAMES period,datetime start,datetime end,MqlRates &target[])
{ return CopyRates(symbol,period,start,end,target); }

#define CopyRates V41CopyRates
#define OnInit UnusedOnInit
#define OnTick UnusedOnTick
#define OnDeinit UnusedOnDeinit
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef CopyRates

#ifndef V41_ARM
#define V41_ARM "frozen"
#endif

int results=INVALID_HANDLE;
V3Context audit_context={};

void Check(const string test,const int direction,const bool expected,const bool actual)
{
   FileWrite(results,V41_ARM,test,direction,expected ? 1 : 0,actual ? 1 : 0,
             expected==actual ? "pass" : "fail");
}
bool Has(V3Signal &signals[],const V3Model model,const int side)
{
   for(int i=0;i<ArraySize(signals);i++)
      if(signals[i].model==model && signals[i].direction==side &&
         signals[i].mode==V32_SHADOW && side*(signals[i].entry-signals[i].stop)>0 &&
         side*(signals[i].invalidation-signals[i].stop)>0) return true;
   return false;
}
void Candle(MqlRates &bars[],const int i,const int side,
            const double open,const double high,const double low,const double close)
{
   bars[i].open=(side>0 ? open : 200-open);
   bars[i].high=(side>0 ? high : 200-low);
   bars[i].low=(side>0 ? low : 200-high);
   bars[i].close=(side>0 ? close : 200-close);
}
void Reset(MqlRates &bars[],V3Signal &signals[],V3Level &levels[],const datetime now,const int seconds=300)
{
   ArrayResize(signals,0);
   ArrayResize(levels,0);
   ArrayResize(bars,46);
   for(int i=0;i<ArraySize(bars);i++)
   {
      bars[i].time=now-i*seconds;
      Candle(bars,i,1,100,101,99,100);
   }
   g_sessions[0].valid=true;
   g_sessions[0].ready=true;
   g_sessions[0].id=0;
   g_sessions[0].low=98;
   g_sessions[0].high=102;
   g_sessions[0].w.start=now-7200;
   g_sessions[0].w.range_end=now-3600;
   g_sessions[0].w.cutoff=now+3600;
   g_sessions[0].w.end=now+3600;
   g_sessions[0].w.exit_time=now+3600;
   ResetRetest(g_sessions[0]);
}
void VerifyModel(V3Signal &signals[],const V3Model model,const int side,const bool expected=true)
{ Check(V3_MODEL_NAMES[model],side,expected,Has(signals,model,side)); }

void Opening(const int d,const datetime now,MqlRates &bars[],V3Signal &out[],V3Level &levels[])
{
   Reset(bars,out,levels,now);
   Candle(bars,1,d,100,106,99,105.5);
   Candle(bars,3,d,99,101,97,99.5);
   int fresh=ClosedDirection(g_sessions[0],bars[1],bars[2],bars[0].time,now,0.1);
   V3OpeningSignals(g_sessions[0],0,audit_context,V3_OPEN,bars,levels,d,0.1,fresh,0,0.1,now,out);
   VerifyModel(out,V3_ORB,d);
   VerifyModel(out,V3_MOMENTUM,d);
   VerifyModel(out,V3_PO3,d);
   Check("opening_range_ts",d,false,ClosedDirection(g_sessions[0],bars[1],bars[2],bars[0].time,
                                                     g_sessions[0].w.cutoff,0.1)==d);
   ArrayResize(out,0);
   V3OpeningSignals(g_sessions[0],0,audit_context,V3_OPEN,bars,levels,d,0.1,0,0,0.1,now,out);
   VerifyModel(out,V3_ORB,d,false);
   VerifyModel(out,V3_MOMENTUM,d,false);
   VerifyModel(out,V3_PO3,d,false);

   g_atr=2;
   RetestSignal(g_sessions[0],bars[2],d,0.1);
   Candle(bars,1,d,102.1,104,102,103.5);
   int retest=RetestSignal(g_sessions[0],bars[1],0,0.1);
   ArrayResize(out,0);
   V3OpeningSignals(g_sessions[0],0,audit_context,V3_OPEN,bars,levels,d,0.1,0,retest,0.1,now,out);
   VerifyModel(out,V3_RETEST,d);
   Check("stale_retest",d,false,RetestSignal(g_sessions[0],bars[1],0,0.1)==d);
   RetestSignal(g_sessions[0],bars[3],d,0.1);
   Check("missing_retest_bar",d,false,RetestSignal(g_sessions[0],bars[1],0,0.1)==d);

   Reset(bars,out,levels,now);
   Candle(bars,1,d,100,103,96,101);
   double level=(d>0 ? 99 : 101);
   V3AddLevel(levels,level,-d,V3_EXTERNAL|V3_ASIA,bars[2].time);
   V3OpeningSignals(g_sessions[0],0,audit_context,V3_OPEN,bars,levels,d,0.1,0,0,0.1,now,out);
   VerifyModel(out,V3_TURTLE,d);
   VerifyModel(out,V3_JUDAS,d);
   VerifyModel(out,V3_REJECTION,d);
   ArrayResize(out,0);
   levels[0].known=bars[1].time+1;
   V3OpeningSignals(g_sessions[0],0,audit_context,V3_OPEN,bars,levels,d,0.1,0,0,0.1,now,out);
   VerifyModel(out,V3_TURTLE,d,false);
   VerifyModel(out,V3_JUDAS,d,false);
   VerifyModel(out,V3_REJECTION,d,false);
}

void Retracements(const int d,const datetime now,MqlRates &bars[],V3Signal &out[],V3Level &levels[])
{
   Reset(bars,out,levels,now);
   Candle(bars,2,d,100.5,101,99,99.7);
   Candle(bars,1,d,100.4,106,100.2,105.6);
   V3RetracementSignals(bars,audit_context,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_OB,d);
   VerifyModel(out,V3_OTE,d);
   VerifyModel(out,V3_VOLUME,d);
   Check("displacement_prior_channel",d,true,V3Impulse(bars,1,d,2));
   Candle(bars,0,d,150,156,147,155);
   Check("live_candle_isolation",d,true,V3Impulse(bars,1,d,2));
   Candle(bars,1,d,99.7,106,99.5,105.6);
   ArrayResize(out,0);
   V3RetracementSignals(bars,audit_context,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_VOLUME,d,false);
   Candle(bars,1,d,100,101,99,100);
   ArrayResize(out,0);
   V3RetracementSignals(bars,audit_context,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_OB,d,false);
   VerifyModel(out,V3_OTE,d,false);

   Reset(bars,out,levels,now);
   Candle(bars,5,d,102.2,103,101.8,102);
   Candle(bars,4,d,102.5,103,98,98.2);
   Candle(bars,2,d,100,106,99,105.5);
   Candle(bars,1,d,102.5,106,102,105);
   V3RetracementSignals(bars,audit_context,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_FVG,d);
   VerifyModel(out,V3_BPR,d);
   Candle(bars,1,d,102.5,106,100.9,105);
   ArrayResize(out,0);
   V3RetracementSignals(bars,audit_context,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_FVG,d,false);
   VerifyModel(out,V3_BPR,d,false);
}

void FollowUps(const int d,const datetime now,MqlRates &bars[],V3Signal &out[],V3Level &levels[])
{
   Reset(bars,out,levels,now);
   Candle(bars,3,d,100,105,99,104.9);
   Candle(bars,2,d,104,104.3,103.4,103.9);
   Candle(bars,1,d,103.9,107,103.6,106.7);
   if(V3Impulse(bars,3,d,2)) V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_CONTINUATION,d);
   Candle(bars,2,d,104,104.3,101,103.9);
   ArrayResize(out,0);
   V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_CONTINUATION,d,false);

   Reset(bars,out,levels,now);
   Candle(bars,4,d,99,101,97,100);
   Candle(bars,3,d,100.3,106,100.2,105.7);
   Candle(bars,2,d,103.3,106,103,105.8);
   Candle(bars,1,d,102.5,107,102,106.5);
   V3AddLevel(levels,d>0 ? 98 : 102,-d,V3_EXTERNAL,bars[5].time);
   if(V3Impulse(bars,3,d,2)) V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_SWEEP,d);
   VerifyModel(out,V3_SILVER,d);
   VerifyModel(out,d>0 ? V3_MMBM : V3_MMSM,d);
   Check("silver_window",d,false,ICTNYWindow(now+3600,true));
   ArrayResize(out,0);
   V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now+3600,out);
   VerifyModel(out,V3_SILVER,d,false);
   ArrayResize(out,0);
   Candle(bars,1,d,102.5,107,100.8,106.5);
   V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_SWEEP,d,false);
   VerifyModel(out,d>0 ? V3_MMBM : V3_MMSM,d,false);

   Reset(bars,out,levels,now);
   Candle(bars,5,d,99,101,97,100);
   Candle(bars,4,d,98.4,101,96,97.5);
   Candle(bars,3,d,100.3,106,100.2,105.7);
   Candle(bars,2,d,103.3,106,103,105.8);
   Candle(bars,1,d,102.5,107,102,106.5);
   V3AddLevel(levels,d>0 ? 98 : 102,-d,V3_EXTERNAL,bars[6].time);
   if(V3Impulse(bars,3,d,2)) V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   Check("older_external_raid_invalidated_by_new_extreme",d,false,
         Has(out,d>0 ? V3_MMBM : V3_MMSM,d));
   Check("general_sweep_preserved",d,true,Has(out,V3_SWEEP,d) && Has(out,V3_SILVER,d));

   Reset(bars,out,levels,now);
   Candle(bars,6,d,100,103,99,100);
   Candle(bars,5,d,99,101,96.5,100);
   Candle(bars,4,d,99,101,98.5,100);
   Candle(bars,3,d,100.3,106,100.2,105.7);
   Candle(bars,2,d,103.3,106,103,105.8);
   Candle(bars,1,d,102.5,107,102,106.5);
   V3AddLevel(levels,d>0 ? 99 : 101,-d,V3_EXTERNAL,bars[6].time);
   if(V3Impulse(bars,3,d,2)) V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   Check("newest_raid_can_hide_valid_accumulation",d,V41_ARM=="sweep_candidate",
         Has(out,d>0 ? V3_MMBM : V3_MMSM,d));
   Check("sweep_families_keep_original_signal",d,true,Has(out,V3_SWEEP,d) && Has(out,V3_SILVER,d));

   Reset(bars,out,levels,now);
   Candle(bars,5,d,102.2,104,102,103);
   Candle(bars,4,d,100.7,103.5,100.5,103);
   Candle(bars,3,d,101,101.4,97,97.3);
   Candle(bars,2,d,97.5,107,97.4,106.7);
   Candle(bars,1,d,102,107,101.6,106);
   if(V3Impulse(bars,2,d,2)) V3FollowUpSignals(bars,audit_context,levels,2,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_BREAKER,d);
   VerifyModel(out,V3_IFVG,d);
   Check("ifvg_uses_opposite_gap_without_opposite_impulse",d,false,V3Impulse(bars,4,-d,2));
   ArrayResize(out,0);
   Candle(bars,1,d,102,107,99.8,106);
   V3FollowUpSignals(bars,audit_context,levels,2,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_BREAKER,d,false);
   VerifyModel(out,V3_IFVG,d,false);

   Reset(bars,out,levels,now);
   Candle(bars,4,d,101.6,102,100,100.1);
   Candle(bars,3,d,100.3,106,100.2,105.7);
   Candle(bars,2,d,103.3,106,103,105.8);
   Candle(bars,1,d,102,107,101.5,106.5);
   if(V3Impulse(bars,3,d,2)) V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_MITIGATION,d);
   ArrayResize(out,0);
   Candle(bars,2,d,103.3,106,101.5,105.8);
   V3FollowUpSignals(bars,audit_context,levels,3,0,V3_OPEN,d,2,now,out);
   VerifyModel(out,V3_MITIGATION,d,false);
}

void Alignment(const int d,const datetime now,MqlRates &bars[],V3Signal &out[],V3Level &levels[])
{
   Reset(bars,out,levels,now);
   int n=InpICTStructureBars+2;
   ArrayResize(audit_peer,n);
   for(int i=0;i<n;i++) audit_peer[i]=bars[i];
   Candle(bars,1,d,100,102,97,101);
   V3OpeningSignals(g_sessions[0],0,audit_context,V3_OPEN,bars,levels,d,0.1,0,0,0.1,now,out);
   VerifyModel(out,V3_SMT,d);
   audit_peer[2].time-=60;
   ArrayResize(out,0);
   V3OpeningSignals(g_sessions[0],0,audit_context,V3_OPEN,bars,levels,d,0.1,0,0,0.1,now,out);
   VerifyModel(out,V3_SMT,d,false);
   audit_peer[2].time=bars[2].time;
   Candle(audit_peer,1,d,100,102,97,101);
   Check("smt_peer_equally_swept",d,false,V3SMT(bars,d));

   Reset(bars,out,levels,now);
   Candle(bars,7,d,100,105,100,102);
   Candle(bars,5,d,100,101,96,100);
   Candle(bars,4,d,100,103,100,102);
   Candle(bars,3,d,100,101,95,100);
   Candle(bars,1,d,100,106,99,105);
   V3Frame frame={};
   V3ReadFrame(bars,PERIOD_M5,now,V3_INTERNAL,frame,levels);
   Check("closed_BOS",d,true,frame.bos==d);
   Check("prior_bias_and_MSS",d,true,frame.bias==-d && frame.mss==d);
   Check("swing_knowledge_time",d,true,(d>0 ? frame.high_known : frame.low_known)==bars[3].time+300);
   Candle(bars,1,d,100,106,99,103);
   V3ReadFrame(bars,PERIOD_M5,now,V3_INTERNAL,frame,levels);
   Check("wick_and_equal_close_do_not_break",d,false,frame.bos==d);

   Reset(bars,out,levels,now,900);
   MqlRates entry[];
   ArrayCopy(entry,bars);
   Candle(bars,2,d,100,106,99,105.5);
   Candle(bars,1,d,102.5,106,102,105);
   datetime formation=bars[0].time;
   V3M15Signals(bars,entry,audit_context,levels,0,V3_OPEN,d,formation,out);
   Check("m15_gap_at_third_close",d,true,Has(out,V3_FVG,d));
   Check("m5_confirmation_waits_for_m15_close",d,false,
         V31FirstAfterFormation(entry,formation,d,V3CandleZone(bars[1])));
   ArrayResize(out,0);
   V3M15Signals(bars,entry,audit_context,levels,0,V3_OPEN,d,formation+300,out);
   Check("m15_no_duplicate_at_next_m5",d,false,Has(out,V3_FVG,d));
   ArrayResize(out,0);
   bars[4].time-=900;
   V3M15Signals(bars,entry,audit_context,levels,0,V3_OPEN,d,formation,out);
   Check("m15_missing_bar",d,false,Has(out,V3_FVG,d));
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      InpV3AllowDemo || InpV3JournalRun=="" || InpV3SMTSymbol!="V41_SYNTH_PEER" ||
      InpV32ShadowMask!=((1<<V3_MODEL_COUNT)-1) || InpV32RestrictedMask!=0 ||
      InpV32ValidatedCells!="") return INIT_PARAMETERS_INCORRECT;
   results=FileOpen("V41Fixtures_"+InpV3JournalRun+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(results==INVALID_HANDLE) return INIT_FAILED;
   FileWrite(results,"arm","test","direction","expected","observed","status");
   datetime ny=0,london=0;
   ORB_LocalToServer(D'2026.02.11 10:30',ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,ny);
   ORB_LocalToServer(D'2026.02.11 08:30',ORB_LONDON,InpBrokerUTCMinutes,InpBrokerDST,london);
   audit_context.atr=2;
   audit_context.m15.atr=2;
   MqlRates bars[];
   V3Signal signals[];
   V3Level levels[];
   for(int side=-1;side<=1;side+=2)
   {
      Opening(side,london,bars,signals,levels);
      Retracements(side,london,bars,signals,levels);
      FollowUps(side,ny,bars,signals,levels);
      Alignment(side,london,bars,signals,levels);
   }
   FileClose(results);
   return INIT_SUCCEEDED;
}
void OnTick() {}
