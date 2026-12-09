#ifndef ORB_V3_SIGNALS_MQH
#define ORB_V3_SIGNALS_MQH
#include "../market/ORB_V3_Market.mqh"
#include "ORB_V32_Qualification.mqh"

enum V31Treatment
{
   V31_DEFAULT=0, V31_ONLY_FIRST=1, V31_OMIT_FIRST=22, V31_LEGACY_EXIT=43,
   V31_LEGACY_ENTRY=44, V31_LEGACY_BOTH=45, V31_STAGNATION_OFF=46,
   V31_STAGNATION_DOUBLE=47, V31_STAGNATION_HALF_R=48, V31_LIMIT_NEAR=49,
   V31_LIMIT_FAR=50, V31_LIMIT_CONFIRM=51, V31_LIMIT_SHORT=52, V31_LIMIT_LONG=53,
   V31_TREND_ONLY=54, V31_RANGE_ONLY=55, V31_PULLBACK_ONLY=56, V31_REVERSAL_ONLY=57,
   V31_OPEN_ONLY=58, V31_OBSERVE_SCORE=59, V31_FIXED_MILESTONES=60
};
bool V31LegacyEntry()
{ return InpV31ResearchCase==V31_LEGACY_ENTRY || InpV31ResearchCase==V31_LEGACY_BOTH; }

bool V31LegacyExit()
{ return InpV31ResearchCase==V31_LEGACY_EXIT || InpV31ResearchCase==V31_LEGACY_BOTH; }

int V31LimitBars()
{
   if(InpV31ResearchCase==V31_LIMIT_SHORT) return MathMax(1,InpV3LimitBars/2);
   if(InpV31ResearchCase==V31_LIMIT_LONG) return MathMin(40,2*InpV3LimitBars);
   return InpV3LimitBars;
}
bool V31CoreRetracement(const V3Model model)
{ return model==V3_FVG || model==V3_OB || model==V3_OTE; }

double V31ZoneEntry(const V3Zone &zone,const int direction,const V3Model model)
{
   double fraction=0.5;
   if((InpV31ResearchCase==V31_LIMIT_NEAR || InpV32ResearchCase==V32_NEAR_LIMIT) && V31CoreRetracement(model)) fraction=0.75;
   if(InpV31ResearchCase==V31_LIMIT_FAR && V31CoreRetracement(model)) fraction=0.25;
   if(direction<0) fraction=1-fraction;
   return zone.low+fraction*(zone.high-zone.low);
}

struct V3Profile
{
   int alignment,structure,liquidity,zone,impulse,timing,reward;
   int score_offset,preferred,secondary,stagnation;
   double first_r,second_r,trail_r;
};
const V3Profile V3_PROFILES[V3_MODEL_COUNT]=
{
//    Context / structure / liquidity / zone / impulse / timing / reward
   {15,15, 5,10,15,25,15,  0,V3_OPEN,V3_TREND,  8,1.0,2.0,3.0}, // ORB
   {20,15, 5, 5,30,10,15,  2,V3_TREND,V3_OPEN, 5,1.0,2.0,3.0}, // Momentum
   {15,20, 5,25,10,10,15,  0,V3_PULLBACK,V3_TREND,10,1.0,2.0,3.0},
   {20,25, 5,10,20, 5,15,  2,V3_TREND,V3_OPEN, 8,1.0,2.0,3.0},
   {15,15, 5,30,15, 5,15,  0,V3_PULLBACK,V3_TREND,12,1.0,2.0,3.0},
   {20,15, 5,30,10, 5,15,  0,V3_PULLBACK,V3_TREND,14,1.0,2.0,3.0},
   {20,10, 5,30,15, 5,15,  0,V3_PULLBACK,V3_TREND,12,1.0,2.0,3.0},
   { 5,25,30,10,10, 5,15,  0,V3_REVERSAL,V3_RANGE, 8,0.8,1.6,2.4},
   { 5,15,25,10,10,20,15,  2,V3_OPEN,V3_REVERSAL, 6,1.0,1.8,2.5},
   {10,20,10,25,15, 5,15,  0,V3_REVERSAL,V3_PULLBACK,10,1.0,2.0,2.7},
   {10,20,10,25,15, 5,15,  0,V3_REVERSAL,V3_PULLBACK,10,1.0,2.0,2.7},
   {10,15,25, 5,15,15,15,  0,V3_OPEN,V3_REVERSAL, 8,1.0,2.0,2.7},
   { 5,20,30,10,10,10,15,  3,V3_REVERSAL,V3_RANGE, 8,0.8,1.6,2.4},
   { 5,15,25,10,10,20,15,  2,V3_OPEN,V3_REVERSAL, 6,0.8,1.6,2.4},
   { 5,15,30,15,10,10,15,  0,V3_RANGE,V3_REVERSAL, 6,0.8,1.6,2.4},
   {10,25,25,15,10, 0,15,  2,V3_REVERSAL,V3_PULLBACK,12,1.0,2.0,3.0},
   {10,25,25,15,10, 0,15,  2,V3_REVERSAL,V3_PULLBACK,12,1.0,2.0,3.0},
   {10,15, 5,35,10,10,15,  1,V3_PULLBACK,V3_RANGE,10,1.0,1.8,2.5},
   {15,15, 5,25,20, 5,15,  2,V3_TREND,V3_PULLBACK, 8,1.0,2.0,2.7},
   { 5,20,25,20,10, 5,15,  1,V3_REVERSAL,V3_RANGE, 7,0.8,1.6,2.4},
   {15,20,10,25,10, 5,15,  1,V3_PULLBACK,V3_REVERSAL,10,1.0,2.0,2.7}
};

bool V3Enabled(const V3Model model)
{
   int research=InpV31ResearchCase;
   if(V31LegacyEntry()) return model==V3_ORB;
   if(research>=V31_ONLY_FIRST && research<V31_OMIT_FIRST)
      return (int)model==research-V31_ONLY_FIRST;
   if(research>=V31_OMIT_FIRST && research<V31_LEGACY_EXIT &&
      (int)model==research-V31_OMIT_FIRST) return false;
   switch(model)
   {
      case V3_ORB: return InpMultiBaseline;
      case V3_MOMENTUM: return InpMultiMomentum;
      case V3_RETEST: return InpMultiRetest;
      case V3_CONTINUATION: return InpMultiContinuation;
      case V3_FVG: return InpMultiFVG;
      case V3_OB: return InpMultiOrderBlock;
      case V3_OTE: return InpMultiOTE;
      case V3_SWEEP: return InpMultiSweepMSS;
      case V3_SILVER: return InpMultiSilverBullet;
      case V3_IFVG: return InpMultiIFVG;
      case V3_BREAKER: return InpMultiBreaker;
      case V3_PO3: return InpMultiPO3;
   }
   return (InpV3AdvancedMask & (1<<((int)model-(int)V3_SMT)))!=0;
}
ulong V3SignalID(const datetime origin,const V3Model model,const int direction)
{ return (ulong)origin*64+(ulong)model*2+(direction>0 ? 1 : 0); }

double V3StopPrice(const int direction,const double invalidation,const double atr)
{ return invalidation-direction*atr*InpICTStopPadATR; }

void V3Emit(V3Signal &out[],const V3Context &c,const V3Model model,const V3Method method,
            const int session,const V3Regime regime,const int direction,const datetime origin,
            const double entry,const double trigger,const double invalidation,const double zone,
            const double impulse,const bool structure,const bool swept,const datetime now,
            const double center=0,const double raid_price=0,const int raid_kind=0,const double raid_depth=0)
{
   if(origin<=0 || entry<=0 || invalidation<=0) return;
   datetime deadline=EntryDeadline(g_sessions[session]);
   datetime expiry=(datetime)MathMin(deadline,now+(method==V3_LIMIT ? V31LimitBars()*300 : 60));
   if(model==V3_SILVER)
   {
      // Keep pending/market validity inside the Silver Bullet window.
      while(expiry>now && !ICTNYWindow(expiry-1,true)) expiry-=60;
   }
   if(expiry<=now) return;
   V3Profile profile=V3_PROFILES[model];
   V3Signal value={};
   value.model=model; value.method=method; value.direction=direction; value.session=session;
   value.regime=regime; value.origin=origin; value.id=V3SignalID(origin,model,direction);
   value.session_id=g_sessions[session].id;
   value.mode=V32ModeFor(model,V3Enabled(model)); value.policy=V32ExitFor(model);
   value.zone_center=center; value.raid_price=raid_price; value.raid_kind=raid_kind;
   value.raid_depth_r=raid_depth; value.occupant_score=-1;
   value.end=(InpHardExit ? g_sessions[session].w.exit_time : g_sessions[session].w.end);
   value.expiry=expiry; value.entry=entry; value.reference=entry; value.trigger=trigger;
   value.invalidation=invalidation; value.stop=V3StopPrice(direction,invalidation,c.atr);
   value.displacement=impulse; value.zone_quality=zone; value.structure=structure; value.swept=swept;
   value.first_r=profile.first_r; value.second_r=profile.second_r; value.trail_r=profile.trail_r;
   value.stagnation=profile.stagnation;
   if(InpV31ResearchCase==V31_STAGNATION_OFF) value.stagnation=0;
   if(InpV31ResearchCase==V31_STAGNATION_DOUBLE) value.stagnation*=2;
   value.progress_r=InpV31ResearchCase==V31_STAGNATION_HALF_R ? 0.50 : 0.35;
   value.trail_atr=InpTrailATR; value.scale_pct=InpV3ScaleOutPercent;
   int n=ArraySize(out);
   ArrayResize(out,n+1,64); out[n]=value;
}

bool V3Break(const MqlRates &bars[],const int i,const int direction,const int range)
{
   double level=(direction>0 ? V3High(bars,i+1,range) : V3Low(bars,i+1,range));
   return direction*(bars[i].close-level)>0;
}
bool V3Impulse(const MqlRates &bars[],const int i,const int direction,const double atr)
{
   return direction*(bars[i].close-bars[i].open)>=atr*InpICTDisplacementATR &&
          MomentumCandle(bars[i],direction,InpMomentumBody,InpMomentumClose) &&
          V3Break(bars,i,direction,InpICTStructureBars);
}
double V3Body(const MqlRates &bar,const double atr) { return MathAbs(bar.close-bar.open)/atr; }

bool V3GapZone(const MqlRates &bars[],const int middle,const int direction,const double atr,V3Zone &zone)
{
   zone.origin=bars[middle].time;
   return ICTGap(bars[middle+1],bars[middle-1],direction,atr*InpICTMinGapATR,zone.low,zone.high);
}
V3Zone V3CandleZone(const MqlRates &bar)
{
   V3Zone zone;
   zone.low=bar.low; zone.high=bar.high; zone.origin=bar.time;
   return zone;
}
bool V3OrderBlock(const MqlRates &bars[],const int impulse,const int direction,V3Zone &zone,int &index)
{
   for(int i=impulse+1;i<=impulse+3;i++)
      if(direction*(bars[i].close-bars[i].open)<0)
      {
         zone=V3CandleZone(bars[i]); index=i; return true;
      }
   return false;
}
double V3ZoneEdge(const V3Zone &zone,const int direction)
{ return direction>0 ? zone.low : zone.high; }

void V3EmitZone(V3Signal &out[],const V3Context &c,const V3Model model,const int session,
                const V3Regime regime,const int direction,const V3Zone &zone,const double invalidation,
                const double impulse,const datetime now)
{
   if((InpV31ResearchCase==V31_LIMIT_CONFIRM || V32MarketConfirmation()) && V31CoreRetracement(model)) return;
   V3Emit(out,c,model,V3_LIMIT,session,regime,direction,zone.origin,V31ZoneEntry(zone,direction,model),0,
          invalidation,1.0,impulse,true,false,now,(zone.low+zone.high)/2);
}

bool V3SMT(const MqlRates &bars[],const int direction)
{
   if(InpV3SMTSymbol=="") return false;
   MqlRates peer[];
   ArraySetAsSeries(peer,true);
   int count=InpICTStructureBars+2;
   if(CopyRates(InpV3SMTSymbol,PERIOD_M5,0,count,peer)!=count) return false;
   for(int i=1;i<count;i++) if(peer[i].time!=bars[i].time) return false;
   int side=InpV3SMTInverse ? direction : -direction;
   double local=(-direction>0 ? V3High(bars,2,count-2) : V3Low(bars,2,count-2));
   double other=(side>0 ? V3High(peer,2,count-2) : V3Low(peer,2,count-2));
   return -direction*(V3Edge(bars[1],-direction)-local)>0 &&
          side*(V3Edge(peer[1],side)-other)<=0;
}
datetime V3LondonOpen(const datetime now)
{
   datetime local=ORB_Midnight(ORB_LocalNow(now,ORB_LONDON,InpBrokerUTCMinutes,InpBrokerDST))+8*3600;
   datetime server=0;
   if(!ORB_LocalToServer(local,ORB_LONDON,InpBrokerUTCMinutes,InpBrokerDST,server)) return 0;
   return server;
}

bool V32TurtleConfirm(const MqlRates &sweep,const MqlRates &confirmation,
                       const int direction,const double level,const double before)
{
   return direction*(before-level)>=0 &&
          direction*(confirmation.close-V3Edge(sweep,direction))>0 &&
          direction*(V3Edge(confirmation,-direction)-V3Edge(sweep,-direction))>=0;
}
void V32TurtleSignal(const Session &s,const int index,const V3Context &c,const V3Regime regime,
                     const MqlRates &bars[],const V3Level &levels[],const int direction,const datetime now,
                     V3Signal &out[])
{
   bool delayed=V32TurtleNeedsConfirmation();
   int shift=delayed ? 2 : 1;
   MqlRates sweep=bars[shift];
   if(sweep.time<s.w.range_end || sweep.time<g_attach_bar) return;
   double extreme=V3Edge(sweep,-direction),raid=0;
   double required=c.atr*InpICTSweepATR;
   bool penetrated=false;
   int kind=0,side=direction>0 ? 0 : 1;
   for(int i=0;i<ArraySize(levels);i++)
   {
      if(levels[i].side!=-direction || (levels[i].kind&(V3_EXTERNAL|V3_EQUAL))==0 ||
         levels[i].known>sweep.time) continue;
      double level=levels[i].price;
      if(direction*(level-extreme)>=required) penetrated=true;
      if(ICTSweep(sweep,direction,level,required) && (raid==0 || direction*(level-raid)>0))
      {
         raid=level;
         kind=levels[i].kind;
      }
   }
   if(InpV32JournalTrace && penetrated) g_v32_turtle[0][s.id][side]++;
   if(raid<=0) return;
   if(InpV32JournalTrace) g_v32_turtle[1][s.id][side]++;
   MqlRates bar=bars[1];
   if(direction*(bar.close-bar.open)<=0 ||
      (delayed && !V32TurtleConfirm(sweep,bar,direction,raid,bars[shift+1].close))) return;
   if(InpV32JournalTrace) g_v32_turtle[2][s.id][side]++;
   double trigger=delayed ? V3Edge(sweep,direction) : raid;
   V3Emit(out,c,V3_TURTLE,V3_CONFIRM,index,regime,direction,sweep.time,bar.close,trigger,extreme,
          0.85,V3Body(bar,c.atr),true,true,now,0,raid,kind,direction*(raid-extreme)/c.atr);
}

void V3OpeningSignals(Session &s,const int index,const V3Context &c,const V3Regime regime,
                      const MqlRates &bars[],const V3Level &levels[],const int direction,const double buffer,
                      const int fresh,const int retest,const double retest_buffer,const datetime now,V3Signal &out[])
{
   const MqlRates bar=bars[1];
   double range_edge=(direction>0 ? s.high : s.low)+direction*buffer;
   double opposite=(direction>0 ? s.low : s.high);
   double price=bar.close,atr=c.atr,body=V3Body(bar,atr);
   bool impulse=V3Impulse(bars,1,direction,atr);
   if(fresh==direction)
   {
      V3Emit(out,c,V3_ORB,V3_BREAKOUT,index,regime,direction,bar.time,price,range_edge,opposite,
             0.7,body,true,false,now);
      if(MomentumCandle(bar,direction,InpMomentumBody,InpMomentumClose) &&
         direction*(bar.close-bar.open)>=atr*InpICTDisplacementATR)
         V3Emit(out,c,V3_MOMENTUM,V3_MARKET,index,regime,direction,bar.time,price,range_edge,
                V3Edge(bars[2],-direction),0.7,body,true,false,now);
      for(int j=2;impulse && j<=InpICTSetupBars && bars[j].time>=s.w.range_end;j++)
         if(ICTSweep(bars[j],direction,opposite,atr*InpICTSweepATR))
         {
            V3Emit(out,c,V3_PO3,V3_BREAKOUT,index,regime,direction,bars[j].time,price,range_edge,
                   V3Edge(bars[j],-direction),0.8,body,true,true,now);
            break;
         }
   }
   if(retest==direction)
      V3Emit(out,c,V3_RETEST,V3_CONFIRM,index,regime,direction,bar.time,price,
             (direction>0 ? s.high : s.low)+direction*retest_buffer,
             V3Edge(bar,-direction),1.0,body,true,false,now);

   V32TurtleSignal(s,index,c,regime,bars,levels,direction,now,out);
   double raid=V3Raided(levels,bar,direction,atr*InpICTSweepATR,V3_EXTERNAL|V3_EQUAL);
   if(raid>0 && direction*(bar.close-bar.open)>0)
   {
      datetime london=V3LondonOpen(now);
      if(london>0 && bar.time>=london && now<london+2*3600 &&
         V3Raided(levels,bar,direction,atr*InpICTSweepATR,V3_ASIA)>0)
         V3Emit(out,c,V3_JUDAS,V3_CONFIRM,index,regime,direction,bar.time,price,raid,
                V3Edge(bar,-direction),0.9,body,true,true,now);
   }
   if(V3SMT(bars,direction) && direction*(bar.close-bar.open)>0)
      V3Emit(out,c,V3_SMT,V3_CONFIRM,index,regime,direction,bar.time,price,bar.open,
             V3Edge(bar,-direction),0.75,body,V3Break(bars,1,direction,3),true,now);
   double wick=direction*(MathMin(bar.open,bar.close)-bar.low);
   if(direction<0) wick=bar.high-MathMax(bar.open,bar.close);
   if(raid>0 && wick>=MathMax(atr*0.5,1.5*MathAbs(bar.close-bar.open)))
      V3Emit(out,c,V3_REJECTION,V3_CONFIRM,index,regime,direction,bar.time,price,raid,
             V3Edge(bar,-direction),1.0,body,true,true,now);
}

void V3InversionSignals(const MqlRates &bars[],const int k,const int index,const V3Context &c,
                        const V3Regime regime,const int direction,const double body,const datetime now,
                        V3Signal &out[])
{
   for(int j=k+1;j<=k+4;j++)
   {
      V3Zone gap={};
      if(V3GapZone(bars,j+1,-direction,c.atr,gap))
      {
         double flip=V3ZoneEdge(gap,-direction);
         if(direction*(bars[k].close-flip)>0 && direction*(bars[k+1].close-flip)<=0 &&
            V3ZoneRejection(bars,k-1,direction,gap))
            V3Emit(out,c,V3_IFVG,V3_CONFIRM,index,regime,direction,gap.origin,bars[1].close,flip,
                   V3ZoneEdge(gap,direction),1.0,body,true,false,now);
      }
      // Prior block supported an opposing impulse. The new impulse breaks it
      // and the first return has to reject the entire flipped zone.
      V3Zone block=V3CandleZone(bars[j+1]);
      double edge=V3ZoneEdge(block,-direction);
      if(direction*(bars[j+1].close-bars[j+1].open)>0 &&
         V3Impulse(bars,j,-direction,c.atr) &&
         direction*(bars[k].close-edge)>0 && direction*(bars[k+1].close-edge)<=0 &&
         V3ZoneRejection(bars,k-1,direction,block))
         V3Emit(out,c,V3_BREAKER,V3_CONFIRM,index,regime,direction,block.origin,bars[1].close,edge,
                V3ZoneEdge(block,direction),1.0,body,true,false,now);
   }
}

void V3RetracementSignals(const MqlRates &bars[],const V3Context &c,const int index,const V3Regime regime,
                          const int direction,const double atr,const datetime now,V3Signal &out[])
{
   // A newly closed displacement can establish OB, OTE and body-only imbalance
   // limits. FVG and BPR need the third closed candle as well.
   for(int k=1;k<=2;k++)
   {
      if(!V3Impulse(bars,k,direction,atr)) continue;
      double body=V3Body(bars[k],atr);
      V3Zone block={};
      int ob=0;
      if(k==1 && V3OrderBlock(bars,k,direction,block,ob))
         V3EmitZone(out,c,V3_OB,index,regime,direction,block,V3ZoneEdge(block,direction),body,now);
      if(k==1)
      {
         double origin=V3Edge(bars[k+1],-direction);
         if(direction*(V3Edge(bars[k],-direction)-origin)<0) origin=V3Edge(bars[k],-direction);
         V3Zone ote={};
         ote.origin=bars[k].time;
         if(ICTOTE(direction,origin,V3Edge(bars[k],direction),ote.low,ote.high))
            V3EmitZone(out,c,V3_OTE,index,regime,direction,ote,origin,body,now);
         if(direction*(bars[1].open-bars[2].close)>atr*InpICTMinGapATR &&
            bars[1].low<bars[2].high && bars[1].high>bars[2].low)
         {
            V3Zone volume={};
            volume.low=MathMin(bars[1].open,bars[2].close);
            volume.high=MathMax(bars[1].open,bars[2].close);
            volume.origin=bars[1].time;
            V3EmitZone(out,c,V3_VOLUME,index,regime,direction,volume,
                       V3Edge(bars[2],-direction),body,now);
         }
      }
      if(k==2)
      {
         V3Zone gap={};
         if(!V3GapZone(bars,k,direction,atr,gap)) continue;
         V3EmitZone(out,c,V3_FVG,index,regime,direction,gap,V3ZoneEdge(gap,direction),body,now);
         for(int j=4;j<=MathMin(InpICTSetupBars,10);j++)
         {
            V3Zone old={},overlap={};
            if(V3GapZone(bars,j,-direction,atr,old) && V3Overlap(gap,old,overlap))
            {
               V3EmitZone(out,c,V3_BPR,index,regime,direction,overlap,
                          V3ZoneEdge(overlap,direction),body,now);
               break;
            }
         }
      }
   }
}

void V3FollowUpSignals(const MqlRates &bars[],const V3Context &c,const V3Level &levels[],const int k,
                       const int index,const V3Regime regime,const int direction,const double atr,
                       const datetime now,V3Signal &out[])
{
   double body=V3Body(bars[k],atr),price=bars[1].close;
   if(k>=3 && k<=5)
   {
      double hi=V3High(bars,2,k-2),lo=V3Low(bars,2,k-2);
      double trigger=(direction>0 ? hi : lo);
      if(hi-lo<=atr && direction*(price-trigger)>0 &&
         MomentumCandle(bars[1],direction,InpMomentumBody,InpMomentumClose))
         V3Emit(out,c,V3_CONTINUATION,V3_BREAKOUT,index,regime,direction,bars[k].time,price,trigger,
                direction>0 ? lo : hi,0.85,body,true,false,now);
   }
   if((InpV31ResearchCase==V31_LIMIT_CONFIRM || V32MarketConfirmation()) && k>=2 && k<=V31LimitBars()+2)
   {
      V3Zone confirm={};
      int index_ob=0;
      if(V3OrderBlock(bars,k,direction,confirm,index_ob) && V3ZoneRejection(bars,k-1,direction,confirm))
         V3Emit(out,c,V3_OB,V3_CONFIRM,index,regime,direction,confirm.origin,price,
                V3ZoneEdge(confirm,-direction),V3ZoneEdge(confirm,direction),1.0,body,true,false,now);
      double origin=direction>0 ? MathMin(bars[k+1].low,bars[k].low) : MathMax(bars[k+1].high,bars[k].high);
      confirm.origin=bars[k].time;
      if(ICTOTE(direction,origin,V3Edge(bars[k],direction),confirm.low,confirm.high) &&
         V3ZoneRejection(bars,k-1,direction,confirm))
         V3Emit(out,c,V3_OTE,V3_CONFIRM,index,regime,direction,confirm.origin,price,
                V3ZoneEdge(confirm,-direction),origin,1.0,body,true,false,now);
      confirm.origin=bars[k].time;
      if(k>=3 && V3GapZone(bars,k,direction,atr,confirm) && V3ZoneRejection(bars,k-2,direction,confirm))
         V3Emit(out,c,V3_FVG,V3_CONFIRM,index,regime,direction,confirm.origin,price,
                V3ZoneEdge(confirm,-direction),V3ZoneEdge(confirm,direction),1.0,body,true,false,now);
   }
   V3Zone gap={};
   bool fvg=k>=3 && V3GapZone(bars,k,direction,atr,gap) && V3ZoneRejection(bars,k-2,direction,gap);
   if(fvg)
   {
      for(int j=k+1;j<=k+4;j++)
      {
         double rolling=(direction>0 ? V3Low(bars,j+1,5) : V3High(bars,j+1,5));
         if(V3Raided(levels,bars[j],direction,atr*InpICTSweepATR,V3_EXTERNAL|V3_EQUAL|V3_ORB_LEVEL)==0 &&
            !ICTSweep(bars[j],direction,rolling,atr*InpICTSweepATR)) continue;
         double invalidation=V3Edge(bars[j],-direction);
         double trigger=V3ZoneEdge(gap,-direction);
         V3Emit(out,c,V3_SWEEP,V3_CONFIRM,index,regime,direction,bars[k].time,price,trigger,
                invalidation,1.0,body,true,true,now);
         if(ICTNYWindow(bars[k].time,true) && ICTNYWindow(bars[1].time,true) && ICTNYWindow(now,true))
            V3Emit(out,c,V3_SILVER,V3_CONFIRM,index,regime,direction,bars[k].time,price,trigger,
                   invalidation,1.0,body,true,true,now);
         // Accumulation, external raid, displacement and first rebalance.
         if(V3High(bars,j+1,5)-V3Low(bars,j+1,5)<=3.0*atr &&
            V3Raided(levels,bars[j],direction,atr*InpICTSweepATR,V3_EXTERNAL|V3_EQUAL)>0)
            V3Emit(out,c,direction>0 ? V3_MMBM : V3_MMSM,V3_CONFIRM,index,regime,direction,
                   bars[k].time,price,trigger,invalidation,1.0,body,true,true,now);
         break;
      }
   }
   V3InversionSignals(bars,k,index,c,regime,direction,body,now,out);
   V3Zone block={};
   int ob=0;
   if(k>=3 && V3OrderBlock(bars,k,direction,block,ob) &&
      direction*(V3Edge(bars[ob],-direction)-V3Edge(bars[ob+1],-direction))>0 &&
      V3ZoneRejection(bars,k-1,direction,block))
      V3Emit(out,c,V3_MITIGATION,V3_CONFIRM,index,regime,direction,block.origin,price,
             V3ZoneEdge(block,-direction),V3ZoneEdge(block,direction),1.0,body,true,false,now);
}

bool V31FirstAfterFormation(const MqlRates &entry_bars[],const datetime formed,
                            const int direction,const V3Zone &zone)
{
   if(entry_bars[1].time<formed || entry_bars[1].time>=formed+V31LimitBars()*300) return false;
   for(int i=2;i<ArraySize(entry_bars) && entry_bars[i].time>=formed;i++)
      if(entry_bars[i].low<=zone.high && entry_bars[i].high>=zone.low) return false;
   return ICTZoneReject(entry_bars[1],direction,zone.low,zone.high);
}

void V31M15Confirmation(const MqlRates &bars[],const MqlRates &entry_bars[],const V3Context &c,
                        const int index,const V3Regime regime,const int direction,const datetime now,
                        V3Signal &out[])
{
   int oldest=(int)MathMin(1+(V31LimitBars()+2)/3,ArraySize(bars)-InpICTStructureBars-4);
   for(int k=1;k<=oldest;k++)
   {
      if(!V3Contiguous(bars,k+InpICTStructureBars,900)) break;
      if(!V3Impulse(bars,k,direction,c.m15.atr)) continue;
      double strength=V3Body(bars[k],c.m15.atr);
      V3Zone zone={};
      int ob=0;
      if(V3OrderBlock(bars,k,direction,zone,ob) &&
         V31FirstAfterFormation(entry_bars,bars[k-1].time,direction,zone))
         V3Emit(out,c,V3_OB,V3_CONFIRM,index,regime,direction,zone.origin,entry_bars[1].close,
                V3ZoneEdge(zone,-direction),V3ZoneEdge(zone,direction),1.0,strength,true,false,now);
      if(k>=2 && V3GapZone(bars,k,direction,c.m15.atr,zone) &&
         V31FirstAfterFormation(entry_bars,bars[k-2].time,direction,zone))
         V3Emit(out,c,V3_FVG,V3_CONFIRM,index,regime,direction,zone.origin,entry_bars[1].close,
                V3ZoneEdge(zone,-direction),V3ZoneEdge(zone,direction),1.0,strength,true,false,now);
   }
}

void V3M15Signals(const MqlRates &bars[],const MqlRates &entry_bars[],const V3Context &c,const V3Level &levels[],
                  const int index,const V3Regime regime,
                  const int direction,const datetime now,V3Signal &out[])
{
   // Formation is visible only at the close of the M15 candle. Formations
   // and timestamps use the source timeframe, including their invalidation.
   if(ArraySize(bars)<InpICTStructureBars+9 || !V3Contiguous(bars,InpICTStructureBars+2,900)) return;
   if(InpV31ResearchCase==V31_LIMIT_CONFIRM || V32MarketConfirmation())
      V31M15Confirmation(bars,entry_bars,c,index,regime,direction,now,out);
   if(now-bars[0].time>=60) return;
   double atr=c.m15.atr;
   if(V3Impulse(bars,1,direction,atr))
   {
      V3Zone block={};
      int ob=0;
      if(V3OrderBlock(bars,1,direction,block,ob))
         V3EmitZone(out,c,V3_OB,index,regime,direction,block,V3ZoneEdge(block,direction),
                    V3Body(bars[1],atr),now);
   }
   double raid=V3Raided(levels,bars[1],direction,atr*InpICTSweepATR,V3_EXTERNAL|V3_EQUAL);
   if(raid>0 && c.m5.bos==direction && direction*(bars[1].close-bars[1].open)>0)
      V3Emit(out,c,V3_SWEEP,V3_CONFIRM,index,regime,direction,bars[1].time,c.m5.close,raid,
             V3Edge(bars[1],-direction),1.0,V3Body(bars[1],atr),true,true,now);
   V3Zone fvg={};
   if(V3Impulse(bars,2,direction,atr) && V3GapZone(bars,2,direction,atr,fvg))
      V3EmitZone(out,c,V3_FVG,index,regime,direction,fvg,V3ZoneEdge(fvg,direction),
                 V3Body(bars[2],atr),now);
}

double V3Unit(const double value) { return MathMax(0.0,MathMin(1.0,value)); }
int V3Score(const V3Signal &s,const V3Context &c,const double reward_r)
{
   V3Profile p=V3_PROFILES[s.model];
   int direction=s.direction;
   double align=0.50+0.15*direction*c.h1.bias+0.12*direction*c.h4.bias+0.08*direction*c.daily.bias;
   if(s.method==V3_LIMIT)
   {
      if(c.h1.mid>0) align+=direction*(c.h1.mid-s.entry)>0 ? 0.10 : -0.10;
      if(c.h4.mid>0) align+=direction*(c.h4.mid-s.entry)>0 ? 0.05 : -0.05;
   }
   double structure=(s.structure ? 0.8 : 0.4)+0.2*(direction*c.m15.bos);
   double liquidity=(s.swept ? 1.0 : 0.60);
   double timing=(s.regime==p.preferred ? 1.0 : (s.regime==p.secondary ? 0.80 : 0.45));
   if(s.regime==V3_OPEN && (p.preferred==V3_REVERSAL || p.preferred==V3_RANGE))
      timing=MathMax(timing,0.65);
   double impulse=V3Unit(0.2+0.6*s.displacement);
   return (int)MathRound(p.alignment*V3Unit(align)+p.structure*V3Unit(structure)+p.liquidity*liquidity+
                         p.zone*s.zone_quality+p.impulse*impulse+p.timing*timing+
                         p.reward*V3Unit(reward_r/(InpICTMinTargetR+1.0)));
}
#endif
