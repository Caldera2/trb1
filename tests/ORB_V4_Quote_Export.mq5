#property strict

input string InpWindow="eval_nov";
input string InpSymbols="XAUUSD,XAGUSD,EURUSD,GBPUSD,USDJPY";

struct QuoteRow
{
   long time_msc;
   double bid,ask;
};

bool ResolveWindow(datetime &first,datetime &last)
{
   if(InpWindow=="development")
   {
      first=D'2025.11.03';
      last=D'2026.01.01';
   }
   else if(InpWindow=="eval_may")
   {
      first=D'2026.05.04';
      last=D'2026.06.01';
   }
   else if(InpWindow=="eval_nov")
   {
      first=D'2026.11.02';
      last=D'2026.12.01';
   }
   else return false;
   return first<last && last<=D'2026.12.01';
}

bool IsResearchSymbol(const string symbol)
{
   return symbol=="EURUSD" || symbol=="GBPUSD" || symbol=="USDJPY" ||
          symbol=="XAUUSD" || symbol=="XAGUSD";
}

void ExportSymbol(const string symbol,const string prefix,const datetime first,const datetime last,
                  const int manifest,const int chunks)
{
   if(!IsResearchSymbol(symbol) || !SymbolSelect(symbol,true)) return;
   const bool metal=(symbol=="XAUUSD" || symbol=="XAGUSD");
   MqlTick ticks[];
   if(metal && InpWindow!="eval_nov")
   {
      // Old metal history is requested only when an early and a late session have native ticks.
      int successful=0;
      for(int probe=0;probe<2 && !IsStopped();probe++)
      {
         datetime anchor=(probe==0 ? first+11*3600 : last-4*86400+11*3600);
         MqlDateTime date;
         while(TimeToStruct(anchor,date) && (date.day_of_week==0 || date.day_of_week==6))
            anchor-=86400;
         const ulong lower=(ulong)anchor*1000;
         const ulong upper=lower+3600*1000-1;
         ResetLastError();
         int count=CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,lower,upper);
         int error=GetLastError();
         FileWrite(chunks,symbol,"probe",lower,upper,MathMax(0,count),0,0,error);
         FileFlush(chunks);
         if(count>0) successful++;
      }
      if(successful<2)
      {
         FileWrite(manifest,symbol,0,0,0,"",0,0,0,TimeToString(first,TIME_DATE),
                   TimeToString(last,TIME_DATE),"older_metal_probe_incomplete");
         FileFlush(manifest);
         return;
      }
   }
   int file=FileOpen(prefix+"_"+symbol+".bin",FILE_WRITE|FILE_BIN|FILE_SHARE_READ);
   if(file==INVALID_HANDLE) return;
   QuoteRow rows[];
   long quotes=0;
   int missing=0;
   bool write_failed=false;
   const int chunk_seconds=5*86400;
   for(datetime start=first;start<last && !IsStopped() && !write_failed;start+=chunk_seconds)
   {
      const datetime stop=(start+chunk_seconds<last ? start+chunk_seconds : last);
      const ulong lower=(ulong)start*1000;
      const ulong upper=(ulong)stop*1000-1;
      ResetLastError();
      int read=CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,lower,upper);
      int error=GetLastError();
      int valid=0;
      if(read>0)
      {
         if(ArrayResize(rows,read)<read) { write_failed=true; break; }
         for(int i=0;i<read;i++)
         {
            if(ticks[i].time_msc<(long)lower || ticks[i].time_msc>(long)upper || ticks[i].bid<=0 ||
               ticks[i].ask<ticks[i].bid) continue;
            rows[valid].time_msc=ticks[i].time_msc;
            rows[valid].bid=ticks[i].bid;
            rows[valid].ask=ticks[i].ask;
            valid++;
         }
         if(valid>0 && FileWriteArray(file,rows,0,valid)!=(uint)valid) { write_failed=true; break; }
      }
      if(valid==0) missing++;
      quotes+=valid;
      FileWrite(chunks,symbol,"tape",lower,upper,valid,valid>0 ? rows[0].time_msc : 0,
                valid>0 ? rows[valid-1].time_msc : 0,error);
      FileFlush(chunks);
   }
   FileClose(file);
   string status=write_failed ? "write_failed" : (IsStopped() ? "stopped" : (quotes ? "exported" : "empty"));
   FileWrite(manifest,symbol,SymbolInfoDouble(symbol,SYMBOL_POINT),SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN),
             SymbolInfoDouble(symbol,SYMBOL_TRADE_CONTRACT_SIZE),SymbolInfoString(symbol,SYMBOL_CURRENCY_PROFIT),
             SymbolInfoInteger(symbol,SYMBOL_TRADE_STOPS_LEVEL),quotes,missing,TimeToString(first,TIME_DATE),
             TimeToString(last,TIME_DATE),status);
   FileFlush(manifest);
   PrintFormat("TRB1_V4_QUOTES %s %s ticks=%I64d missing_chunks=%d status=%s",
               InpWindow,symbol,quotes,missing,status);
}

void OnStart()
{
   string path=TerminalInfoString(TERMINAL_DATA_PATH);
   StringToLower(path);
   bool shadow=StringFind(path,"\\trb1_v3_shadow_terminal")>=0;
   bool unit=StringFind(path,"\\trb1_v3_unit_terminal")>=0;
   if(!shadow && !unit) return;
   for(int i=0;i<80 && !TerminalInfoInteger(TERMINAL_CONNECTED) && !IsStopped();i++) Sleep(250);
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO ||
      AccountInfoString(ACCOUNT_SERVER)!="Headway-Demo") return;
   datetime first=0,last=0;
   if(!ResolveWindow(first,last)) return;

   string prefix="TRB1_V4_"+InpWindow;
   int manifest=FileOpen(prefix+"_meta.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(manifest==INVALID_HANDLE) return;
   int chunks=FileOpen(prefix+"_chunks.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(chunks==INVALID_HANDLE) { FileClose(manifest); return; }
   FileWrite(manifest,"symbol","point","minimum_lot","contract","price_currency","stop_points",
             "ticks","missing_chunks","from","to_exclusive","status");
   FileWrite(chunks,"symbol","kind","from_msc","through_msc","ticks","first_msc","last_msc","mt5_error");
   FileFlush(manifest);
   FileFlush(chunks);
   string symbols[];
   const int count=StringSplit(InpSymbols,',',symbols);
   for(int s=0;s<count && !IsStopped();s++) ExportSymbol(symbols[s],prefix,first,last,manifest,chunks);
   FileClose(chunks);
   FileClose(manifest);
   PrintFormat("TRB1_V4_QUOTES %s complete",InpWindow);
}
