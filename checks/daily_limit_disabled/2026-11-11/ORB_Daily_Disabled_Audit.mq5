#property strict
#property description "Read-only daily-limit deployment and open-position snapshot."
void OnStart()
{
   int file=FileOpen("ORB_Daily_Disabled_Audit.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file==INVALID_HANDLE) return;
   string date=TimeToString(TimeCurrent(),TIME_DATE); StringReplace(date,".","");
   FileWrite(file,StringFormat("ACCOUNT broker_time=%s login=%I64d demo=%s connected=%s balance=%.2f equity=%.2f positions=%d orders=%d",
      TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),AccountInfoInteger(ACCOUNT_LOGIN),
      (string)(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO),(string)TerminalInfoInteger(TERMINAL_CONNECTED),
      AccountInfoDouble(ACCOUNT_BALANCE),AccountInfoDouble(ACCOUNT_EQUITY),PositionsTotal(),OrdersTotal()));
   for(int i=0;i<PositionsTotal();i++)
   {
      ulong ticket=PositionGetTicket(i); if(ticket==0) continue;
      FileWrite(file,StringFormat("POSITION ticket=%I64u symbol=%s magic=%I64d side=%I64d volume=%.2f entry=%.8f SL=%.8f TP=%.8f profit=%.2f",
         ticket,PositionGetString(POSITION_SYMBOL),PositionGetInteger(POSITION_MAGIC),PositionGetInteger(POSITION_TYPE),
         PositionGetDouble(POSITION_VOLUME),PositionGetDouble(POSITION_PRICE_OPEN),PositionGetDouble(POSITION_SL),
         PositionGetDouble(POSITION_TP),PositionGetDouble(POSITION_PROFIT)));
   }
   string symbols[]={"EURUSD","GBPUSD","USDJPY"};
   for(int i=0;i<3;i++)
   {
      string identity=AccountInfoString(ACCOUNT_SERVER)+"|"+symbols[i]+"|"+(string)AccountInfoInteger(ACCOUNT_LOGIN)+"|"+(string)(26021201+i);
      uint hash=2166136261,second=5381;
      for(int j=0;j<StringLen(identity);j++) { uint ch=(uint)StringGetCharacter(identity,j); hash=(hash^ch)*16777619;second=second*33+ch; }
      string prefix=StringFormat("O%08X%08X.",hash,second);
      double baseline=0,halt=0,cause=0;
      bool e=GlobalVariableGet(prefix+"E"+date,baseline),h=GlobalVariableGet(prefix+"H"+date,halt),c=GlobalVariableGet(prefix+"HC"+date,cause);
      FileWrite(file,StringFormat("STATE symbol=%s magic=%d baseline_present=%s baseline=%.2f halt_present=%s halt=%.0f cause_present=%s cause=%.0f",
         symbols[i],26021201+i,(string)e,baseline,(string)h,halt,(string)c,cause));
   }
   for(long chart=ChartFirst();chart>=0;chart=ChartNext(chart))
   {
      string expert=ChartGetString(chart,CHART_EXPERT_NAME);
      if(expert=="ORB_EA" || expert=="Equity_Logger")
         FileWrite(file,StringFormat("CHART symbol=%s expert=%s",ChartSymbol(chart),expert));
   }
   FileClose(file); Print("DAILY_DISABLED_AUDIT snapshot saved; read only; no trade requests");
}
