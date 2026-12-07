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
   PrintFormat("ORB_SELFTEST_RESULT checks=%d failures=%d",checks,failures);
}
