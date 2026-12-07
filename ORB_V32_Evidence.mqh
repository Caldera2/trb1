#ifndef ORB_V32_EVIDENCE_MQH
#define ORB_V32_EVIDENCE_MQH

struct V32PendingWatch
{
   V3Signal plan;
   datetime canceled,until;
   int samples;
   bool touched;
   double mfe,mae;
};
V32PendingWatch g_v32_pending_watch[];

void V32StartPendingWatch(const datetime done,const V3Signal &s,const MqlTick &tick)
{
   if(!InpV32JournalTrace || !MQLInfoInteger(MQL_TESTER) || done<=0 ||
      tick.ask<tick.bid || tick.bid<=0 || s.entry==s.stop) return;
   int n=ArraySize(g_v32_pending_watch);
   ArrayResize(g_v32_pending_watch,n+1,16);
   V32PendingWatch watch={};
   watch.plan=s;
   watch.canceled=done;
   watch.until=done+1800;
   g_v32_pending_watch[n]=watch;
}
void V32ObservePending(const datetime now,const bool finishing=false)
{
   if(ArraySize(g_v32_pending_watch)==0) return;
   MqlTick tick={};
   bool quoted=V3Quote(now,tick);
   for(int i=ArraySize(g_v32_pending_watch)-1;i>=0;i--)
   {
      V32PendingWatch watch=g_v32_pending_watch[i];
      if(finishing || now>=watch.until)
      {
         string status=watch.touched ? "touch_before_expiry" : "no_touch_before_expiry";
         if(watch.samples==0 || (finishing && now<watch.plan.expiry && !watch.touched)) status="truncated";
         V3Audit("pending_followup",watch.canceled,watch.plan,status,0,0,0,0,0,"",0,
                 watch.mfe,watch.mae,watch.samples);
         ArrayRemove(g_v32_pending_watch,i,1);
         continue;
      }
      if(!quoted || tick.time<=watch.canceled) continue;
      int side=watch.plan.direction;
      double entry_quote=side>0 ? tick.ask : tick.bid;
      double exit_quote=side>0 ? tick.bid : tick.ask;
      if(tick.time<watch.plan.expiry && side*(entry_quote-watch.plan.entry)<=0)
         g_v32_pending_watch[i].touched=true;
      double r=side*(exit_quote-watch.plan.entry)/MathAbs(watch.plan.entry-watch.plan.stop);
      g_v32_pending_watch[i].mfe=MathMax(watch.mfe,r);
      g_v32_pending_watch[i].mae=MathMin(watch.mae,r);
      g_v32_pending_watch[i].samples++;
   }
}

void V32ClosedExcursion(const TradeRecord &r,const V3Signal &s,double &mfe,double &mae,long &samples)
{
   mfe=0; mae=0; samples=0;
   if(!InpV32JournalTrace || !MQLInfoInteger(MQL_TESTER) || r.opened_msc<=0 || r.closed_msc<r.opened_msc)
      return;
   double risk=s.direction*(r.entry_price-s.stop);
   if(risk<=0) return;
   ulong end=(ulong)r.closed_msc;
   MqlTick quotes[];
   for(ulong from=(ulong)r.opened_msc;from<=end;)
   {
      ulong through=from+900000;
      if(through>end) through=end;
      int count=CopyTicksRange(_Symbol,quotes,COPY_TICKS_INFO,from,through);
      if(count<0) { samples=0; return; }
      for(int i=0;i<count;i++)
      {
         if(quotes[i].bid<=0 || quotes[i].ask<quotes[i].bid) continue;
         double price=s.direction>0 ? quotes[i].bid : quotes[i].ask;
         double move=s.direction*(price-r.entry_price)/risk;
         mfe=MathMax(mfe,move);
         mae=MathMin(mae,move);
         samples++;
      }
      from=through+1;
   }
}

int V32OccupiedScore()
{
   for(int i=0;i<PositionsTotal();i++)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || !ManagedSelected()) continue;
      int record=RecordIndex((ulong)PositionGetInteger(POSITION_IDENTIFIER));
      ulong id=V3RecordID(record);
      if(id==0) id=V3CommentID(PositionGetString(POSITION_COMMENT));
      V3Signal old;
      if(V3Load(id,old)) return old.score;
   }
   for(int i=0;i<OrdersTotal();i++)
   {
      ulong ticket=OrderGetTicket(i);
      if(ticket==0 || OrderGetString(ORDER_SYMBOL)!=_Symbol || (ulong)OrderGetInteger(ORDER_MAGIC)!=InpMagic) continue;
      V3Signal old;
      if(V3Load(V3OrderID(ticket,OrderGetString(ORDER_COMMENT)),old)) return old.score;
   }
   return -1;
}
void V32ScanSummary(const datetime now)
{
   if(!InpV32JournalTrace) return;
   for(int session=0;session<2;session++)
      for(int side=0;side<2;side++)
      {
         V3Signal value={};
         value.direction=side==0 ? 1 : -1;
         value.session_id=session;
         value.occupant_score=-1;
         for(int model=0;model<V3_MODEL_COUNT;model++)
         {
            value.model=(V3Model)model;
            value.mode=V32ModeFor(value.model,V3Enabled(value.model));
            V3Audit("scan",now,value,"usable_session_bars",0,0,0,0,0,"",0,0,0,g_v32_scans[session][side]);
            V3Audit("scan",now,value,"time_window_bars",0,0,0,0,0,"",0,0,0,g_v32_windows[model][session][side]);
         }
         value.model=V3_TURTLE;
         value.mode=V32ModeFor(value.model,V3Enabled(value.model));
         V3Audit("turtle",now,value,"penetration",0,0,0,0,0,"",0,0,0,g_v32_turtle[0][session][side]);
         V3Audit("turtle",now,value,"reclaim",0,0,0,0,0,"",0,0,0,g_v32_turtle[1][session][side]);
         V3Audit("turtle",now,value,"confirmation",0,0,0,0,0,"",0,0,0,g_v32_turtle[2][session][side]);
      }
   V3Signal general={};
   V3Audit("scan",now,general,"unavailable_context_bars",0,0,0,0,0,"",0,0,0,g_v32_context_gaps);
}
#endif
