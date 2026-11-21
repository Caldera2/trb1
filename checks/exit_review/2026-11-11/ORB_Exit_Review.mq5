#property strict
#property description "Read-only export of forex deal reasons and cash flows. No trading functions."
void OnStart()
{
   if(!HistorySelect(D'2026.10.24',TimeCurrent())) { Print("EXIT_REVIEW history unavailable ",GetLastError());return; }
   int file=FileOpen("ORB_Exit_Review.tsv",FILE_WRITE|FILE_CSV|FILE_UNICODE,'\t');
   if(file==INVALID_HANDLE) { Print("EXIT_REVIEW file error ",GetLastError());return; }
   FileWrite(file,"deal","broker_time","time_msc","order","position","symbol","magic","entry","side","reason",
      "price","volume","profit","commission","swap","fee","comment","deal_SL","deal_TP","order_SL","order_TP");
   int count=0;
   for(int i=0;i<HistoryDealsTotal();i++)
   {
      ulong deal=HistoryDealGetTicket(i);if(deal==0) continue;
      ENUM_DEAL_TYPE side=(ENUM_DEAL_TYPE)HistoryDealGetInteger(deal,DEAL_TYPE);
      if(side!=DEAL_TYPE_BUY && side!=DEAL_TYPE_SELL) continue;
      string symbol=HistoryDealGetString(deal,DEAL_SYMBOL);
      if(symbol!="EURUSD" && symbol!="GBPUSD" && symbol!="USDJPY") continue;
      ulong order=(ulong)HistoryDealGetInteger(deal,DEAL_ORDER);
      FileWrite(file,deal,TimeToString((datetime)HistoryDealGetInteger(deal,DEAL_TIME),TIME_DATE|TIME_SECONDS),
         HistoryDealGetInteger(deal,DEAL_TIME_MSC),order,HistoryDealGetInteger(deal,DEAL_POSITION_ID),symbol,
         HistoryDealGetInteger(deal,DEAL_MAGIC),EnumToString((ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal,DEAL_ENTRY)),
         EnumToString(side),EnumToString((ENUM_DEAL_REASON)HistoryDealGetInteger(deal,DEAL_REASON)),
         DoubleToString(HistoryDealGetDouble(deal,DEAL_PRICE),8),DoubleToString(HistoryDealGetDouble(deal,DEAL_VOLUME),8),
         DoubleToString(HistoryDealGetDouble(deal,DEAL_PROFIT),8),DoubleToString(HistoryDealGetDouble(deal,DEAL_COMMISSION),8),
         DoubleToString(HistoryDealGetDouble(deal,DEAL_SWAP),8),DoubleToString(HistoryDealGetDouble(deal,DEAL_FEE),8),
         HistoryDealGetString(deal,DEAL_COMMENT),DoubleToString(HistoryDealGetDouble(deal,DEAL_SL),8),
         DoubleToString(HistoryDealGetDouble(deal,DEAL_TP),8),DoubleToString(HistoryOrderGetDouble(order,ORDER_SL),8),
         DoubleToString(HistoryOrderGetDouble(order,ORDER_TP),8));
      count++;
   }
   FileClose(file);
   PrintFormat("EXIT_REVIEW exported=%d connected=%s login=%I64d positions=%d orders=%d; read only",
      count,(string)TerminalInfoInteger(TERMINAL_CONNECTED),AccountInfoInteger(ACCOUNT_LOGIN),PositionsTotal(),OrdersTotal());
}
