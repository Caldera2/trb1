#ifndef ORB_V42_DIAGNOSTICS_MQH
#define ORB_V42_DIAGNOSTICS_MQH

struct V42Geometry
{
   string cause;
   double risk,reward,projected_target,required_reward;
   bool structural_crossed,clipped;
};

V42Geometry V42Diagnose(const V3Signal &signal,const MqlTick &tick,const string native)
{
   V42Geometry result={};
   int side=signal.direction;
   double opposing=(side>0 ? tick.bid : tick.ask);
   double gap=MinStopDistance();
   double cost=InpBreakEvenCostPoints*_Point;
   result.risk=side*(signal.entry-signal.stop);
   result.reward=side*(signal.target-signal.entry);
   result.required_reward=(result.risk+cost)*InpICTMinTargetR+cost;
   result.projected_target=signal.liquidity;
   result.structural_crossed=signal.invalidation>0 && side*(opposing-signal.invalidation)<=0;
   result.cause="";
   double free_reward=0;
   if(signal.liquidity>0)
   {
      double projected=(side>0 ? PriceFloor(signal.liquidity) : PriceCeil(signal.liquidity));
      result.clipped=side*(projected-signal.target)>SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)/2;
      free_reward=side*(projected-signal.entry);
   }
   if(native=="liquidity_or_stop")
   {
      if(result.risk<=0) result.cause="nonpositive_initial_risk";
      else if(result.clipped) result.cause=(free_reward>=result.required_reward ? "clipped_liquidity_below_floor"
                                                                                : "insufficient_reward_already_before_clip");
      else result.cause=(result.reward<=0 ? "nonpositive_final_reward" : "insufficient_projected_reward");
   }
   else if(native=="trigger_invalidated")
      result.cause=(result.structural_crossed ? "structural_stop_invalidated" : "chart_trigger_invalidated");
   else if(native=="broker_stops")
   {
      if(result.structural_crossed) result.cause="structural_stop_invalidated";
      else if(signal.stop<=0 || side*(opposing-signal.stop)<gap) result.cause="broker_stop_clearance";
      else result.cause="broker_target_clearance";
   }
   else if(native=="limit_distance")
   {
      double executable=(side>0 ? tick.ask : tick.bid);
      if(side*(executable-signal.entry)<gap) result.cause="limit_entry_clearance";
      else if(result.risk<gap) result.cause="limit_stop_clearance";
      else result.cause="limit_target_clearance";
   }
   else if(native=="limit_distance_atr") result.cause="limit_beyond_atr_distance";
   else if(native=="late_quote") result.cause="market_chase";
   return result;
}

#endif
