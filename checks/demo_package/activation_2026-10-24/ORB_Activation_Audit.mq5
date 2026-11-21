#property strict
#property script_show_inputs
#property description "Read-only chart/expert and account snapshot; no execution calls."
void OnStart()
{
   int file=FileOpen("ORB_Activation_Charts.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',',CP_UTF8);
   if(file==INVALID_HANDLE) { Print("ACTIVATION_AUDIT file error ",GetLastError()); return; }
   FileWrite(file,"chart_id","symbol","period","expert","script","window_handle");
   for(long chart=ChartFirst();chart>=0;chart=ChartNext(chart))
   {
      string expert="",script="";
      if(!ChartGetString(chart,CHART_EXPERT_NAME,expert) || !ChartGetString(chart,CHART_SCRIPT_NAME,script))
      { Print("ACTIVATION_AUDIT read error chart=",chart," error=",GetLastError()); FileClose(file); return; }
      FileWrite(file,chart,ChartSymbol(chart),(int)ChartPeriod(chart),expert,script,
                ChartGetInteger(chart,CHART_WINDOW_HANDLE));
   }
   FileFlush(file);
   FileClose(file);
   Print("ACTIVATION_AUDIT account=",AccountInfoInteger(ACCOUNT_LOGIN)," server=",AccountInfoString(ACCOUNT_SERVER),
         " positions=",PositionsTotal()," orders=",OrdersTotal()," charts_saved=ORB_Activation_Charts.csv");
}
