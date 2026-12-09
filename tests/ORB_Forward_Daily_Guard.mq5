// Order-free native fixture for the persistent V3 broker-day loss gate.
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
bool completed=false;

void Check(const bool passed,const string label)
{
   checks++;
   if(!passed) failures++;
   Print(passed ? "PASS " : "FAIL ",label);
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || InpEntryModel!=ENTRY_V3 || InpV3PortfolioDailyLoss<=0)
      return INIT_FAILED;
   if(EA_OnInit()!=INIT_SUCCEEDED) return INIT_FAILED;
   g_v3_account="ForwardDailyFixture."+(string)GetTickCount64()+".";
   return INIT_SUCCEEDED;
}

void OnTick()
{
   if(completed) return;
   completed=true;
   datetime now=TimeTradeServer();
   string day="D"+ORB_DateKey(ORB_Midnight(now));
   GlobalVariablesDeleteAll(g_v3_account);
   double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   bool initialized=equity>0 && V3DailyAllowed(now);
   Check(initialized,"first broker-day check stores an equity baseline");
   Check(MathAbs(V3AccountValue(day)-equity)<0.01,"broker-day baseline is retained in terminal global state");

   double beyond=equity/(1.0-InpV3PortfolioDailyLoss/100.0)*1.01;
   string halt_key=g_v3_account+day+"H";
   if(GlobalVariableCheck(halt_key)) GlobalVariableDel(halt_key);
   bool staged=V3Save(g_v3_account+day,beyond);
   GlobalVariablesFlush();
   bool breached=staged && !V3DailyAllowed(now);
   Check(breached,"loss beyond the configured daily cap blocks new entries");
   Check(V3AccountValue(day+"H")>0,"daily stop is durably latched");
   GlobalVariablesFlush();
   Check(!V3DailyAllowed(now) && V3AccountValue(day+"H")>0,
         "the daily stop remains blocked on the next check");
   GlobalVariablesDeleteAll(g_v3_account);
   PrintFormat("TRB1_FORWARD_DAILY_GUARD checks=%d failures=%d",checks,failures);
}

void OnDeinit(const int reason)
{
   if(!completed) Print("TRB1_FORWARD_DAILY_GUARD did not receive a tester quote");
   GlobalVariablesDeleteAll(g_v3_account);
   EA_OnDeinit(reason);
}
