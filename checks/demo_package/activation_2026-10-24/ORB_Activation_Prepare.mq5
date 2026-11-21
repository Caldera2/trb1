#property strict
#property script_show_inputs
#property description "Prepare four empty charts and cached M1 data; no execution operations."
void OnStart()
{
   for(long id=ChartFirst();id>=0;id=ChartNext(id))
   {
      string existing="";
      if(!ChartGetString(id,CHART_EXPERT_NAME,existing))
      { Print("ACTIVATION_PREPARE cannot read chart ",id," error=",GetLastError()); return; }
      if(StringLen(existing)>0) { Print("ACTIVATION_PREPARE unexpected existing EA chart=",id," expert=",existing); return; }
   }
   string symbols[]={"EURUSD","GBPUSD","USDJPY","USDCAD"};
   int file=FileOpen("ORB_Activation_Prepared.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',',CP_UTF8);
   if(file==INVALID_HANDLE) return;
   FileWrite(file,"symbol","chart_id","window_handle","M1_bars","first_M1","last_M1","final_period");
   for(int i=0;i<4;i++)
   {
      long chart=ChartOpen(symbols[i],PERIOD_M1);
      if(chart==0) { Print("ACTIVATION_PREPARE chart failure ",symbols[i]); break; }
      MqlRates rates[];
      int copied=CopyRates(symbols[i],PERIOD_M1,0,7200,rates);
      string existing="";
      if(copied<1000 || !ChartGetString(chart,CHART_EXPERT_NAME,existing) || StringLen(existing)>0)
      { Print("ACTIVATION_PREPARE data or unexpected EA; stopped ",symbols[i]); break; }
      if(!ChartNavigate(chart,CHART_END,-5000)) { Print("ACTIVATION_PREPARE navigation failure"); break; }
      Sleep(300);
      if(!ChartSetSymbolPeriod(chart,symbols[i],PERIOD_M5)) { Print("ACTIVATION_PREPARE period failure"); break; }
      if(!ChartNavigate(chart,CHART_END,0)) { Print("ACTIVATION_PREPARE return navigation failure"); break; }
      ChartRedraw(chart);
      FileWrite(file,symbols[i],chart,ChartGetInteger(chart,CHART_WINDOW_HANDLE),copied,
                TimeToString(rates[0].time,TIME_DATE|TIME_MINUTES),
                TimeToString(rates[copied-1].time,TIME_DATE|TIME_MINUTES),(int)ChartPeriod(chart));
   }
   FileFlush(file);
   FileClose(file);
   Print("ACTIVATION_PREPARE finished; no programs attached; see ORB_Activation_Prepared.csv");
}
