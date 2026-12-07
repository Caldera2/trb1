#property strict
// Read-only Headway quote export. Each record is timestamp_msc, Bid, Ask as 24 binary bytes.
input string InpSymbols="EURUSD,GBPUSD,USDJPY";
input datetime InpFrom=D'2026.03.02';
input datetime InpTo=D'2026.04.01';
input string InpExport="TRB1_V33_March";

struct QuoteRow
{
   long time_msc;
   double bid,ask;
};

void OnStart()
{
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO ||
      AccountInfoString(ACCOUNT_SERVER)!="Headway-Demo" || InpFrom>=InpTo || InpTo>D'2026.12.01')
      return;
   string symbols[];
   int count=StringSplit(InpSymbols,',',symbols);
   int manifest=FileOpen(InpExport+"_meta.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(manifest==INVALID_HANDLE) return;
   FileWrite(manifest,"symbol","point","minimum_lot","contract","price_currency","stop_points","ticks","missing_chunks","from","to_exclusive");
   for(int s=0;s<count && !IsStopped();s++)
   {
      string symbol=symbols[s];
      if(!SymbolSelect(symbol,true)) continue;
      int file=FileOpen(InpExport+"_"+symbol+".bin",FILE_WRITE|FILE_BIN);
      if(file==INVALID_HANDLE) continue;
      long quotes=0;
      int missing=0;
      MqlTick ticks[];
      QuoteRow rows[];
      for(datetime day=InpFrom;day<InpTo && !IsStopped();day+=86400)
      {
         MqlDateTime date;
         if(!TimeToStruct(day,date) || date.day_of_week==0 || date.day_of_week==6) continue;
         // Full London and New York research sessions and the subsequent four-hour observation.
         for(int hour=4;hour<24 && !IsStopped();hour+=4)
         {
            ulong first=(ulong)(day+hour*3600)*1000;
            ulong last=(ulong)MathMin(InpTo,day+(hour+4)*3600)*1000-1;
            ResetLastError();
            int read=CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,first,last);
            if(read<=0) { missing++; continue; }
            if(ArrayResize(rows,read)<read) break;
            int valid=0;
            for(int i=0;i<read;i++)
            {
               if(ticks[i].bid<=0 || ticks[i].ask<ticks[i].bid) continue;
               rows[valid].time_msc=ticks[i].time_msc;
               rows[valid].bid=ticks[i].bid;
               rows[valid].ask=ticks[i].ask;
               valid++;
            }
            if(valid==0) { missing++; continue; }
            uint written=FileWriteArray(file,rows,0,valid);
            if(written!=(uint)valid) { missing++; break; }
            quotes+=written;
         }
      }
      FileClose(file);
      FileWrite(manifest,symbol,SymbolInfoDouble(symbol,SYMBOL_POINT),SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN),
                SymbolInfoDouble(symbol,SYMBOL_TRADE_CONTRACT_SIZE),SymbolInfoString(symbol,SYMBOL_CURRENCY_PROFIT),
                SymbolInfoInteger(symbol,SYMBOL_TRADE_STOPS_LEVEL),quotes,missing,
                TimeToString(InpFrom,TIME_DATE),TimeToString(InpTo,TIME_DATE));
      FileFlush(manifest);
      PrintFormat("TRB1_V33_TICK_EXPORT %s ticks=%I64d missing_chunks=%d",symbol,quotes,missing);
   }
   FileClose(manifest);
   Print("TRB1_V33_TICK_EXPORT complete");
}
