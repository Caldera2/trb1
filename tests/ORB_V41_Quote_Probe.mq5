// An MT5 Strategy Tester expert with quote capture only.
#property strict
input string InpV3JournalRun="";
input long InpV4QuoteFromMsc=0;
input long InpV4QuoteToMsc=0;

struct V41Quote { long time_msc; double bid,ask; };
V41Quote buffer[8192];
int out=INVALID_HANDLE, used=0;
long count=0, first=0, last=0, invalid=0, outside=0;
bool failed=false;

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      InpV3JournalRun=="" || InpV4QuoteFromMsc<=0 ||
      InpV4QuoteToMsc<=InpV4QuoteFromMsc || InpV4QuoteToMsc>(long)D'2026.12.01'*1000)
      return INIT_PARAMETERS_INCORRECT;
   out=FileOpen("V4Quotes_"+InpV3JournalRun+".bin",FILE_WRITE|FILE_BIN);
   return out==INVALID_HANDLE ? INIT_FAILED : INIT_SUCCEEDED;
}
void FlushQuotes()
{
   if(used==0 || failed) return;
   uint wrote=FileWriteArray(out,buffer,0,used);
   failed=(wrote!=(uint)used);
   count+=wrote;
   used=0;
}
void OnTick()
{
   MqlTick quote={};
   if(!SymbolInfoTick(_Symbol,quote) || !MathIsValidNumber(quote.bid) || !MathIsValidNumber(quote.ask) ||
      quote.bid<=0 || quote.ask<quote.bid) { invalid++; return; }
   if(quote.time_msc<InpV4QuoteFromMsc || quote.time_msc>=InpV4QuoteToMsc) { outside++; return; }
   if(failed || quote.time_msc<last) { failed=true; return; }
   if(first==0) first=quote.time_msc;
   last=quote.time_msc;
   buffer[used].time_msc=quote.time_msc;
   buffer[used].bid=quote.bid;
   buffer[used].ask=quote.ask;
   used++;
   if(used==ArraySize(buffer)) FlushQuotes();
}
void OnDeinit(const int reason)
{
   if(out==INVALID_HANDLE) return;
   FlushQuotes();
   FileClose(out);
   int meta=FileOpen("V4Quotes_"+InpV3JournalRun+"_meta.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(meta==INVALID_HANDLE) return;
   FileWrite(meta,"symbol","from_msc","to_exclusive_msc","ticks","first_msc","last_msc",
             "invalid_ticks","outside_ticks","point","tick_size","minimum_lot","contract",
             "price_currency","stop_points","status");
   FileWrite(meta,_Symbol,InpV4QuoteFromMsc,InpV4QuoteToMsc,count,first,last,invalid,outside,_Point,
             SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),
             SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE),SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT),
             SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL),
             failed ? "failed" : (count>0 ? "complete" : "empty"));
   FileClose(meta);
}
