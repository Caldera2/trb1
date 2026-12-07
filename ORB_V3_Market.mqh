#ifndef ORB_V3_MARKET_MQH
#define ORB_V3_MARKET_MQH

enum V3Model
{
   V3_ORB, V3_MOMENTUM, V3_RETEST, V3_CONTINUATION, V3_FVG, V3_OB, V3_OTE,
   V3_SWEEP, V3_SILVER, V3_IFVG, V3_BREAKER, V3_PO3, V3_SMT, V3_JUDAS,
   V3_TURTLE, V3_MMBM, V3_MMSM, V3_BPR, V3_VOLUME, V3_REJECTION, V3_MITIGATION,
   V3_MODEL_COUNT
};
enum V3Regime { V3_TREND, V3_RANGE, V3_PULLBACK, V3_REVERSAL, V3_OPEN, V3_QUIET, V3_NEWS };
enum V3Method { V3_MARKET, V3_LIMIT, V3_CONFIRM, V3_BREAKOUT };
enum V32Mode { V32_ACTIVE, V32_SHADOW, V32_RESTRICTED };
enum V32Exit { V32_ADAPTIVE, V32_FIXED_2R, V32_LIQUIDITY, V32_DELAYED_BE, V32_STRUCTURE_TRAIL,
               V32_NO_PARTIAL, V32_FAILED_SETUP, V32_VOLATILITY_TRAIL };
enum V3LiquidityKind
{
   V3_INTERNAL=1, V3_EXTERNAL=2, V3_EQUAL=4, V3_DAY=8, V3_WEEK=16, V3_ASIA=32, V3_ORB_LEVEL=64
};

struct V3Frame
{
   double high,low,mid,close,swing_high,swing_low,atr,atr_reference;
   int bias,bos,mss;
   datetime high_known,low_known;
};
struct V3Level
{
   double price;
   int side,kind;
   datetime known;
};
struct V3Context
{
   V3Frame daily,h4,h1,m15,m5,m1;
   double atr;
   int trend;
   bool quiet,news;
};
struct V3Zone { double low,high; datetime origin; };
struct V3Signal
{
   V3Model model;
   V3Method method;
   V3Regime regime;
   int direction,session,score,session_id,occupant_score,raid_kind;
   V32Mode mode;
   V32Exit policy;
   ulong id,order;
   long decision_msc;
   datetime origin,expiry,end;
   double trigger,reference,entry,invalidation,stop,liquidity,target,first_r,second_r,trail_r;
   double displacement,zone_quality,trail_atr,scale_pct,progress_r;
   double decision_bid,decision_ask,decision_atr,decision_min_distance;
   double eligible_target,zone_center,planned_entry,spread_r,spread_reward,raid_price,raid_depth_r;
   bool structure,swept;
   int stagnation;
};
const string V3_MODEL_NAMES[V3_MODEL_COUNT]=
{
   "ORB","Momentum","Retest","Continuation","FVG","OrderBlock","OTE","SweepMSS",
   "SilverBullet","IFVG","Breaker","PowerOfThree","SMT","Judas","TurtleSoup",
   "MMBM","MMSM","BPR","VolumeImbalance","RejectionBlock","MitigationBlock"
};
const string V3_REGIME_NAMES[7]={"Trend","Range","Pullback","Reversal","Open","LowVolatility","News"};

double V3High(const MqlRates &bars[],const int start,const int count)
{
   double value=bars[start].high;
   for(int i=start+1;i<start+count;i++) value=MathMax(value,bars[i].high);
   return value;
}
double V3Low(const MqlRates &bars[],const int start,const int count)
{
   double value=bars[start].low;
   for(int i=start+1;i<start+count;i++) value=MathMin(value,bars[i].low);
   return value;
}
double V3Edge(const MqlRates &bar,const int side) { return side>0 ? bar.high : bar.low; }
bool V3Pivot(const MqlRates &bars[],const int i,const int side)
{
   double level=V3Edge(bars[i],side);
   return side*(level-V3Edge(bars[i-1],side))>0 && side*(level-V3Edge(bars[i+1],side))>0;
}
double V3ATR(const MqlRates &bars[],const int start,const int count)
{
   double sum=0;
   for(int i=start;i<start+count;i++)
      sum+=MathMax(bars[i].high-bars[i].low,
                   MathMax(MathAbs(bars[i].high-bars[i+1].close),MathAbs(bars[i].low-bars[i+1].close)));
   return sum/count;
}
bool V3Contiguous(const MqlRates &bars[],const int count,const int seconds)
{
   if(ArraySize(bars)<=count) return false;
   for(int i=0;i<count;i++) if(bars[i].time-bars[i+1].time!=seconds) return false;
   return true;
}
void V3AddLevel(V3Level &levels[],const double price,const int side,const int kind,const datetime known)
{
   if(price<=0) return;
   int size=ArraySize(levels);
   ArrayResize(levels,size+1,64);
   levels[size].price=price;
   levels[size].side=side;
   levels[size].kind=kind;
   levels[size].known=known;
}
int V32FrameBars()
{ return (int)MathMax(34,2*InpV32ATRPeriod+4); }

void V3ReadFrame(const MqlRates &bars[],const ENUM_TIMEFRAMES tf,const datetime now,
                 const int kind,V3Frame &frame,V3Level &levels[])
{
   ZeroMemory(frame);
   int size=ArraySize(bars);
   if(size<V32FrameBars()) return;
   int seconds=PeriodSeconds(tf);
   frame.close=bars[1].close;
   frame.high=V3High(bars,2,20);
   frame.low=V3Low(bars,2,20);
   frame.mid=(frame.high+frame.low)/2;
   frame.atr=V3ATR(bars,2,InpV32ATRPeriod);
   frame.atr_reference=V3ATR(bars,2+InpV32ATRPeriod,InpV32ATRPeriod+1);
   for(int side=-1;side<=1;side+=2)
   {
      double latest=0,previous=0;
      datetime known=0;
      // Exclude the signal bar from pivot confirmation. A level's timestamp is
      // the close of its confirming bar, even when the next quote is after a gap.
      for(int i=3;i<MathMin(size-1,25);i++)
      {
         if(!V3Pivot(bars,i,side)) continue;
         double price=V3Edge(bars[i],side);
         datetime confirmed=bars[i-1].time+seconds;
         if(confirmed>now) continue;
         if(latest==0) { latest=price; known=confirmed; }
         else if(previous==0) previous=price;
         if(kind==0) continue;
         bool intact=true;
         for(int j=i-2;j>=2;j--)
            if(side*(V3Edge(bars[j],side)-price)>frame.atr*InpV3EqualATR) { intact=false; break; }
         if(!intact) continue;
         V3AddLevel(levels,price,side,kind,confirmed);
         for(int j=i+1;j<MathMin(size-1,i+12);j++)
            if(V3Pivot(bars,j,side) && MathAbs(V3Edge(bars[j],side)-price)<=frame.atr*InpV3EqualATR)
            {
               V3AddLevel(levels,(price+V3Edge(bars[j],side))/2,side,kind|V3_EQUAL,confirmed);
               break;
            }
      }
      if(side>0) { frame.swing_high=latest; frame.high_known=known; }
      else { frame.swing_low=latest; frame.low_known=known; }
      if(latest>0 && previous>0) frame.bias+=(latest>previous ? 1 : (latest<previous ? -1 : 0));
   }
   frame.bias=(frame.bias>=2 ? 1 : (frame.bias<=-2 ? -1 : 0));
   if(frame.swing_high>0 && bars[2].close<=frame.swing_high && frame.close>frame.swing_high) frame.bos=1;
   if(frame.swing_low>0 && bars[2].close>=frame.swing_low && frame.close<frame.swing_low) frame.bos=-1;
   if(frame.bos!=0 && frame.bos==-frame.bias) frame.mss=frame.bos;
}
void V3CopyFrame(const ENUM_TIMEFRAMES tf,const datetime now,const int kind,V3Frame &frame,V3Level &levels[])
{
   MqlRates bars[];
   ArraySetAsSeries(bars,true);
   int count=V32FrameBars();
   if(CopyRates(_Symbol,tf,0,count,bars)==count && bars[1].time+PeriodSeconds(tf)<=now)
      V3ReadFrame(bars,tf,now,kind,frame,levels);
}
void V3CalendarLevels(const ENUM_TIMEFRAMES tf,const int kind,const datetime now,V3Level &levels[])
{
   MqlRates bars[];
   ArraySetAsSeries(bars,true);
   if(CopyRates(_Symbol,tf,0,2,bars)!=2 || bars[0].time>now) return;
   V3AddLevel(levels,bars[1].high,1,V3_EXTERNAL|kind,bars[0].time);
   V3AddLevel(levels,bars[1].low,-1,V3_EXTERNAL|kind,bars[0].time);
}
void V3Asia(const datetime now,V3Level &levels[])
{
   static datetime cached_day=0,cached_end=0;
   static double cached_high=0,cached_low=0;
   datetime end_local=ORB_Midnight(ORB_LocalNow(now,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST));
   datetime today=end_local;
   if(cached_day==today)
   {
      V3AddLevel(levels,cached_high,1,V3_EXTERNAL|V3_ASIA,cached_end);
      V3AddLevel(levels,cached_low,-1,V3_EXTERNAL|V3_ASIA,cached_end);
      return;
   }
   for(int day=0;day<4;day++,end_local-=86400)
   {
      datetime start=0,end=0;
      if(!ORB_LocalToServer(end_local-4*3600,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,start) ||
         !ORB_LocalToServer(end_local,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,end) || end>now) continue;
      double high=0,low=0;
      int count=0;
      string reason;
      if(!ORB_Range(_Symbol,start,end,high,low,count,reason)) continue;
      cached_day=today; cached_end=end; cached_high=high; cached_low=low;
      V3AddLevel(levels,high,1,V3_EXTERNAL|V3_ASIA,end);
      V3AddLevel(levels,low,-1,V3_EXTERNAL|V3_ASIA,end);
      return;
   }
}
bool V3BuildContext(const MqlRates &bars[],const datetime now,V3Context &context,V3Level &levels[])
{
   ZeroMemory(context);
   ArrayResize(levels,0);
   V3ReadFrame(bars,PERIOD_M5,now,V3_INTERNAL,context.m5,levels);
   V3CopyFrame(PERIOD_M15,now,V3_INTERNAL,context.m15,levels);
   V3CopyFrame(PERIOD_H1,now,V3_EXTERNAL,context.h1,levels);
   V3CopyFrame(PERIOD_H4,now,V3_EXTERNAL,context.h4,levels);
   V3CopyFrame(PERIOD_D1,now,V3_EXTERNAL,context.daily,levels);
   if(InpV3M1Confirm) V3CopyFrame(PERIOD_M1,now,0,context.m1,levels);
   if(context.m5.atr<=0 || context.m15.atr<=0 || context.h1.atr<=0) return false;
   V3CalendarLevels(PERIOD_D1,V3_DAY,now,levels);
   V3CalendarLevels(PERIOD_W1,V3_WEEK,now,levels);
   V3Asia(now,levels);
   context.atr=context.m5.atr;
   int bias=context.h1.bias*2+context.h4.bias+context.daily.bias;
   context.trend=(bias>=2 ? 1 : (bias<=-2 ? -1 : 0));
   context.quiet=context.atr<context.m5.atr_reference*InpV3MinVolatility;
   context.news=!NewsAllowed(now);
   return true;
}
V3Regime V3Classify(const V3Context &c,const datetime now,const datetime open)
{
   if(c.news) return V3_NEWS;
   if(c.quiet) return V3_QUIET;
   if(now-open<=3600) return V3_OPEN;
   if(c.h1.mss!=0 || (c.m15.mss!=0 && c.m15.mss==-c.trend)) return V3_REVERSAL;
   if(c.trend==0) return V3_RANGE;
   return c.m15.bias==-c.trend || c.trend*(c.m15.close-c.m15.mid)<0 ? V3_PULLBACK : V3_TREND;
}
double V3Nearest(const V3Level &levels[],const int side,const double reference,const int kinds)
{
   double best=0;
   for(int i=0;i<ArraySize(levels);i++)
   {
      double price=levels[i].price;
      if(levels[i].side!=side || (levels[i].kind&kinds)==0 || side*(price-reference)<=0) continue;
      if(best==0 || side*(price-best)<0) best=price;
   }
   return best;
}
double V3Raided(const V3Level &levels[],const MqlRates &bar,const int direction,const double depth,
                const int kinds)
{
   double best=0;
   for(int i=0;i<ArraySize(levels);i++)
   {
      if(levels[i].side!=-direction || (levels[i].kind&kinds)==0 || levels[i].known>bar.time) continue;
      double price=levels[i].price;
      if(ICTSweep(bar,direction,price,depth) && (best==0 || direction*(price-best)>0)) best=price;
   }
   return best;
}
bool V3ZoneRejection(const MqlRates &bars[],const int after,const int direction,const V3Zone &zone)
{
   return ICTFirstZoneTouch(bars,after,zone.low,zone.high) &&
          ICTZoneReject(bars[1],direction,zone.low,zone.high);
}
bool V3Overlap(const V3Zone &first,const V3Zone &second,V3Zone &overlap)
{
   overlap.low=MathMax(first.low,second.low);
   overlap.high=MathMin(first.high,second.high);
   overlap.origin=first.origin>second.origin ? first.origin : second.origin;
   return overlap.high>overlap.low;
}
#endif
