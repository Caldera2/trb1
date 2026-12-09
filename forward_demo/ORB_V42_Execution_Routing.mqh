#ifndef ORB_V42_ROUTING_MQH
#define ORB_V42_ROUTING_MQH

input bool InpV42IndependentRouting=false;

void V42RouteExposure(const V3Model model,const int nominal_session_id,const int direction,
                      const datetime now,const bool scheduled,const bool available,const string reason);

const int V42_SILVER_SLOT=4;
const int V42_SILVER_STARTS[3]={180,600,840};
const V3Model V42_MARKET_MODELS[3]={V3_FVG,V3_OTE,V3_BPR};

struct V42Formation
{
   ulong setup;
   int slot;
   double reference,structural_stop;
   datetime closed;
};
V42Formation g_v42_formations[];

bool V42IndependentModel(const V3Model model)
{
   return model==V3_FVG || model==V3_OTE || model==V3_BPR || model==V3_SILVER;
}

bool V42MarketScheduled(const Session &session,const datetime now)
{
   return session.valid && now>=session.w.start && now<session.w.cutoff;
}

bool V42OpeningAvailable(const Session &session,const datetime now,const datetime closed_bar_open)
{
   return session.valid && session.ready && now>=session.w.range_end &&
          closed_bar_open>=session.w.range_end && now<EntryDeadline(session);
}

bool V42SilverSession(const datetime now,Session &session)
{
   ZeroMemory(session);
   if(!ICTNYWindow(now,true)) return false;
   datetime local=ORB_LocalNow(now,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST);
   datetime day=ORB_Midnight(local);
   for(int i=0;i<3;i++)
   {
      int elapsed=(int)(local-day)-V42_SILVER_STARTS[i]*60;
      if(elapsed<0 || elapsed>=3600) continue;
      datetime start=0,end=0;
      datetime local_start=day+V42_SILVER_STARTS[i]*60;
      if(!ORB_LocalToServer(local_start,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,start) ||
         !ORB_LocalToServer(local_start+3600,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,end) ||
         end-start!=3600 || now<start || now>=end) return false;
      session.id=i+2;
      session.valid=true;
      // Keep the native position-ID parser compatible while making the
      // synthetic strategy window explicit in comments and recovery records.
      session.tag="ORB|SB|"+IntegerToString(i+1)+"|"+ORB_DateKey(day);
      session.w.day=day;
      session.w.start=start;
      session.w.range_end=start;
      session.w.cutoff=end;
      session.w.end=end;
      session.w.exit_time=end;
      return true;
   }
   return false;
}

bool V42RouteAt(const datetime now)
{
   if(!InpV42IndependentRouting) return false;
   for(int i=0;i<4;i++)
      if(V42MarketScheduled(g_sessions[i],now) && now<EntryDeadline(g_sessions[i])) return true;
   Session silver;
   return V42SilverSession(now,silver);
}

void V42RoutingExposure(const datetime now,const datetime closed_bar_open,const bool market_ready,
                        const bool m15_ready,const string unavailable_reason="")
{
   bool any_opening=false;
   for(int slot=0;slot<4;slot++)
   {
      Session session=g_sessions[slot];
      bool opening=V42OpeningAvailable(session,now,closed_bar_open);
      any_opening=any_opening || opening;
      if(!V42MarketScheduled(session,now)) continue;
      for(int side=-1;side<=1;side+=2)
         for(int i=0;i<ArraySize(V42_MARKET_MODELS);i++)
         {
            V3Model model=V42_MARKET_MODELS[i];
            bool available=false;
            string reason="";
            if(now>=EntryDeadline(session)) reason="entry_deadline";
            else if(!InpV42IndependentRouting && !opening)
               reason=(now<session.w.range_end || (closed_bar_open>0 && closed_bar_open<session.w.range_end))
                      ? "opening_range_wait" : "opening_range_unavailable";
            else if(!market_ready) reason=(unavailable_reason=="" ? "market_context_unavailable" : unavailable_reason);
            else
            {
               available=true;
               if(model==V3_FVG && !m15_ready) reason="m15_unavailable_m5_available";
            }
            V42RouteExposure(model,session.id,side,now,true,available,reason);
         }
   }
   Session silver;
   if(!V42SilverSession(now,silver)) return;
   bool route_available=InpV42IndependentRouting || any_opening;
   string reason="";
   if(!route_available) reason="opening_range_unavailable";
   else if(!market_ready) reason=(unavailable_reason=="" ? "market_context_unavailable" : unavailable_reason);
   for(int side=-1;side<=1;side+=2)
      V42RouteExposure(V3_SILVER,silver.id,side,now,true,market_ready && route_available,reason);
}

void V42AddCompletedOpening(const Session &session,const datetime now,V3Level &levels[])
{
   if(!session.valid || !session.ready || now<session.w.range_end ||
      session.low<=0 || session.high<=session.low) return;
   V3AddLevel(levels,session.high,1,V3_EXTERNAL|V3_ORB_LEVEL,session.w.range_end);
   V3AddLevel(levels,session.low,-1,V3_EXTERNAL|V3_ORB_LEVEL,session.w.range_end);
}

void V42SilverLevels(const datetime now,V3Level &levels[])
{
   ArrayResize(levels,0);
   ArrayCopy(levels,g_v3_levels);
   for(int i=0;i<4;i++)
      if(now>=g_sessions[i].w.start && now<g_sessions[i].w.end)
         V42AddCompletedOpening(g_sessions[i],now,levels);
}

Session V42SignalSession(const V3Signal &signal,const datetime now)
{
   Session result={};
   if(signal.session==V42_SILVER_SLOT)
      V42SilverSession(now,result);
   else if(signal.session>=0 && signal.session<4)
      result=g_sessions[signal.session];
   return result;
}

void V42SignalLevels(const V3Signal &signal,const datetime now,V3Level &levels[])
{
   if(!InpV42IndependentRouting || !V42IndependentModel(signal.model))
   {
      ArrayResize(levels,0);
      ArrayCopy(levels,g_v3_levels);
      if(signal.session>=0 && signal.session<4)
         V42AddCompletedOpening(g_sessions[signal.session],now,levels);
   }
   else if(signal.session==V42_SILVER_SLOT)
      V42SilverLevels(now,levels);
   else
   {
      ArrayResize(levels,0);
      ArrayCopy(levels,g_v3_levels);
      if(signal.session>=0 && signal.session<4)
         V42AddCompletedOpening(g_sessions[signal.session],now,levels);
   }
}

// Execution and arbitration use the same concrete window as formation.
// Ordinary ORB candidates retain their original session record.
Session V42ExecutionSession(const V3Signal &signal,const datetime now)
{
   if(InpV42IndependentRouting && V42IndependentModel(signal.model))
      return V42SignalSession(signal,now);
   Session result={};
   if(signal.session>=0 && signal.session<4) result=g_sessions[signal.session];
   return result;
}

datetime V42SignalFormation(const V3Signal &signal)
{
   if(!InpV42IndependentRouting || !V42IndependentModel(signal.model)) return 0;
   for(int i=0;i<ArraySize(g_v42_formations);i++)
      if(g_v42_formations[i].setup==signal.id && g_v42_formations[i].slot==signal.session &&
         g_v42_formations[i].reference==signal.reference &&
         g_v42_formations[i].structural_stop==signal.invalidation)
         return g_v42_formations[i].closed;
   return 0;
}

bool V42ClosedInSession(const datetime closed,const Session &session)
{
   return closed>=session.w.start && closed<EntryDeadline(session);
}

datetime V42MarketFormation(const V3Signal &signal,const int bar_seconds)
{
   if(signal.model==V3_OTE) return signal.origin+bar_seconds;
   // The FVG and BPR origin is the displacement bar, one bar before the gap closes.
   return signal.origin+2*bar_seconds;
}

void V42AppendFormation(const V3Signal &signal,const datetime formed,V3Signal &out[])
{
   const int count=ArraySize(out);
   if(ArrayResize(out,count+1,64)!=count+1) return;
   out[count]=signal;
   const int index=ArraySize(g_v42_formations);
   if(ArrayResize(g_v42_formations,index+1,64)!=index+1) return;
   g_v42_formations[index].setup=signal.id;
   g_v42_formations[index].slot=signal.session;
   g_v42_formations[index].reference=signal.reference;
   g_v42_formations[index].structural_stop=signal.invalidation;
   g_v42_formations[index].closed=formed;
}

void V42KeepMarketProposals(const V3Signal &proposals[],const Session &session,
                            const int bar_seconds,const datetime confirmed,const datetime now,V3Signal &out[])
{
   for(int i=0;i<ArraySize(proposals);i++)
   {
      V3Signal signal=proposals[i];
      if(!V42IndependentModel(signal.model) || signal.model==V3_SILVER) continue;
      datetime formed=V42MarketFormation(signal,bar_seconds);
      if(formed>now || !V42ClosedInSession(formed,session)) continue;
      if(signal.method==V3_CONFIRM &&
         (confirmed<formed || confirmed>now || !V42ClosedInSession(confirmed,session))) continue;
      V42AppendFormation(signal,formed,out);
   }
}

void V42MarketSignals(const int slot,const MqlRates &bars[],const MqlRates &setup[],
                      const datetime now,V3Signal &out[])
{
   Session session=g_sessions[slot];
   if(!V42MarketScheduled(session,now) || now>=EntryDeadline(session)) return;
   V3Regime regime=V3Classify(g_v3_context,now,session.w.range_end);
   V3Level levels[];
   ArrayCopy(levels,g_v3_levels);
   V42AddCompletedOpening(session,now,levels);
   datetime confirmed=bars[1].time+300;
   for(int side=-1;side<=1;side+=2)
   {
      V3Signal proposals[];
      V3RetracementSignals(bars,g_v3_context,slot,regime,side,g_v3_context.atr,now,proposals);
      if(V31LegacyEntry()==false && (InpV31ResearchCase==V31_LIMIT_CONFIRM || V32MarketConfirmation()))
         for(int k=2;k<=InpICTSetupBars+1 && bars[k].time>=g_attach_bar;k++)
         {
            if(!V3Contiguous(bars,k+5,300)) break;
            double atr=V3ATR(bars,k+1,InpV32ATRPeriod);
            if(atr>0 && V3Impulse(bars,k,side,atr))
               V3FollowUpSignals(bars,g_v3_context,levels,k,slot,regime,side,atr,now,proposals);
         }
      V42KeepMarketProposals(proposals,session,300,confirmed,now,out);
      ArrayResize(proposals,0);
      V3M15Signals(setup,bars,g_v3_context,levels,slot,regime,side,now,proposals);
      V42KeepMarketProposals(proposals,session,900,confirmed,now,out);
   }
}

void V42SilverSignals(const MqlRates &bars[],const datetime now,V3Signal &out[])
{
   Session silver;
   if(!V42SilverSession(now,silver)) return;
   datetime confirmed=bars[1].time+300;
   if(confirmed>now || !V42ClosedInSession(confirmed,silver)) return;
   V3Level levels[];
   V42SilverLevels(now,levels);
   // Preserve the frozen regime clock where the ORB route was itself available.
   datetime regime_open=silver.w.start;
   for(int i=0;i<4;i++)
      if(V42OpeningAvailable(g_sessions[i],now,bars[1].time))
      {
         regime_open=g_sessions[i].w.range_end;
         break;
      }
   V3Regime regime=V3Classify(g_v3_context,now,regime_open);
   // Frozen emission reads its deadline from a session slot. Restore it before publishing.
   Session saved=g_sessions[0];
   g_sessions[0]=silver;
   V3Signal proposals[];
   for(int side=-1;side<=1;side+=2)
      for(int k=3;k<=InpICTSetupBars+1 && bars[k].time>=g_attach_bar;k++)
      {
         if(!V3Contiguous(bars,k+5,300)) break;
         if(bars[k].time<silver.w.start) break;
         datetime formed=bars[k-1].time+300;
         if(formed>confirmed || !V42ClosedInSession(formed,silver)) continue;
         double atr=V3ATR(bars,k+1,InpV32ATRPeriod);
         if(atr>0 && V3Impulse(bars,k,side,atr))
            V3FollowUpSignals(bars,g_v3_context,levels,k,0,regime,side,atr,now,proposals);
      }
   g_sessions[0]=saved;
   for(int i=0;i<ArraySize(proposals);i++)
   {
      V3Signal signal=proposals[i];
      if(signal.model!=V3_SILVER) continue;
      signal.session=V42_SILVER_SLOT;
      V42AppendFormation(signal,signal.origin+600,out);
   }
}

void V42RouteSignals(const MqlRates &bars[],const MqlRates &setup[],
                     const datetime now,V3Signal &signals[])
{
   ArrayResize(g_v42_formations,0);
   if(!InpV42IndependentRouting) return;
   int kept=0;
   for(int i=0;i<ArraySize(signals);i++)
      if(!V42IndependentModel(signals[i].model)) signals[kept++]=signals[i];
   ArrayResize(signals,kept);
   for(int slot=0;slot<4;slot++) V42MarketSignals(slot,bars,setup,now,signals);
   V42SilverSignals(bars,now,signals);
}

#endif
