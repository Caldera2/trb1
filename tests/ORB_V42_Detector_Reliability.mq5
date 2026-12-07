// Native tests of frozen detector timing and data integrity.
#define OnInit UnusedOnInit
#define OnTick UnusedOnTick
#define OnDeinit UnusedOnDeinit
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit

int v42_fixture_file=INVALID_HANDLE;

void V42Check(const string test,const int side,const bool expected,const bool observed)
{
   FileWrite(v42_fixture_file,"frozen_reliability",test,side,expected ? 1 : 0,observed ? 1 : 0,
             expected==observed ? "pass" : "fail");
}

void V42Candle(MqlRates &bar,const int side,const double open,const double high,
              const double low,const double close)
{
   bar.open=(side>0 ? open : 200-open);
   bar.high=(side>0 ? high : 200-low);
   bar.low=(side>0 ? low : 200-high);
   bar.close=(side>0 ? close : 200-close);
}

void V42Bars(MqlRates &bars[],const datetime now,const int step)
{
   const int size=(int)MathMax(80,2*InpV32ATRPeriod+16);
   ArrayResize(bars,size);
   for(int i=0;i<size;i++)
   {
      ZeroMemory(bars[i]);
      bars[i].time=now-i*step;
      V42Candle(bars[i],1,100,101,99,100);
   }
}

void V42RemoveBar(MqlRates &bars[],const int first_old_bar,const int step)
{
   // Keep OHLC values fixed to isolate discontinuity in the bar index.
   for(int i=first_old_bar;i<ArraySize(bars);i++) bars[i].time-=step;
}

void V42Session(const datetime now)
{
   ZeroMemory(g_sessions[0]);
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
}

int V42Find(const V3Signal &signals[],const V3Model model,const int side)
{
   for(int i=0;i<ArraySize(signals);i++)
      if(signals[i].model==model && signals[i].direction==side) return i;
   return -1;
}

void V42GapBars(MqlRates &bars[],const int side,const datetime now,const int step,const double third_low)
{
   V42Bars(bars,now,step);
   V42Candle(bars[2],side,100,106,99,105.5);
   V42Candle(bars[1],side,103,106,third_low,105);
}

void V42ATRChecks(const datetime now)
{
   MqlRates bars[];
   V42Bars(bars,now,300);
   const int period=InpV32ATRPeriod;
   const int last=2+period;
   V42Check("atr_flat_true_range",0,true,MathAbs(V3ATR(bars,2,period)-2.0)<1e-9);
   V42Check("atr_requires_previous_close_at_full_depth",0,true,V3Contiguous(bars,last,300));
   V42Candle(bars[last],1,96,97,95,96);
   double expected=2.0+3.0/period;
   V42Check("atr_includes_previous_close_gap",0,true,MathAbs(V3ATR(bars,2,period)-expected)<1e-9);
   V42Candle(bars[0],1,150,160,75,100);
   V42Candle(bars[1],1,115,125,70,120);
   V42Check("open_and_signal_bars_excluded_from_context_atr",0,true,
            MathAbs(V3ATR(bars,2,period)-expected)<1e-9);
   V42RemoveBar(bars,last,300);
   V42Check("missing_previous_close_breaks_full_atr_continuity",0,false,V3Contiguous(bars,last,300));
   V42Check("frozen_atr_arithmetic_does_not_detect_time_gap",0,true,
            MathAbs(V3ATR(bars,2,period)-expected)<1e-9);
   V3Frame frame={};
   V3Level levels[];
   V3ReadFrame(bars,PERIOD_M5,now,V3_INTERNAL,frame,levels);
   V42Check("frozen_frame_retains_atr_across_older_gap",0,true,MathAbs(frame.atr-expected)<1e-9);

   V42Bars(bars,now,300);
   bars[5].time=bars[4].time;
   V42Check("duplicate_adjacent_timestamp_rejected",0,false,V3Contiguous(bars,6,300));
   ArrayResize(bars,6);
   V42Check("insufficient_count_for_required_link",0,false,V3Contiguous(bars,6,300));
}

void V42BranchChecks(const datetime now,const int side,const V3Context &context)
{
   V42Session(now);
   MqlRates bars[];
   V3Signal signals[];
   V3Level levels[];

   // The opposing gap appears only at the oldest permitted BPR shift.
   int old_middle=(int)MathMin(InpICTSetupBars,10);
   V42GapBars(bars,side,now,300,102);
   V42Candle(bars[old_middle+1],side,102.2,103,101.8,102);
   V3RetracementSignals(bars,context,0,V3_OPEN,side,context.atr,now,signals);
   V42Check("bpr_with_contiguous_older_flank",side,true,V42Find(signals,V3_BPR,side)>=0);
   V42Check("m5_fvg_with_contiguous_impulse_channel",side,true,
            V3Contiguous(bars,2+InpICTStructureBars,300) && V42Find(signals,V3_FVG,side)>=0);
   ArrayResize(signals,0);
   V42RemoveBar(bars,old_middle+1,300);
   V42Check("frozen_recent_context_gate_misses_older_bpr_gap",side,true,
            V3Contiguous(bars,(int)MathMax(6,InpICTStructureBars+1),300));
   V42Check("bpr_full_flank_continuity_detects_gap",side,false,V3Contiguous(bars,old_middle+1,300));
   V3RetracementSignals(bars,context,0,V3_OPEN,side,context.atr,now,signals);
   V42Check("frozen_bpr_spans_older_missing_bar",side,true,V42Find(signals,V3_BPR,side)>=0);

   ArrayResize(signals,0);
   V42GapBars(bars,side,now,300,102);
   V42RemoveBar(bars,2+InpICTStructureBars,300);
   V42Check("frozen_recent_gate_misses_last_fvg_channel_link",side,true,
            V3Contiguous(bars,(int)MathMax(6,InpICTStructureBars+1),300));
   V42Check("m5_fvg_full_impulse_channel_detects_gap",side,false,
            V3Contiguous(bars,2+InpICTStructureBars,300));
   V3RetracementSignals(bars,context,0,V3_OPEN,side,context.atr,now,signals);
   V42Check("frozen_m5_fvg_spans_last_impulse_channel_gap",side,true,V42Find(signals,V3_FVG,side)>=0);

   // The oldest eligible sweep needs the whole five-bar rolling channel.
   ArrayResize(signals,0);
   const int shift=3;
   V42Bars(bars,now,300);
   V42Candle(bars[7],side,99,101,97,100);
   V42Candle(bars[3],side,100.3,106,100.2,105.7);
   V42Candle(bars[2],side,103.3,106,103,105.8);
   V42Candle(bars[1],side,102.5,107,102,106.5);
   if(V3Impulse(bars,shift,side,context.atr))
      V3FollowUpSignals(bars,context,levels,shift,0,V3_OPEN,side,context.atr,now,signals);
   V42Check("rolling_sweep_with_complete_oldest_channel",side,true,V42Find(signals,V3_SWEEP,side)>=0);
   ArrayResize(signals,0);
   V42RemoveBar(bars,shift+9,300);
   V42Check("frozen_follow_up_gate_misses_rolling_channel_gap",side,true,V3Contiguous(bars,shift+5,300));
   V42Check("rolling_channel_full_continuity_detects_gap",side,false,V3Contiguous(bars,shift+9,300));
   if(V3Impulse(bars,shift,side,context.atr))
      V3FollowUpSignals(bars,context,levels,shift,0,V3_OPEN,side,context.atr,now,signals);
   V42Check("frozen_sweep_spans_rolling_channel_gap",side,true,V42Find(signals,V3_SWEEP,side)>=0);

   // Older history needed by the opposing impulse for a breaker.
   ArrayResize(signals,0);
   V42Bars(bars,now,300);
   V42Candle(bars[5],side,102.2,104,102,103);
   V42Candle(bars[4],side,100.7,103.5,100.5,103);
   V42Candle(bars[3],side,101,101.4,97,97.3);
   V42Candle(bars[2],side,97.5,107,97.4,106.7);
   V42Candle(bars[1],side,102,107,101.6,106);
   if(V3Impulse(bars,2,side,context.atr))
      V3FollowUpSignals(bars,context,levels,2,0,V3_OPEN,side,context.atr,now,signals);
   V42Check("breaker_with_contiguous_opposing_impulse_channel",side,true,
            V42Find(signals,V3_BREAKER,side)>=0);
   ArrayResize(signals,0);
   V42RemoveBar(bars,3+InpICTStructureBars,300);
   V42Check("frozen_follow_up_gate_misses_breaker_channel_gap",side,true,V3Contiguous(bars,2+5,300));
   V42Check("breaker_full_opposing_channel_continuity_detects_gap",side,false,
            V3Contiguous(bars,3+InpICTStructureBars,300));
   if(V3Impulse(bars,2,side,context.atr))
      V3FollowUpSignals(bars,context,levels,2,0,V3_OPEN,side,context.atr,now,signals);
   V42Check("frozen_breaker_spans_opposing_channel_gap",side,true,V42Find(signals,V3_BREAKER,side)>=0);
}

void V42TimeframeAndIdentity(const datetime origin,const int side,const V3Context &context)
{
   MqlRates entry[],setup[];
   V3Signal m5[],m15[];
   V3Level levels[];
   datetime m5_close=origin+600, m15_close=origin+1800;
   V42Session(m5_close);
   V42GapBars(entry,side,m5_close,300,102);
   V3RetracementSignals(entry,context,0,V3_OPEN,side,context.atr,m5_close,m5);
   V42Session(m15_close);
   V42GapBars(setup,side,m15_close,900,102.5);
   V3M15Signals(setup,entry,context,levels,0,V3_OPEN,side,m15_close,m15);
   int first=V42Find(m5,V3_FVG,side), second=V42Find(m15,V3_FVG,side);
   V42Check("m5_and_m15_fvg_require_closed_third_bar",side,true,
            first>=0 && second>=0 && m5[first].origin==origin && m15[second].origin==origin);
   if(first>=0 && second>=0)
   {
      V42Check("frozen_identity_aliases_distinct_timeframe_geometry",side,true,
               m5[first].id==m15[second].id && MathAbs(m5[first].entry-m15[second].entry)>0.01);
      V42Check("identity_distinguishes_side",side,false,m5[first].id==V3SignalID(origin,V3_FVG,-side));
      V42Check("identity_distinguishes_model",side,false,m5[first].id==V3SignalID(origin,V3_OTE,side));
      V42Check("identity_distinguishes_origin",side,false,m5[first].id==V3SignalID(origin+1,V3_FVG,side));
   }
   ArrayResize(m15,0);
   V3M15Signals(setup,entry,context,levels,0,V3_OPEN,side,m15_close+60,m15);
   V42Check("m15_limit_branch_excludes_stale_decision_minute",side,false,V42Find(m15,V3_FVG,side)>=0);
   ArrayResize(m15,0);
   V42RemoveBar(setup,InpICTStructureBars+2,900);
   V3M15Signals(setup,entry,context,levels,0,V3_OPEN,side,m15_close,m15);
   V42Check("m15_recent_gate_catches_last_impulse_channel_gap",side,false,V42Find(m15,V3_FVG,side)>=0);
}

void V42StaleAndSession(const datetime now,const int side,const V3Context &context)
{
   V42Session(now);
   MqlRates bars[],no_setup[];
   V3Signal signals[];
   V3Level levels[];
   V42Bars(bars,now,300);
   V42Candle(bars[1],side,102.4,104,102,103.5);
   V3Zone zone={};
   zone.low=(side>0 ? 101.0 : 98.0);
   zone.high=(side>0 ? 102.0 : 99.0);
   for(int i=2;i<ArraySize(bars);i++) V42Candle(bars[i],side,103,104,103,103.5);
   V42Check("first_closed_rejection_after_formation",side,true,
            V31FirstAfterFormation(bars,bars[1].time,side,zone));
   V42Check("confirmation_before_formation_is_rejected",side,false,
            V31FirstAfterFormation(bars,bars[1].time+300,side,zone));
   V42Check("setup_at_limit_age_is_stale",side,false,
            V31FirstAfterFormation(bars,bars[1].time-V31LimitBars()*300,side,zone));
   datetime formed=bars[2].time;
   V42Candle(bars[2],side,102.2,104,102,103);
   V42Check("prior_touch_invalidates_first_confirmation",side,false,
            V31FirstAfterFormation(bars,formed,side,zone));
   // Missing the prior touch from the input can make a later touch look first.
   V42Candle(bars[2],side,103,104,103,103.5);
   V42RemoveBar(bars,2,300);
   V42Check("frozen_first_touch_cannot_verify_missing_entry_bar",side,true,
            V31FirstAfterFormation(bars,formed,side,zone));
   V42Check("entry_history_detects_first_touch_gap",side,false,V3Contiguous(bars,2,300));

   V42Bars(bars,now,300);
   V42Candle(bars[1],side,100,106,99,105.5);
   g_v3_context=context;
   V3SessionSignals(0,bars,no_setup,now,signals);
   V42Check("frozen_ote_admitted_with_completed_range",side,true,V42Find(signals,V3_OTE,side)>=0);
   ArrayResize(signals,0);
   g_sessions[0].ready=false;
   V3SessionSignals(0,bars,no_setup,now,signals);
   V42Check("frozen_ote_rejected_without_completed_range",side,false,V42Find(signals,V3_OTE,side)>=0);
   ArrayResize(signals,0);
   g_sessions[0].ready=true;
   g_sessions[0].w.range_end=bars[1].time+1;
   V3SessionSignals(0,bars,no_setup,now,signals);
   V42Check("frozen_session_rejects_bar_opening_before_range_end",side,false,V42Find(signals,V3_OTE,side)>=0);
   ArrayResize(signals,0);
   g_sessions[0].w.range_end=bars[1].time;
   g_sessions[0].w.cutoff=now;
   V3SessionSignals(0,bars,no_setup,now,signals);
   V42Check("frozen_session_excludes_exact_cutoff",side,false,V42Find(signals,V3_OTE,side)>=0);
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      InpV3AllowDemo || InpV3JournalRun=="" || InpV32ShadowMask!=((1<<V3_MODEL_COUNT)-1) ||
      InpV32RestrictedMask!=0 || InpV32ValidatedCells!="" || InpV31ResearchCase!=0 ||
      InpV32ResearchCase!=0 || InpSignalTF!=PERIOD_M5 || InpICTSetupBars!=12 ||
      InpICTStructureBars!=8 || InpV32ATRPeriod!=14 || V31LimitBars()<3)
      return INIT_PARAMETERS_INCORRECT;
   v42_fixture_file=FileOpen("V41Fixtures_"+InpV3JournalRun+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(v42_fixture_file==INVALID_HANDLE) return INIT_FAILED;
   FileWrite(v42_fixture_file,"arm","test","direction","expected","observed","status");
   V3Context context={};
   context.atr=2;
   context.m15.atr=2;
   const datetime now=D'2026.02.11 12:00';
   V42ATRChecks(now);
   for(int side=-1;side<=1;side+=2)
   {
      V42BranchChecks(now,side,context);
      V42TimeframeAndIdentity(now,side,context);
      V42StaleAndSession(now,side,context);
   }
   FileClose(v42_fixture_file);
   return INIT_SUCCEEDED;
}

void OnTick() {}
