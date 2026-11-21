// Include the prior all-virtual exposure fixture; its OnStart is not run.
// No native OrderSend can be reached through the included EA or Trade library.
#define OnStart UnusedPreviousHoldTests
#include "../../../tests/ORB_Hold_Losing_Test.mq5"
#undef OnStart

void OnStart()
{
   g_prefix="NO_DAILY_UNIT_"+(string)GetTickCount64()+".";
   test_now=D'2026.11.11 09:00';
   g_trade.SetExpertMagicNumber(InpMagic);
   Check(InpMaxDailyLoss==0,"daily equity limit defaults disabled");
   Check(ValidateInputs(),"zero daily limit passes actual EA input validation");
   for(int side=0;side<2;side++)
   {
      bool buy=side==0; string label=buy ? "BUY" : "SELL";
      Reset(buy); test_equity=500; ManagePositions(test_now);
      Check(!g_halt && test_present && test_requests==0,label+" 50% equity drawdown does not daily-halt or close");
      Reset(buy,true); test_equity=500; ManagePositions(test_now);
      Check(!g_halt && test_present && test_requests==0,label+" profitable position not closed by account drawdown");
      Reset(buy,true);
      Check(!CloseManaged(test_ticket,"daily halt") && test_requests==0,label+" explicit daily close action disabled");
      Reset(buy); Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),HALT_DAILY_LOSS);
      g_day=0; DailyReset(test_now);
      Check(!g_halt && g_halt_cause==HALT_UNKNOWN && Saved("H"+ORB_DateKey(g_day))==0,
            label+" previous saved daily halt cleared during actual restore");
      Check(g_baseline==1000 && Saved("E"+ORB_DateKey(g_day))==1000,label+" original equity baseline retained");
      Reset(buy); g_halt=true; g_halt_cause=HALT_DAILY_LOSS; test_equity=500; ManagePositions(test_now);
      Check(!g_halt && test_present && test_requests==0,label+" stale in-memory daily halt cleared without flattening");
      Reset(buy); g_halt=true; g_halt_cause=HALT_CONSECUTIVE; ManagePositions(test_now);
      Check(g_halt && g_halt_cause==HALT_CONSECUTIVE && test_present && test_requests==0,
            label+" consecutive-loss halt and losing-position management retained");
      Reset(buy); g_halt=true; g_halt_cause=HALT_UNKNOWN; ManagePositions(test_now);
      Check(g_halt && g_halt_cause==HALT_UNKNOWN && test_present && test_requests==0,label+" unknown halt not cleared");
      Reset(buy,true); Save(PositionKey(test_ticket,"E"),(double)(test_now-60)); ManagePositions(test_now);
      Check(!test_present && test_requests==1,label+" independent profitable session exit retained");
      Reset(buy); test_sl=0; ManagePositions(test_now);
      Check(!test_present && test_requests==1,label+" missing-SL safety close retained");
   }
   Reset(); test_bid=1.1102; test_ask=1.1104; test_profit=102; ManagePositions(test_now);
   Check(test_present && test_modifications==1 && test_sl>=test_entry,"break-even management still runs");
   int file=FileOpen("ORB_No_Daily_Limit_Test.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file!=INVALID_HANDLE)
   { FileWrite(file,StringFormat("NO_DAILY_TEST_RESULT checks=%d failures=%d native_order_requests=0",test_checks,test_failures)); FileClose(file); }
   PrintFormat("NO_DAILY_TEST_RESULT checks=%d failures=%d native_order_requests=0",test_checks,test_failures);
   GlobalVariablesDeleteAll(g_prefix);
}
