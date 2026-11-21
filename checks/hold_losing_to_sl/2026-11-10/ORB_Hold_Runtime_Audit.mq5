#property strict
#property description "Read-only deployment snapshot. No trade requests or state changes."
void OnStart()
{
   int file=FileOpen("ORB_Hold_Runtime_Audit.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file==INVALID_HANDLE) { Print("HOLD_RUNTIME_AUDIT file error ",GetLastError()); return; }
   FileWrite(file,StringFormat("ACCOUNT login=%I64d demo=%s connected=%s balance=%.2f equity=%.2f positions=%d orders=%d",
      AccountInfoInteger(ACCOUNT_LOGIN),(string)(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO),
      (string)TerminalInfoInteger(TERMINAL_CONNECTED),AccountInfoDouble(ACCOUNT_BALANCE),AccountInfoDouble(ACCOUNT_EQUITY),PositionsTotal(),OrdersTotal()));
   string symbols[]={"EURUSD","GBPUSD","USDJPY"};
   for(int i=0;i<3;i++)
   {
      string identity=AccountInfoString(ACCOUNT_SERVER)+"|"+symbols[i]+"|"+(string)AccountInfoInteger(ACCOUNT_LOGIN)+"|"+(string)(26021201+i);
      uint hash=2166136261,second=5381;
      for(int j=0;j<StringLen(identity);j++)
      { uint ch=(uint)StringGetCharacter(identity,j); hash=(hash^ch)*16777619; second=second*33+ch; }
      string prefix=StringFormat("O%08X%08X.",hash,second);
      double baseline=0,halt=0,cause=0;
      bool have_baseline=GlobalVariableGet(prefix+"E20261110",baseline);
      bool have_halt=GlobalVariableGet(prefix+"H20261110",halt);
      bool have_cause=GlobalVariableGet(prefix+"HC20261110",cause);
      FileWrite(file,StringFormat("STATE symbol=%s magic=%d baseline_present=%s baseline=%.2f halt_present=%s halt=%.0f cause_present=%s cause=%.0f",
         symbols[i],26021201+i,(string)have_baseline,baseline,(string)have_halt,halt,(string)have_cause,cause));
   }
   for(long chart=ChartFirst();chart>=0;chart=ChartNext(chart))
   {
      string expert=ChartGetString(chart,CHART_EXPERT_NAME);
      if(expert=="ORB_EA" || expert=="Equity_Logger")
         FileWrite(file,StringFormat("CHART symbol=%s period=%d expert=%s chart=%I64d",ChartSymbol(chart),(int)ChartPeriod(chart),expert,chart));
   }
   FileClose(file);
   Print("HOLD_RUNTIME_AUDIT snapshot saved; read only; no trade requests");
}
