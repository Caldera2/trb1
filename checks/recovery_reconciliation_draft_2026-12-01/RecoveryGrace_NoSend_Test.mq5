#property strict
#include "ORB_RecoveryGrace.mqh"

int g_checks=0,g_failures=0;
bool g_dirty=false,g_waiting=false,g_visible=false,g_recovered=false,g_closed=false;
ulong g_started_ms=0;

void Check(const bool pass,const string label)
{
   g_checks++;
   if(!pass) g_failures++;
   Print("RECOVERY_GRACE_",pass?"PASS ":"FAIL ",label);
}

void SimulateTick(const ulong now_ms)
{
   // Match OnTick: refresh if dirty, manage the protected position, then
   // avoid clearing dirty again while a recent entry is awaiting history.
   if(g_dirty) g_dirty=false;
   g_waiting=false;
   if(g_visible) g_recovered=true;
   else if(ORB_RecoveryGraceActive(now_ms,1.09,g_started_ms))
   {
      g_dirty=true;
      g_waiting=true;
   }
   else g_closed=true;
   if(g_dirty && !g_waiting) g_dirty=false;
}

int OnInit()
{
   ulong start=0;
   Check(ORB_RecoveryGraceActive(1000,1.09,start) && start==1000,"protected position starts monotonic grace");
   Check(ORB_RecoveryGraceActive(2000,1.09,start),"grace persists across multiple ticks");
   Check(ORB_RecoveryGraceActive(30000,1.09,start),"grace remains active at 29 seconds");
   Check(!ORB_RecoveryGraceActive(31000,1.09,start),"grace expires at 30 seconds");
   Check(!ORB_RecoveryGraceActive(32000,1.09,start),"expired position remains fail-safe eligible");
   Check(!ORB_RecoveryGraceActive(2000,0,start),"position without broker stop does not receive grace");
   start=50000;
   Check(ORB_RecoveryGraceActive(1000,1.09,start) && start==1000,"system counter reset restarts bounded grace");

   g_dirty=true;
   SimulateTick(1000);
   SimulateTick(2000);
   SimulateTick(3000);
   Check(g_dirty && g_waiting && !g_closed,"retries across repeated history-missing ticks");
   g_visible=true;
   SimulateTick(4000);
   Check(g_recovered && !g_closed,"late history recovers without safety close");

   g_dirty=true;g_waiting=false;g_visible=false;g_recovered=false;g_closed=false;g_started_ms=0;
   SimulateTick(1000);
   SimulateTick(31000);
   Check(g_closed && !g_waiting,"unresolved position reaches fail-safe after grace");

   Print("RECOVERY_GRACE_RESULT ",g_checks," checks; failures=",g_failures);
   ExpertRemove();
   return INIT_SUCCEEDED;
}

void OnTick(){}
