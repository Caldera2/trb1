// Tester-only context capture from the frozen V3.3 detector engine.
#define OnInit FrozenOnInit
#define OnTick FrozenOnTick
#define OnDeinit FrozenOnDeinit
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit

int g_v4_file=INVALID_HANDLE;
bool g_v4_init=false;

input bool InpV4ExportQuotes=false;
input long InpV4QuoteFromMsc=0;
input long InpV4QuoteToMsc=0;

struct V4QuoteRow
{
   long time_msc;
   double bid,ask;
};

V4QuoteRow g_v4_quotes[8192];
int g_v4_quote_file=INVALID_HANDLE;
int g_v4_buffer_used=0;
long g_v4_first_quote=0,g_v4_last_quote=0,g_v4_quotes_written=0;
long g_v4_invalid_quotes=0,g_v4_outside_quotes=0;
bool g_v4_quote_failure=false;

bool V4ExportBoundsAllowed()
{
   const long from=InpV4QuoteFromMsc,to=InpV4QuoteToMsc;
   if(from>=to || to>(long)D'2026.12.01'*1000) return false;
   return (to==(long)D'2026.01.01'*1000 && from>=(long)D'2025.11.03'*1000) ||
          (to==(long)D'2026.04.01'*1000 && from>=(long)D'2026.03.02'*1000) ||
          (to==(long)D'2026.06.01'*1000 && from>=(long)D'2026.05.04'*1000) ||
          (to==(long)D'2026.12.01'*1000 && from>=(long)D'2026.11.02'*1000);
}

void V4WriteQuoteBlock()
{
   if(g_v4_quote_failure || g_v4_buffer_used==0) return;
   uint wrote=FileWriteArray(g_v4_quote_file,g_v4_quotes,0,g_v4_buffer_used);
   g_v4_quotes_written+=(long)wrote;
   if(wrote!=(uint)g_v4_buffer_used) g_v4_quote_failure=true;
   g_v4_buffer_used=0;
}

void V4BufferQuote()
{
   if(g_v4_quote_file==INVALID_HANDLE || g_v4_quote_failure) return;
   MqlTick tick={};
   if(!SymbolInfoTick(_Symbol,tick) || !MathIsValidNumber(tick.bid) || !MathIsValidNumber(tick.ask) ||
      tick.bid<=0 || tick.ask<tick.bid || tick.time_msc<=0)
   {
      g_v4_invalid_quotes++;
      return;
   }
   if(tick.time_msc<InpV4QuoteFromMsc || tick.time_msc>=InpV4QuoteToMsc)
   {
      g_v4_outside_quotes++;
      return;
   }
   if(tick.time_msc<g_v4_last_quote)
   {
      g_v4_quote_failure=true;
      return;
   }
   if(g_v4_first_quote==0) g_v4_first_quote=tick.time_msc;
   g_v4_last_quote=tick.time_msc;
   g_v4_quotes[g_v4_buffer_used].time_msc=tick.time_msc;
   g_v4_quotes[g_v4_buffer_used].bid=tick.bid;
   g_v4_quotes[g_v4_buffer_used].ask=tick.ask;
   g_v4_buffer_used++;
   if(g_v4_buffer_used==ArraySize(g_v4_quotes)) V4WriteQuoteBlock();
}

void V4FinishQuotes()
{
   if(g_v4_quote_file==INVALID_HANDLE) return;
   V4WriteQuoteBlock();
   FileFlush(g_v4_quote_file);
   FileClose(g_v4_quote_file);
   g_v4_quote_file=INVALID_HANDLE;
   int manifest=FileOpen("V4Quotes_"+InpV3JournalRun+"_meta.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(manifest==INVALID_HANDLE) return;
   FileWrite(manifest,"symbol","from_msc","to_exclusive_msc","ticks","first_msc","last_msc",
             "invalid_ticks","outside_ticks","point","tick_size","minimum_lot","contract",
             "price_currency","stop_points","status");
   FileWrite(manifest,_Symbol,InpV4QuoteFromMsc,InpV4QuoteToMsc,g_v4_quotes_written,g_v4_first_quote,
             g_v4_last_quote,g_v4_invalid_quotes,g_v4_outside_quotes,_Point,
             SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),
             SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE),SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT),
             SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL),
             g_v4_quote_failure ? "failed" : (g_v4_quotes_written>0 ? "complete" : "empty"));
   FileClose(manifest);
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      InpEntryModel!=ENTRY_V3 || InpV3AllowDemo || !InpV32JournalTrace ||
      InpV32ShadowMask!=((1<<V3_MODEL_COUNT)-1) || InpV32RestrictedMask!=0 ||
      InpV32ValidatedCells!="" || InpV31Fault!=0 || InpV31ResearchCase!=0 ||
      InpV32ResearchCase!=0 || InpV33ExitCase!=0 || InpV3JournalRun=="" ||
      (InpV4ExportQuotes && !V4ExportBoundsAllowed()))
      return INIT_PARAMETERS_INCORRECT;
   int code=FrozenOnInit();
   if(code!=INIT_SUCCEEDED) return code;
   g_v4_init=true;
   g_v4_file=FileOpen("V4Context_"+InpV3JournalRun+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI,';');
   if(g_v4_file==INVALID_HANDLE) return INIT_FAILED;
   if(InpV4ExportQuotes)
   {
      g_v4_quote_file=FileOpen("V4Quotes_"+InpV3JournalRun+".bin",FILE_WRITE|FILE_BIN);
      if(g_v4_quote_file==INVALID_HANDLE) return INIT_FAILED;
   }
   FileWrite(g_v4_file,"symbol","time_msc","bar_msc","session","slot","start_msc","range_end_msc",
             "cutoff_msc","end_msc","opening_high","opening_low","bid","ask","closed_body","native_atr",
             "trend_votes","liquidity_above","liquidity_below","context_ready","point",
             "initial_min_stop_distance");
   return INIT_SUCCEEDED;
}

void OnTick()
{
   if(InpV4ExportQuotes) V4BufferQuote();
   datetime previous=g_bar;
   long scans[2];
   for(int session=0;session<2;session++)
      scans[session]=g_v32_scans[session][0]+g_v32_scans[session][1];
   FrozenOnTick();
   if(g_bar==previous || g_v4_file==INVALID_HANDLE) return;

   MqlTick quote={};
   MqlRates signal_bar[1];
   if(!SymbolInfoTick(_Symbol,quote) || quote.bid<=0 || quote.ask<quote.bid ||
      CopyRates(_Symbol,PERIOD_M5,1,1,signal_bar)!=1) return;
   for(int slot=0;slot<4;slot++)
   {
      Session session=g_sessions[slot];
      if(!session.valid || !session.ready || quote.time<session.w.range_end ||
         quote.time>=EntryDeadline(session)) continue;
      int id=session.id;
      bool fresh=g_v32_scans[id][0]+g_v32_scans[id][1]>scans[id];
      double above=0,below=0;
      if(fresh)
      {
         V3Level levels[];
         V3SessionLevels(slot,levels);
         int types=V3_INTERNAL|V3_EXTERNAL|V3_ORB_LEVEL;
         above=V3Nearest(levels,1,quote.ask,types);
         below=V3Nearest(levels,-1,quote.bid,types);
      }
      FileWrite(g_v4_file,_Symbol,quote.time_msc,(long)g_bar*1000,id==0 ? "A" : "B",slot,
                (long)session.w.start*1000,(long)session.w.range_end*1000,(long)EntryDeadline(session)*1000,
                (long)session.w.end*1000,session.high,session.low,quote.bid,quote.ask,
                signal_bar[0].close-signal_bar[0].open,fresh ? g_v3_context.atr : 0,
                fresh ? g_v3_context.trend : 0,above,below,fresh ? 1 : 0,_Point,MinStopDistance());
   }
   FileFlush(g_v4_file);
}

void OnDeinit(const int reason)
{
   V4FinishQuotes();
   if(g_v4_file!=INVALID_HANDLE) FileClose(g_v4_file);
   if(g_v4_init) FrozenOnDeinit(reason);
}
