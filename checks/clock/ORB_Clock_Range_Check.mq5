// Verification-only tester adapter: execute the unchanged diagnostic source.
// No trade functions or production EA are included.
#define OnStart ActualRangeDiagnostic
#include "../../ORB_Range_Check.mq5"
#undef OnStart

bool clock_done=false;
void ExportClockBars(const string symbol,const ENUM_TIMEFRAMES tf,const string suffix,const datetime start,const datetime end)
{
   MqlRates bars[]; ArraySetAsSeries(bars,false);
   int n=CopyRates(symbol,tf,start,end-1,bars);
   string name="ORB_CLOCK_"+symbol+"_"+ORB_DateKey(InpDate)+"_"+suffix+".csv";
   int f=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(f==INVALID_HANDLE) { Print("CLOCK_EXPORT_FAILED ",name); return; }
   FileWrite(f,"time","open","high","low","close","tick_volume","spread","real_volume");
   for(int i=0;i<n;i++) FileWrite(f,(long)bars[i].time,DoubleToString(bars[i].open,8),DoubleToString(bars[i].high,8),
      DoubleToString(bars[i].low,8),DoubleToString(bars[i].close,8),bars[i].tick_volume,bars[i].spread,bars[i].real_volume);
   FileClose(f);
   PrintFormat("CLOCK_EXPORT %s bars=%d",name,n);
}
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER)) { Print("Clock adapter runs only in Strategy Tester"); return INIT_FAILED; }
   PrintFormat("CLOCK_WRAPPER_BEGIN TERMINAL_MAXBARS=%d date=%s symbol=%s",TerminalInfoInteger(TERMINAL_MAXBARS),ORB_DateKey(InpDate),_Symbol);
   return INIT_SUCCEEDED;
}
void OnTick()
{
   if(clock_done || TimeCurrent()<ORB_Midnight(InpDate)+9*3600) return;
   clock_done=true;
   ActualRangeDiagnostic();
   string symbol=(InpSymbol=="" ? _Symbol : InpSymbol);
   datetime start=ORB_Midnight(InpDate)+8*3600,end=start+30*60;
   ExportClockBars(symbol,PERIOD_M1,"M1",start,end);
   ExportClockBars(symbol,PERIOD_M5,"M5",start,end);
   PrintFormat("CLOCK_WRAPPER_DONE symbol=%s date=%s",symbol,ORB_DateKey(InpDate));
   TesterStop();
}
