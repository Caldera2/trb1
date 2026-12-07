#property strict
// Records broker specifications and a native sizing probe. Sends no orders.
void OnStart()
{
   int file=FileOpen("TRB1_V32_Metal_Catalog.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(file==INVALID_HANDLE) { Print("TRB1_V32_METAL_CATALOG unavailable"); return; }
   FileWrite(file,"symbol","base","quote","digits","point","tick_size","contract_size",
             "min_lots","lot_step","spread_points","minimum_stops_points","expiration_flags",
             "trade_mode","modeled_loss_per_1_price_unit_at_min_lot");
   int count=0;
   for(int i=0;i<SymbolsTotal(false);i++)
   {
      string symbol=SymbolName(i,false);
      string base=SymbolInfoString(symbol,SYMBOL_CURRENCY_BASE);
      if(base!="XAU" && base!="XAG" && base!="XPT" && base!="XPD") continue;
      if(!SymbolSelect(symbol,true)) continue;
      MqlTick tick={};
      double minimum=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN),pnl=0;
      bool quoted=SymbolInfoTick(symbol,tick) && tick.ask>1 &&
                  OrderCalcProfit(ORDER_TYPE_BUY,symbol,minimum,tick.ask,tick.ask-1,pnl);
      FileWrite(file,symbol,base,SymbolInfoString(symbol,SYMBOL_CURRENCY_PROFIT),
                SymbolInfoInteger(symbol,SYMBOL_DIGITS),SymbolInfoDouble(symbol,SYMBOL_POINT),
                SymbolInfoDouble(symbol,SYMBOL_TRADE_TICK_SIZE),SymbolInfoDouble(symbol,SYMBOL_TRADE_CONTRACT_SIZE),
                minimum,SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP),SymbolInfoInteger(symbol,SYMBOL_SPREAD),
                SymbolInfoInteger(symbol,SYMBOL_TRADE_STOPS_LEVEL),SymbolInfoInteger(symbol,SYMBOL_EXPIRATION_MODE),
                EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(symbol,SYMBOL_TRADE_MODE)),
                quoted ? DoubleToString(-pnl,8) : "");
      count++;
   }
   FileClose(file);
   PrintFormat("TRB1_V32_METAL_CATALOG symbols=%d demo=%s",count,
               AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO ? "yes" : "no");
}
