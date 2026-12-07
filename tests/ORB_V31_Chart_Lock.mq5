// Starts two indicator workers in separate charts. Neither worker submits orders.
input string InpLockFirst="EURUSD";
input string InpLockSecond="GBPUSD";
void OnStart()
{
   if(InpLockFirst==InpLockSecond) return;
   string key="TRB1_Fixture_"+(string)GetTickCount64()+".";
   string symbols[2];
   symbols[0]=InpLockFirst; symbols[1]=InpLockSecond;
   string slots[2]={"First","Second"};
   long charts[2]={0,0};
   int workers[2]={INVALID_HANDLE,INVALID_HANDLE};
   bool issued=true;
   for(int i=0;i<2;i++)
   {
      if(!SymbolSelect(symbols[i],true))
      {
         issued=false;
         continue;
      }
      charts[i]=ChartOpen(symbols[i],PERIOD_M5);
      workers[i]=iCustom(symbols[i],PERIOD_M5,"ORB_V31_Lock_Worker",key,slots[i]);
      if(charts[i]==0 || workers[i]==INVALID_HANDLE ||
         !ChartIndicatorAdd(charts[i],0,workers[i]))
      {
         PrintFormat("V31 chart setup failed for %s chart=%I64d handle=%d error=%d",
                     symbols[i],charts[i],workers[i],GetLastError());
         issued=false;
      }
   }
   ulong deadline=GetTickCount64()+15000;
   while(issued && !IsStopped() && GetTickCount64()<deadline &&
         (!GlobalVariableCheck(key+"First") || !GlobalVariableCheck(key+"Second")))
      Sleep(50);
   double a=0,b=0;
   bool complete=GlobalVariableGet(key+"First",a) && GlobalVariableGet(key+"Second",b);
   bool exclusive=issued && complete && ((a==1 && b==-1) || (a==-1 && b==1));
   for(int i=0;i<2;i++)
   {
      if(charts[i]>0) ChartClose(charts[i]);
      if(workers[i]!=INVALID_HANDLE) IndicatorRelease(workers[i]);
   }
   deadline=GetTickCount64()+5000;
   double lock=1;
   while(exclusive && GetTickCount64()<deadline)
   {
      if(GlobalVariableGet(key+"Lock",lock) && lock==0) break;
      Sleep(50);
   }
   PrintFormat("TRB1_V31_CHART_LOCK first=%.0f second=%.0f result=%s",a,b,
               exclusive && lock==0 ? "PASS" : "FAIL");
   GlobalVariablesDeleteAll(key);
}
