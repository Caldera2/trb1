#ifndef ORB_V42_ROUTING_FIXTURES_MQH
#define ORB_V42_ROUTING_FIXTURES_MQH

void V42RoutingCheck(const string name,const bool passed);

void V42FixtureCandle(MqlRates &rates[],const int shift,const int direction,const double open,
                      const double high,const double low,const double close)
{
   rates[shift].open=(direction>0 ? open : 200-open);
   rates[shift].high=(direction>0 ? high : 200-low);
   rates[shift].low=(direction>0 ? low : 200-high);
   rates[shift].close=(direction>0 ? close : 200-close);
}

void V42FixtureBars(MqlRates &rates[],const datetime now,const int seconds)
{
   ArrayResize(rates,96);
   for(int i=0;i<ArraySize(rates);i++)
   {
      rates[i].time=now-i*seconds;
      V42FixtureCandle(rates,i,1,100,101,99,100);
   }
}

void V42FixtureContext(const datetime now)
{
   for(int i=0;i<4;i++) ZeroMemory(g_sessions[i]);
   ZeroMemory(g_v3_context);
   g_v3_context.atr=2;
   g_v3_context.m5.atr=2;
   g_v3_context.m15.atr=2;
   g_attach_bar=now-86400;
   ArrayResize(g_v3_levels,0);
   ArrayResize(g_v42_formations,0);
}

int V42FixtureSignalIndex(const V3Signal &signals[],const V3Model model,const int side)
{
   for(int i=0;i<ArraySize(signals);i++)
      if(signals[i].model==model && signals[i].direction==side) return i;
   return -1;
}

bool V42FixtureSignal(const V3Signal &signals[],const V3Model model,const int side)
{
   int index=V42FixtureSignalIndex(signals,model,side);
   return index>=0 && signals[index].mode==V32_SHADOW &&
          side*(signals[index].invalidation-signals[index].stop)>0;
}

void V42FixtureMarket(const int side)
{
   string suffix=(side>0 ? "_long" : "_short");
   datetime now=D'2026.11.24 08:15:00';
   V42FixtureContext(now);
   g_sessions[0].valid=true;
   g_sessions[0].w.start=now-900;
   g_sessions[0].w.range_end=now+900;
   g_sessions[0].w.cutoff=now+3600;
   g_sessions[0].w.end=now+7200;
   g_sessions[0].w.exit_time=g_sessions[0].w.end;
   MqlRates bars[],m15[];
   V3Signal signals[];
   V42FixtureBars(bars,now,300);
   V42FixtureCandle(bars,2,side,100.5,101,99,99.7);
   V42FixtureCandle(bars,1,side,100.4,106,100.2,105.6);
   V3SessionSignals(0,bars,m15,now,signals);
   V42RoutingCheck("baseline_requires_opening_range"+suffix,ArraySize(signals)==0);
   V42MarketSignals(0,bars,m15,now,signals);
   V42RoutingCheck("ote_before_range"+suffix,V42FixtureSignal(signals,V3_OTE,side));
   V42RoutingCheck("order_block_stays_on_frozen_route"+suffix,
                    V42FixtureSignalIndex(signals,V3_OB,side)<0 &&
                    V42FixtureSignalIndex(signals,V3_VOLUME,side)<0);
   int ote=V42FixtureSignalIndex(signals,V3_OTE,side);
   bool formed=(ote>=0 && V42MarketFormation(signals[ote],300)==now);
   V42RoutingCheck("ote_closed_formation"+suffix,formed);

   V42FixtureBars(bars,now,300);
   V42FixtureCandle(bars,5,side,102.2,103,101.8,102);
   V42FixtureCandle(bars,4,side,102.5,103,98,98.2);
   V42FixtureCandle(bars,2,side,100,106,99,105.5);
   V42FixtureCandle(bars,1,side,102.5,106,102,105);
   g_sessions[0].w.range_end=now-300;
   ArrayResize(signals,0);
   V42MarketSignals(0,bars,m15,now,signals);
   V42RoutingCheck("fvg_missing_opening_range"+suffix,V42FixtureSignal(signals,V3_FVG,side));
   V42RoutingCheck("bpr_missing_opening_range"+suffix,V42FixtureSignal(signals,V3_BPR,side));
   ArrayResize(signals,0);
   V42MarketSignals(0,bars,m15,g_sessions[0].w.cutoff,signals);
   V42RoutingCheck("exclusive_original_cutoff"+suffix,ArraySize(signals)==0);

   V42FixtureBars(bars,now,300);
   V42FixtureBars(m15,now,900);
   V42FixtureCandle(m15,2,side,100,106,99,105.5);
   V42FixtureCandle(m15,1,side,102.5,106,102,105);
   ArrayResize(signals,0);
   V42MarketSignals(0,bars,m15,now,signals);
   int gap=V42FixtureSignalIndex(signals,V3_FVG,side);
   V42RoutingCheck("m15_gap_uses_closed_third_candle"+suffix,
                    gap>=0 && V42MarketFormation(signals[gap],900)==now);
   ArrayResize(signals,0);
   V42MarketSignals(0,bars,m15,now-1,signals);
   V42RoutingCheck("m15_gap_unavailable_one_second_before_close"+suffix,
                    V42FixtureSignalIndex(signals,V3_FVG,side)<0);

   V3Signal proposal={};
   proposal.model=V3_FVG;
   proposal.direction=side;
   proposal.origin=now-600;
   proposal.method=V3_CONFIRM;
   V3Signal confirmation[];
   ArrayResize(confirmation,1);
   confirmation[0]=proposal;
   V42KeepMarketProposals(confirmation,g_sessions[0],300,now+300,now+300,signals);
   V42RoutingCheck("confirmation_after_same_session_formation"+suffix,ArraySize(signals)==1);
   g_sessions[0].w.start=now+60;
   ArrayResize(signals,0);
   V42KeepMarketProposals(confirmation,g_sessions[0],300,now+300,now+300,signals);
   V42RoutingCheck("confirmation_cannot_follow_previous_session_formation"+suffix,
                    ArraySize(signals)==0);
}

bool V42FixtureSilverStart(const datetime local,datetime &start)
{
   return ORB_LocalToServer(local,ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,start);
}

void V42FixtureSilver(const int side)
{
   string suffix=(side>0 ? "_long" : "_short");
   datetime start=0;
   bool converted=V42FixtureSilverStart(D'2026.11.24 03:00:00',start);
   V42RoutingCheck("silver_local_clock_conversion"+suffix,converted);
   if(!converted) return;
   datetime bar=start+1200,now=bar+37;
   V42FixtureContext(now);
   MqlRates bars[];
   V42FixtureBars(bars,bar,300);
   V42FixtureCandle(bars,4,side,99,101,97,100);
   V42FixtureCandle(bars,3,side,100.3,106,100.2,105.7);
   V42FixtureCandle(bars,2,side,103.3,106,103,105.8);
   V42FixtureCandle(bars,1,side,102.5,107,102,106.5);
   V3AddLevel(g_v3_levels,side>0 ? 98 : 102,-side,V3_EXTERNAL,bars[5].time);
   V3Signal signals[];
   V42SilverSignals(bars,now,signals);
   int silver=V42FixtureSignalIndex(signals,V3_SILVER,side);
   V42RoutingCheck("silver_outside_orb"+suffix,silver>=0 && V42FixtureSignal(signals,V3_SILVER,side));
   V42RoutingCheck("silver_slot_and_60_second_expiry"+suffix,
                    silver>=0 && signals[silver].session==V42_SILVER_SLOT &&
                    signals[silver].session_id==2 && signals[silver].expiry==now+60 && !g_sessions[0].valid);
   V42RoutingCheck("silver_does_not_publish_other_sweep_models"+suffix,ArraySize(signals)==1);

   ArrayResize(signals,0);
   for(int i=0;i<ArraySize(bars);i++) bars[i].time+=3600-300-1200;
   V42SilverSignals(bars,start+3600-17,signals);
   silver=V42FixtureSignalIndex(signals,V3_SILVER,side);
   V42RoutingCheck("silver_exact_window_expiry_on_nonminute_quote"+suffix,
                    silver>=0 && signals[silver].expiry==start+3600);
   ArrayResize(signals,0);
   V42SilverSignals(bars,start+3600,signals);
   V42RoutingCheck("silver_window_end_is_exclusive"+suffix,ArraySize(signals)==0);

   for(int i=0;i<ArraySize(bars);i++) bars[i].time-=2700;
   V42SilverSignals(bars,start+600,signals);
   V42RoutingCheck("silver_rejects_formation_from_outside_window"+suffix,ArraySize(signals)==0);
}

void V42RunRoutingFixtures()
{
   V42FixtureMarket(1);
   V42FixtureMarket(-1);
   V42FixtureSilver(1);
   V42FixtureSilver(-1);
   V42RoutingCheck("only_registered_models_change_route",
                    V42IndependentModel(V3_FVG) && V42IndependentModel(V3_OTE) &&
                    V42IndependentModel(V3_BPR) && V42IndependentModel(V3_SILVER) &&
                    !V42IndependentModel(V3_ORB) && !V42IndependentModel(V3_MOMENTUM) &&
                    !V42IndependentModel(V3_RETEST) && !V42IndependentModel(V3_PO3) &&
                    !V42IndependentModel(V3_MMBM) && !V42IndependentModel(V3_MMSM));
   Session window;
   datetime winter=0,summer=0,afternoon=0;
   bool winter_ok=V42FixtureSilverStart(D'2026.02.03 10:00:00',winter);
   bool summer_ok=V42FixtureSilverStart(D'2026.07.07 10:00:00',summer);
   bool afternoon_ok=V42FixtureSilverStart(D'2026.07.07 14:00:00',afternoon);
   V42RoutingCheck("silver_ny_winter_time",
                    winter_ok && V42SilverSession(winter,window) && window.id==3 &&
                    ORB_FromServer(winter,InpBrokerUTCMinutes,InpBrokerDST)==D'2026.02.03 15:00:00');
   V42RoutingCheck("silver_ny_summer_time",
                    summer_ok && V42SilverSession(summer,window) && window.id==3 &&
                    ORB_FromServer(summer,InpBrokerUTCMinutes,InpBrokerDST)==D'2026.07.07 14:00:00');
   V42RoutingCheck("silver_ny_afternoon_window",
                    afternoon_ok && V42SilverSession(afternoon,window) && window.id==4 &&
                    !V42SilverSession(afternoon-1,window));
   V42FixtureContext(D'2026.11.24 08:15:00');
}

#endif
