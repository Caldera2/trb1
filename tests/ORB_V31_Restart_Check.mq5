// No order sends. Run twice in the same portable terminal with different phases.
#property script_show_inputs
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

input bool InpRestoreState=false;
input string InpRestartFixture="V31RestartA";
void OnStart()
{
   g_prefix=InpRestartFixture+".";
   const ulong id=2026030677;
   if(!InpRestoreState)
   {
      GlobalVariablesDeleteAll(g_prefix);
      bool success=V31Prepare(id,V31_PARTIAL_ONE,0.10,0.02) &&
                   V31Prepare(id,V31_FULL,0.10,0.10) &&
                   V31WritePhase(id,V31_FULL,V31_SUBMITTING);
      PrintFormat("TRB1_V31_RESTART prepare=%s",success ? "PASS" : "FAIL");
      return;
   }
   V31ExitIntent partial=V31ReadIntent(id,V31_PARTIAL_ONE);
   V31ExitIntent full=V31ReadIntent(id,V31_FULL);
   bool success=partial.phase==V31_PREPARED && MathAbs(partial.amount-0.02)<1e-8 &&
                full.phase==V31_SUBMITTING && MathAbs(full.amount-0.10)<1e-8 &&
                V31RecoveryPhase(full.phase,V31_NO_PROOF,false,true)==V31_SUBMITTING;
   PrintFormat("TRB1_V31_RESTART restore=%s",success ? "PASS" : "FAIL");
   GlobalVariablesDeleteAll(g_prefix);
}
