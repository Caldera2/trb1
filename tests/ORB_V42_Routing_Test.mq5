// Native assertions for the isolated routing and diagnostics build.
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

int v42_fixture_output=INVALID_HANDLE;
void V42RoutingCheck(const string name,const bool passed)
{
   FileWrite(v42_fixture_output,"route_and_geometry",name,0,1,passed ? 1 : 0,passed ? "pass" : "fail");
}
#include "ORB_V42_Routing_Fixtures.mqh"

void V42RunGeometryFixtures()
{
   MqlTick tick={};
   tick.bid=100; tick.ask=100.01;
   V3Signal position={};
   position.direction=1;
   position.entry=100.01;
   position.invalidation=99.9;
   position.stop=99.8;
   position.target=100.05;
   position.liquidity=101;
   V42Geometry value=V42Diagnose(position,tick,"liquidity_or_stop");
   V42RoutingCheck("clipping_explains_rejection",value.clipped && value.cause=="clipped_liquidity_below_floor");
   position.liquidity=100.08;
   value=V42Diagnose(position,tick,"liquidity_or_stop");
   V42RoutingCheck("clipped_but_already_insufficient",value.clipped && value.cause=="insufficient_reward_already_before_clip");
   position.liquidity=position.target;
   value=V42Diagnose(position,tick,"liquidity_or_stop");
   V42RoutingCheck("short_reward_without_clipping",!value.clipped && value.cause=="insufficient_projected_reward");
   position.stop=100.02;
   value=V42Diagnose(position,tick,"liquidity_or_stop");
   V42RoutingCheck("nonpositive_risk_distinct",value.cause=="nonpositive_initial_risk");
   position.invalidation=100.001;
   value=V42Diagnose(position,tick,"broker_stops");
   V42RoutingCheck("structural_crossing_distinct",value.structural_crossed && value.cause=="structural_stop_invalidated");
   position.invalidation=99.9;
   value=V42Diagnose(position,tick,"broker_stops");
   V42RoutingCheck("broker_stop_distance_distinct",value.cause=="broker_stop_clearance");
   V42RoutingCheck("native_spread_limit_stays_binding",V32SpreadFailure(1,1,2)=="spread_points");
   V42RoutingCheck("native_submit_is_disabled",V3Submit(position,0,g_v3_levels)=="research_orders_disabled");
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      InpV3AllowDemo || InpV32ShadowMask!=((1<<V3_MODEL_COUNT)-1) || InpV32RestrictedMask!=0 ||
      InpV32ValidatedCells!="" || InpV3JournalRun=="") return INIT_PARAMETERS_INCORRECT;
   v42_fixture_output=FileOpen("V41Fixtures_"+InpV3JournalRun+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(v42_fixture_output==INVALID_HANDLE) return INIT_FAILED;
   FileWrite(v42_fixture_output,"arm","test","direction","expected","observed","status");
   V42RunRoutingFixtures();
   V42RunGeometryFixtures();
   FileClose(v42_fixture_output);
   return INIT_SUCCEEDED;
}
void OnTick() {}
