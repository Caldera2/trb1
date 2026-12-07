// Runs assertions against the ACTUAL EA/common functions. Never initializes
// the EA and never sends orders. Run as a script in a disposable terminal.
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

int checks=0,failures=0;
void Check(const bool pass,const string name)
{
   checks++;
   if(!pass) { failures++; Print("FAIL: ",name); }
   else Print("PASS: ",name);
}

void V3Checks()
{
   bool weights=true;
   for(int i=0;i<V3_MODEL_COUNT;i++)
   {
      V3Profile p=V3_PROFILES[i];
      weights=weights && p.alignment+p.structure+p.liquidity+p.zone+p.impulse+p.timing+p.reward==100 &&
              p.first_r<p.second_r && p.second_r<p.trail_r;
   }
   Check(weights,"V3 model profiles use bounded scoring and ordered management milestones");
   datetime bar_time=D'2026.10.20 10:35';
   ulong id=V3SignalID(bar_time,V3_OB,1);
   Check(id==V3SignalID(bar_time,V3_OB,1),"V3 setup identity is stable");
   Check(id!=V3SignalID(bar_time,V3_FVG,1) && id!=V3SignalID(bar_time,V3_OB,-1) &&
         id!=V3SignalID(bar_time+300,V3_OB,1),"V3 strategy, side and origin have distinct identities");
   Check(V3CommentID("ORB|0|20261020|V"+(string)id)==id &&
         V3CommentID("ORB|0|20261020|M64")==0,"V3 broker-comment attribution");

   V3Level levels[];
   V3AddLevel(levels,106,1,V3_INTERNAL,bar_time-600);
   V3AddLevel(levels,110,1,V3_EXTERNAL,bar_time-600);
   V3AddLevel(levels,100,-1,V3_EXTERNAL|V3_EQUAL,bar_time-300);
   V3AddLevel(levels,101,-1,V3_EXTERNAL,bar_time+300);
   Check(V3Nearest(levels,1,105,V3_INTERNAL|V3_EXTERNAL)==106,"V3 closer opposing internal liquidity");
   Check(V3Nearest(levels,1,105,V3_EXTERNAL)==110,"V3 external-only objective");
   Check(V3Nearest(levels,-1,100,V3_EXTERNAL)==0,"V3 equality is not a target");
   MqlRates raid={};
   raid.time=bar_time; raid.low=98; raid.high=105; raid.close=104;
   Check(V3Raided(levels,raid,1,1,V3_EXTERNAL)==100,"V3 sweep excludes future-confirmed liquidity");
   raid.close=100;
   Check(V3Raided(levels,raid,1,1,V3_EQUAL)==0,"V3 sweep requires reclaim of the cluster");
   V3Zone first={100,105,bar_time-600}, second={103,107,bar_time}, overlap={};
   Check(V3Overlap(first,second,overlap) && overlap.low==103 && overlap.high==105 &&
         overlap.origin==bar_time,"V3 balanced range and formation timestamp");
   second.low=105;
   Check(!V3Overlap(first,second,overlap),"V3 zero-width overlap excluded");
   V3Context c={};
   c.news=true; c.quiet=true;
   Check(V3Classify(c,bar_time,bar_time)==V3_NEWS,"V3 news supersedes opening and low volatility");
   c.news=false;
   Check(V3Classify(c,bar_time,bar_time)==V3_QUIET,"V3 low volatility blocks a normal opening");
   c.quiet=false;
   Check(V3Classify(c,bar_time,bar_time)==V3_OPEN,"V3 opening regime");
   Check(V3Classify(c,bar_time,bar_time-7200)==V3_RANGE,"V3 range without directional bias");
   c.trend=1; c.m15.bias=-1;
   Check(V3Classify(c,bar_time,bar_time-7200)==V3_PULLBACK,"V3 aligned higher timeframe with local pullback");
   c.m15.bias=1; c.h1.mss=-1;
   Check(V3Classify(c,bar_time,bar_time-7200)==V3_REVERSAL,"V3 structural reversal");
   c.h1.mss=0;
   Check(V3Classify(c,bar_time,bar_time-7200)==V3_TREND,"V3 directional trend");

   V3Signal plan={};
   plan.model=V3_FVG; plan.method=V3_LIMIT; plan.regime=V3_PULLBACK;
   plan.direction=1; plan.id=id; plan.entry=101; plan.invalidation=99; plan.stop=98;
   plan.liquidity=108; plan.target=107; plan.origin=bar_time; plan.expiry=bar_time+600;
   plan.end=bar_time+3600; plan.first_r=1; plan.second_r=2; plan.trail_r=3;
   plan.stagnation=10; plan.zone_quality=1; plan.structure=true; plan.displacement=1;
   plan.trail_atr=1.0; plan.scale_pct=25.0;
   int base=V3Score(plan,c,1.5);
   c.h1.bias=1; c.h4.bias=1; c.daily.bias=1;
   Check(V3Score(plan,c,2.5)>base && V3Score(plan,c,2.5)<=100,"V3 aligned quality and R influence score");
   V3Signal rival=plan;
   plan.score=72; rival.score=71;
   Check(V3Better(plan,rival) && !V3Better(rival,plan),"V3 ties are resolved after comparing score");
   rival.score=72; rival.target=106;
   Check(V3Better(plan,rival),"V3 same-score tie uses reward to risk");
   string backup=g_prefix;
   g_prefix="ORB_V3_TEST_"+(string)GetTickCount64()+".";
   V3Signal recovered={};
   Check(!V3Load(id,recovered),"V3 incomplete or missing trade plan is not recovered");
   Check(V3Store(plan,0.04) && V3Load(id,recovered) && recovered.model==plan.model &&
         recovered.method==V3_LIMIT && recovered.stop==98 && recovered.target==107 &&
         recovered.end==plan.end && recovered.first_r==1 && recovered.scale_pct==25,
         "V3 durable plan round trip includes originating model, protection and policy");
   string old_account=g_v3_account;
   g_v3_account=g_prefix;
   Check(V3TryLock() && !V3TryLock(),"V3 account lock excludes a second submission");
   V3Unlock();
   bool reacquired=V3TryLock();
   Check(reacquired,"V3 account lock is reusable after release");
   if(reacquired)
   {
      Check(V3BeginIntent(id) && Saved("V3Intent")==V3AccountValue("Intent") &&
            (ulong)Saved("V3Setup")==id,"V3 persists the request identity on both sides of the account lock");
      V3ClearIntent();
      Check(V3AccountValue("Intent")==0 && Saved("V3Setup")==0,"V3 reconciled request clears its reservation");
      V3Unlock();
   }
   double total=0,shared=0;
   Check(!V3Exposure(_Symbol,ORDER_TYPE_BUY,1.0,1.0,0,total,shared),
         "V3 open exposure without a broker stop cannot be budgeted");
   g_v3_account=old_account;
   double first_r=0,second_r=0,trail_r=0;
   V31Milestones(plan,1.7,first_r,second_r,trail_r);
   Check(first_r>0 && first_r<second_r && second_r<trail_r && trail_r<1.7,
         "V3.1 adaptive ladder is reachable ahead of capped liquidity");
   V31Milestones(plan,4.0,first_r,second_r,trail_r);
   Check(first_r==1 && second_r==2 && trail_r==3,"V3.1 leaves reachable milestones intact");
   Check(V31RecoveryPhase(V31_PREPARED,V31_NO_PROOF,false,false)==V31_PREPARED,
         "V3.1 prepared but unsent partial can resume");
   Check(V31RecoveryPhase(V31_SUBMITTING,V31_NO_PROOF,false,false)==V31_SUBMITTING &&
         V31RecoveryPhase(V31_SUBMITTING,V31_NO_PROOF,false,true)==V31_SUBMITTING,
         "V3.1 ambiguous partial and full requests are not repeated");
   Check(V31RecoveryPhase(V31_SUBMITTING,V31_EXECUTED,false,false)==V31_FINISHED,
         "V3.1 a tagged partial deal completes the stage");
   Check(V31RecoveryPhase(V31_SUBMITTING,V31_NO_PROOF,true,false)==V31_FINISHED,
         "V3.1 external volume reduction consumes an ambiguous partial safely");
   Check(V31RecoveryPhase(V31_SUBMITTING,V31_REFUSED,false,true)==V31_IDLE,
         "V3.1 broker refusal releases the full-close intent");
   Check(V31RecoveryPhase(V31_SUBMITTING,V31_EXECUTED,true,true)==V31_IDLE,
         "V3.1 an executed full intent can manage a confirmed remainder");
   Check(V31Prepare(id,V31_PARTIAL_ONE,0.04,0.01),"V3.1 flush the prepared partial");
   V31ExitIntent draft=V31ReadIntent(id,V31_PARTIAL_ONE);
   Check(draft.phase==V31_PREPARED && draft.before==0.04 && draft.amount==0.01 && draft.sequence==1,
         "V3.1 restart reloads amount and distinguishes unsent from ambiguous");
   Check(V31WritePhase(id,V31_PARTIAL_ONE,V31_SUBMITTING) &&
         V31ReadIntent(id,V31_PARTIAL_ONE).phase==V31_SUBMITTING,
         "V3.1 restart reloads the submission boundary");
   V31ExitIntent other=V31ReadIntent(id,V31_FULL);
   Check(other.phase==V31_IDLE && other.sequence==0,"V3.1 full-close state has independent durable keys");
   GlobalVariablesDeleteAll(g_prefix);
   g_prefix=backup;
}

void V32Checks()
{
   Check(V32ModeFor(V3_ORB,true)==V32_ACTIVE && V32ModeFor(V3_TURTLE,true)==V32_SHADOW,
         "V3.2 default Turtle Soup shadows while ORB remains active");
   Check(V32ModeFor(V3_ORB,false)==V32_SHADOW,"V3.2 a disabled legacy toggle still permits shadow scanning");
   V3Signal plan={};
   plan.model=V3_TURTLE; plan.direction=1; plan.session_id=0; plan.regime=V3_RANGE;
   ArrayResize(g_v32_cells,1);
   g_v32_cells[0]="TurtleSoup/EURUSD/L/Range/A";
   Check(V32CellAllowed(plan,"EURUSD") && !V32CellAllowed(plan,"GBPUSD"),
         "V3.2 restricted rules are instrument-specific");
   plan.direction=-1;
   Check(!V32CellAllowed(plan,"EURUSD"),"V3.2 restricted rules are direction-specific");
   plan.direction=1; plan.session_id=1;
   Check(!V32CellAllowed(plan,"EURUSD"),"V3.2 restricted rules are session-specific");
   plan.session_id=0; plan.regime=V3_TREND;
   Check(!V32CellAllowed(plan,"EURUSD"),"V3.2 restricted rules are regime-specific");
   ArrayResize(g_v32_cells,0);
   Check(!V32CellAllowed(plan,"EURUSD"),"V3.2 empty evidence is ineligible");
   MqlRates sweep={},confirmation={};
   sweep.high=105; sweep.low=98; sweep.close=102;
   confirmation.high=107; confirmation.low=100; confirmation.close=106;
   Check(V32TurtleConfirm(sweep,confirmation,1,101,103),"V3.2 long confirms after an inside-origin reclaim");
   confirmation.close=105;
   Check(!V32TurtleConfirm(sweep,confirmation,1,101,103),"V3.2 equal confirmation high is insufficient");
   confirmation.close=106; confirmation.low=97;
   Check(!V32TurtleConfirm(sweep,confirmation,1,101,103),"V3.2 resweep invalidates the reversal confirmation");
   sweep.high=105; sweep.low=98; sweep.close=102;
   confirmation.high=103; confirmation.low=96; confirmation.close=97;
   Check(V32TurtleConfirm(sweep,confirmation,-1,103,101),"V3.2 short confirmation mirrors long confirmation");
   Check(!V32TurtleConfirm(sweep,confirmation,-1,103,104),"V3.2 prior candle must start on the inside");
   Check(V32SpreadFailure(1*_Point,20*_Point,20*_Point)=="" &&
         V32SpreadFailure(6*_Point,20*_Point,40*_Point)=="spread_to_stop" &&
         V32SpreadFailure(4*_Point,50*_Point,20*_Point)=="spread_to_reward",
         "V3.2 spread checks both initial risk and available reward");
   Check(V32SpreadFailure((InpMaxSpreadPoints+1)*_Point,1000*_Point,1000*_Point)=="spread_points",
         "V3.2 instrument point ceiling is mandatory");
   Check(V32DemoIdentity(true,7,"Fixture",7,"Fixture") &&
         !V32DemoIdentity(false,7,"Fixture",7,"Fixture") &&
         !V32DemoIdentity(true,7,"Fixture",8,"Fixture") &&
         !V32DemoIdentity(true,7,"Fixture",7,"Other"),
         "V3.2 order fixture requires the exact separate demo identity");
}

void OnStart()
{
   int minutes=0;
   Check(ORB_HHMM("09:30",minutes) && minutes==570,"HH:MM parse");
   Check(!ORB_HHMM("24:00",minutes),"reject hour 24");
   Check(!ORB_HHMM("9:30",minutes),"reject ambiguous time format");
   Check(!ORB_HHMM("aa:00",minutes),"reject nonnumeric time");
   Check(ORB_IsDST(D'2026.03.29 00:59:59',ORB_DST_EU)==false,"EU before spring transition");
   Check(ORB_IsDST(D'2026.03.29 01:00:00',ORB_DST_EU),"EU spring transition");
   Check(!ORB_IsDST(D'2026.10.25 01:00:00',ORB_DST_EU),"EU autumn transition");
   Check(!ORB_IsDST(D'2026.03.08 06:59:59',ORB_DST_US),"US before spring transition");
   Check(ORB_IsDST(D'2026.03.08 07:00:00',ORB_DST_US),"US spring transition");
   Check(!ORB_IsDST(D'2026.11.01 06:00:00',ORB_DST_US),"US autumn transition");
   datetime server=0;
   Check(ORB_LocalToServer(D'2026.03.16 09:30',ORB_NEW_YORK,120,ORB_DST_EU,server) &&
         server==D'2026.03.16 15:30',"US/EU spring mismatch week");
   Check(ORB_LocalToServer(D'2026.04.01 09:30',ORB_NEW_YORK,120,ORB_DST_EU,server) &&
         server==D'2026.04.01 16:30',"NY summer -> broker summer");
   Check(ORB_LocalToServer(D'2026.10.26 09:30',ORB_NEW_YORK,120,ORB_DST_EU,server) &&
         server==D'2026.10.26 15:30',"US/EU autumn mismatch week");
   Check(ORB_LocalToServer(D'2026.11.02 09:30',ORB_NEW_YORK,120,ORB_DST_EU,server) &&
         server==D'2026.11.02 16:30',"NY winter -> broker winter");
   Check(!ORB_LocalToServer(D'2026.03.08 02:30',ORB_NEW_YORK,120,ORB_DST_EU,server),"reject nonexistent NY hour");
   Check(!ORB_LocalToServer(D'2026.11.01 01:30',ORB_NEW_YORK,120,ORB_DST_EU,server),"reject repeated NY hour");
   Check(!ORB_LocalToServer(D'2026.03.29 01:30',ORB_LONDON,120,ORB_DST_EU,server),"reject nonexistent London hour");
   Check(!ORB_LocalToServer(D'2026.10.25 01:30',ORB_LONDON,120,ORB_DST_EU,server),"reject repeated London hour");
   ORB_Window w;
   Check(ORB_MakeWindow(D'2026.10.20',ORB_SERVER,120,ORB_DST_EU,23*60,4*60,2*60,30,-1,w) &&
         w.end==D'2026.10.21 04:00' && w.cutoff==D'2026.10.21 02:00',"overnight session date");
   Check(!ORB_MakeWindow(D'2026.10.20',ORB_SERVER,120,ORB_DST_EU,8*60,17*60,8*60+30,30,-1,w),"cutoff must follow range");
   Check(!ORB_MakeWindow(D'2026.03.08',ORB_NEW_YORK,120,ORB_DST_EU,1*60,4*60,3*60,30,-1,w),"reject session spanning DST jump");
   double samples[5]={10,20,30,40,50};
   Check(Percentile(samples,0)==10 && Percentile(samples,100)==50 && Percentile(samples,25)==20 &&
         Percentile(samples,10)==14,"percentiles and boundaries");

   Session s; ZeroMemory(s); s.high=100; s.low=90;
   s.w.range_end=D'2026.10.20 08:30'; s.w.cutoff=D'2026.10.20 12:00';
   MqlRates closed,previous; ZeroMemory(closed); ZeroMemory(previous);
   closed.time=D'2026.10.20 08:30'; closed.close=101.1; previous.close=100;
   datetime now=closed.time+PeriodSeconds(InpSignalTF);
   Check(ClosedDirection(s,closed,previous,now,now,1)==1,"fresh close above buffered range");
   closed.close=101;
   Check(ClosedDirection(s,closed,previous,now,now,1)==0,"equality is not breakout");
   closed.high=105; closed.close=100;
   Check(ClosedDirection(s,closed,previous,now,now,1)==0,"intrabar touch ignored");
   closed.close=101.1; previous.close=102;
   Check(ClosedDirection(s,closed,previous,now,now,1)==0,"no repeated same-side signal");
   closed.close=88.9; previous.close=90;
   Check(ClosedDirection(s,closed,previous,now,now,1)==-1,"fresh short close");
   Check(ClosedDirection(s,closed,previous,now,now+61,1)==0,"stale signal rejected");
   Check(ClosedDirection(s,closed,previous,now+60,now+60,1)==0,"gapped confirmation rejected");
   closed.time=s.w.range_end-PeriodSeconds(InpSignalTF);
   Check(ClosedDirection(s,closed,previous,s.w.range_end,s.w.range_end,1)==0,"range candle cannot confirm itself");
   closed.time=s.w.cutoff-PeriodSeconds(InpSignalTF);
   Check(ClosedDirection(s,closed,previous,s.w.cutoff,s.w.cutoff,1)==0,"cutoff is exclusive");

   // V2 closed-bar predicates and retest state: no orders and no terminal globals.
   MqlRates v2; ZeroMemory(v2);
   v2.low=100; v2.high=110; v2.open=101; v2.close=109;
   Check(MomentumCandle(v2,1,0.60,0.75),"V2 strong bullish candle");
   Check(!MomentumCandle(v2,-1,0.60,0.75),"V2 wrong candle direction");
   v2.open=109; v2.close=101;
   Check(MomentumCandle(v2,-1,0.60,0.75),"V2 strong bearish candle");
   v2.open=106; v2.close=109;
   Check(!MomentumCandle(v2,1,0.60,0.75),"V2 weak candle body");
   v2.open=100; v2.close=106;
   Check(!MomentumCandle(v2,1,0.60,0.75),"V2 close not near high");
   v2.high=100; v2.low=100; v2.open=100; v2.close=100;
   Check(!MomentumCandle(v2,1,0.60,0.75),"V2 zero range candle");

   v2.low=99; v2.high=105; v2.open=100; v2.close=104;
   Check(RetestDecision(v2,1,100,1,1)==1,"V2 bullish boundary retest");
   v2.low=98;
   Check(RetestDecision(v2,1,100,1,1)==-1,"V2 deep penetration invalidates");
   v2.low=102;
   Check(RetestDecision(v2,1,100,1,1)==0,"V2 no boundary touch");
   v2.low=99; v2.close=100;
   Check(RetestDecision(v2,1,100,1,1)==-1,"V2 boundary close invalidates");
   v2.close=101;
   Check(RetestDecision(v2,1,100,1,1)==0,"V2 buffered equality not confirmation");
   v2.low=95; v2.high=101; v2.open=100; v2.close=96;
   Check(RetestDecision(v2,-1,100,1,1)==1,"V2 bearish boundary retest");
   Check(FailureClose(98,1,100,1) && FailureClose(102,-1,100,1),"V2 symmetric breakout failure");
   Check(!FailureClose(99,1,100,1) && !FailureClose(101,-1,100,1),"V2 failure threshold equality excluded");

   Session setup; ZeroMemory(setup); setup.high=100; setup.low=90; setup.tag="fixture";
   double old_atr=g_atr; g_atr=10;
   v2.time=D'2026.10.20 08:35'; v2.low=99; v2.high=105; v2.open=100; v2.close=104;
   int tf_seconds=PeriodSeconds(InpSignalTF);
   Check(RetestSignal(setup,v2,1,1)==0 && setup.pending_direction==1,"V2 fresh break only arms");
   Check(RetestSignal(setup,v2,0,1)==0 && setup.pending_direction==1,"V2 cannot confirm on breakout candle");
   v2.time+=tf_seconds;
   Check(RetestSignal(setup,v2,0,1)==1 && setup.pending_direction==0,"V2 subsequent retest consumed once");
   Check(RetestSignal(setup,v2,0,1)==0,"V2 no repeated retest");
   RetestSignal(setup,v2,1,1);
   v2.time+=2*tf_seconds;
   Check(RetestSignal(setup,v2,0,1)==0 && setup.pending_direction==0,"V2 missing candle resets pending setup");
   RetestSignal(setup,v2,1,1);
   v2.time+=(InpRetestBars+1)*tf_seconds;
   Check(RetestSignal(setup,v2,0,1)==0 && setup.pending_direction==0,"V2 expired retest cannot enter");
   g_atr=old_atr;

   // Parallel model predicates, both directions and strict boundaries.
   MqlRates older,newer,reject; ZeroMemory(older); ZeroMemory(newer); ZeroMemory(reject);
   double zl=0,zh=0;
   older.high=100; older.low=95; newer.low=102; newer.high=108;
   Check(ICTGap(older,newer,1,2,zl,zh) && zl==100 && zh==102,"ICT bullish FVG exact gap");
   Check(!ICTGap(older,newer,1,2.1,zl,zh),"ICT gap minimum width");
   Check(!ICTGap(older,newer,-1,0,zl,zh),"ICT no bearish gap on bullish sequence");
   older.low=110; older.high=115; newer.high=108; newer.low=100;
   Check(ICTGap(older,newer,-1,2,zl,zh) && zl==108 && zh==110,"ICT bearish FVG");
   reject.low=101; reject.high=106; reject.open=102; reject.close=105;
   Check(ICTZoneReject(reject,1,100,103),"ICT bullish rejection");
   reject.low=99;
   Check(!ICTZoneReject(reject,1,100,103),"ICT bullish zone invalidated");
   reject.low=94; reject.high=99; reject.open=98; reject.close=95;
   Check(ICTZoneReject(reject,-1,97,100),"ICT bearish rejection");
   reject.high=101;
   Check(!ICTZoneReject(reject,-1,97,100),"ICT bearish zone invalidated");
   reject.low=96; reject.high=106; reject.close=101;
   Check(ICTSweep(reject,1,100,2),"ICT sell-side raid and reclaim");
   reject.close=100;
   Check(!ICTSweep(reject,1,100,2),"ICT sweep requires strict reclaim");
   reject.close=99;
   Check(ICTSweep(reject,-1,100,2),"ICT buy-side raid and reclaim");
   Check(ICTOTE(1,100,200,zl,zh) && MathAbs(zl-121)<1e-8 && MathAbs(zh-138)<1e-8,"ICT bullish OTE 62-79");
   Check(ICTOTE(-1,200,100,zl,zh) && MathAbs(zl-162)<1e-8 && MathAbs(zh-179)<1e-8,"ICT bearish OTE 62-79");
   Check(!ICTOTE(1,200,100,zl,zh),"ICT invalid impulse");
   Check(ModelCount(0)==0 && ModelCount(MODEL_FVG|MODEL_FVG)==1,"ICT repeated detector counted once");
   Check(ModelCount(MODEL_BASE|MODEL_FVG|MODEL_SWEEP|MODEL_BREAKER)==4,"ICT distinct detector mask");
   Check(ModelCount(4095)==12,"ICT all twelve detectors counted");
   MqlRates zones[5];
   for(int j=0;j<5;j++) { ZeroMemory(zones[j]); zones[j].low=105; zones[j].high=110; }
   Check(ICTZoneIntact(zones,3,1,100,103) && ICTFirstZoneTouch(zones,3,100,103),"ICT untouched bullish zone");
   zones[2].low=102;
   Check(!ICTFirstZoneTouch(zones,3,100,103),"ICT first-touch gate");
   zones[2].low=99;
   Check(!ICTZoneIntact(zones,3,1,100,103),"ICT earlier invalidation");
   datetime ny_server=0;
   Check(ORB_LocalToServer(D'2026.10.20 10:00',ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,ny_server) &&
         ICTNYWindow(ny_server,true),"ICT Silver Bullet start inclusive");
   Check(ORB_LocalToServer(D'2026.10.20 11:00',ORB_NEW_YORK,InpBrokerUTCMinutes,InpBrokerDST,ny_server) &&
         !ICTNYWindow(ny_server,true),"ICT Silver Bullet end exclusive");

   // Synthetic custom symbol verifies CopyRates boundaries without broker data.
   string symbol="ORB_SELFTEST_RANGE";
   bool custom=false;
   if(!SymbolExist(symbol,custom)) Check(CustomSymbolCreate(symbol,"ORB tests"),"custom fixture creation");
   Check(SymbolSelect(symbol,true),"custom fixture selection");
   MqlRates rates[31]; datetime start=D'2026.10.20 08:00';
   for(int i=0;i<31;i++)
   {
      ZeroMemory(rates[i]); rates[i].time=start+i*60;
      rates[i].open=2000; rates[i].close=2000; rates[i].high=2001+i;
      rates[i].low=1999-i; rates[i].tick_volume=100;
   }
   rates[30].high=9000; rates[30].low=1; // Must be excluded from [08:00,08:30).
   Check(CustomRatesReplace(symbol,start,start+86400,rates)==31,"install synthetic M1 fixture");
   double high=0,low=0; int count=0; string reason=""; bool ok=false;
   for(int i=0;i<10;i++)
   {
      ok=ORB_Range(symbol,start,start+1800,high,low,count,reason);
      if(ok) break; Sleep(100);
   }
   Check(ok && count==30 && high==2030 && low==1970,"range exact endpoints; next candle excluded");
   Check(CustomRatesDelete(symbol,start+10*60,start+10*60)==1,"delete one opening minute");
   Check(!ORB_Range(symbol,start,start+1800,high,low,count,reason),"missing opening minute blocks range");
   Check(!ORB_Range(symbol,start+86400,start+86400+1800,high,low,count,reason),"holiday/no history blocks range");
   SymbolSelect(symbol,false); CustomSymbolDelete(symbol);
   V3Checks();
   V32Checks();
   PrintFormat("ORB_SELFTEST_RESULT checks=%d failures=%d",checks,failures);
}
