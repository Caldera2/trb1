// Read-only account checks and synthetic fixtures; never initializes/trades EA.
#define OnStart ExistingSelfTests
#include "../../../tests/ORB_SelfTest.mq5"
#undef OnStart

void OnStart()
{
   ExistingSelfTests();
   double entry=1.12007,sl=1.12059,ask=1.11955,risk=sl-entry;
   Check((entry-ask)/risk<1.0,"reproduce EURUSD exact-1R floating-point boundary");
   Check(RiskMultipleReached(-1,ask,entry,risk,1.0,0.00001),"exact EURUSD short 1R is reached");
   Check(!RiskMultipleReached(-1,ask+0.00001,entry,risk,1.0,0.00001),"one EURUSD tick below 1R stays below");
   Check(RiskMultipleReached(1,1.1015,1.1000,0.0015,1.0,0.00001),"exact EURUSD long 1R is reached");
   Check(!RiskMultipleReached(1,1.10149,1.1000,0.0015,1.0,0.00001),"long one tick below threshold rejected");
   Check(RiskMultipleReached(1,150.150,150.000,0.150,1.0,0.001),"USDJPY three-digit exact 1R");
   Check(!RiskMultipleReached(1,150.149,150.000,0.150,1.0,0.001),"USDJPY one tick below 1R rejected");
   Check(RiskMultipleReached(-1,3990.00,4000.00,10.00,1.0,0.01),"XAUUSD two-digit exact 1R");
   Check(!RiskMultipleReached(-1,3990.01,4000.00,10.00,1.0,0.01),"XAUUSD one tick below 1R rejected");
   Check(!RiskMultipleReached(1,2,1,0,1,0.00001),"nonpositive original risk rejected");
   Check(CloseComment("daily halt")=="ORB|DAILYLOSS","daily-loss close tag");
   Check(CloseComment("session hard time exit")=="ORB|TIMEEXIT","hard-time close tag");
   Check(CloseComment("consecutive-loss halt")=="ORB|STREAKHALT","consecutive-loss close tag");
   Check(CloseComment("persisted risk halt")=="ORB|RISKHALT","legacy halt cause remains explicit");
   g_baseline=1000; g_streak=3;
   Check(StringFind(CloseThreshold("daily halt",0),"equity<=980.00")>=0,"daily-loss threshold in log context");
   Check(StringFind(CloseThreshold("consecutive-loss halt",0),"loss_streak>=3")>=0,"streak threshold in log context");
   PrintFormat("ORB_FOREX_SELFTEST_RESULT checks=%d failures=%d",checks,failures);
}
