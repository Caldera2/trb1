#property strict
// Reads the frozen V3.1 cancel cases and historical Bid/Ask from the demo data terminal.
input string InpAuditInput="TRB1_V31_Frozen_Cancels.csv";
input string InpAuditOutput="TRB1_V32_Frozen_Cancel_Audit.csv";

void Audit(const int out,const string symbol,const string strategy,const string ticket,const int side,
           const datetime canceled,const datetime expiry,const double entry,const double stop)
{
   MqlTick quotes[];
   int count=SymbolSelect(symbol,true) ?
             CopyTicksRange(symbol,quotes,COPY_TICKS_INFO,(ulong)(canceled-5)*1000,(ulong)(canceled+1800)*1000) : -1;
   double risk=MathAbs(entry-stop);
   double peak_cancel_r=0,post_mfe=0,post_mae=0;
   int second_quotes=0,post_quotes=0;
   long recovery_ms=-1;
   bool touched=false;
   for(int i=0;i<count && risk>0;i++)
   {
      MqlTick quote=quotes[i];
      if(quote.bid<=0 || quote.ask<quote.bid || quote.time<canceled) continue;
      double spread=(quote.ask-quote.bid)/risk;
      if(quote.time==canceled)
      {
         second_quotes++;
         peak_cancel_r=MathMax(peak_cancel_r,spread);
      }
      if(spread<=0.20 && recovery_ms<0) recovery_ms=quote.time_msc-(long)canceled*1000;
      double hypothetical_entry=side>0 ? quote.ask : quote.bid;
      if(quote.time>canceled && quote.time<expiry && side*(hypothetical_entry-entry)<=0) touched=true;
      if(quote.time<=canceled) continue;
      double executable_exit=side>0 ? quote.bid : quote.ask;
      double r=side*(executable_exit-entry)/risk;
      post_mfe=MathMax(post_mfe,r);
      post_mae=MathMin(post_mae,r);
      post_quotes++;
   }
   FileWrite(out,symbol,strategy,ticket,side,TimeToString(canceled,TIME_DATE|TIME_SECONDS),
             TimeToString(expiry,TIME_DATE|TIME_SECONDS),entry,stop,count,second_quotes,
             second_quotes>0 ? DoubleToString(peak_cancel_r,6) : "",
             post_quotes,recovery_ms>=0 ? IntegerToString(recovery_ms) : "",
             post_quotes>0 ? (touched ? "yes" : "no") : "",
             post_quotes>0 ? DoubleToString(post_mfe,6) : "",
             post_quotes>0 ? DoubleToString(post_mae,6) : "");
}
void OnStart()
{
   int in=FileOpen(InpAuditInput,FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(in==INVALID_HANDLE) { Print("TRB1_V32_CANCEL_AUDIT input unavailable"); return; }
   int out=FileOpen(InpAuditOutput,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(out==INVALID_HANDLE) { FileClose(in); return; }
   FileWrite(out,"symbol","strategy","order","side","canceled","expiry","entry","stop","ticks_in_request",
             "cancel_second_quotes","peak_cancel_second_spread_r","post_quotes","first_recovery_ms",
             "touched_limit_before_expiry","mfe_r","mae_r");
   for(int i=0;i<8;i++) FileReadString(in);
   int rows=0;
   while(!FileIsEnding(in))
   {
      string symbol=FileReadString(in);
      if(symbol=="") break;
      string strategy=FileReadString(in),order=FileReadString(in);
      int side=(int)StringToInteger(FileReadString(in));
      datetime canceled=StringToTime(FileReadString(in)),expiry=StringToTime(FileReadString(in));
      double entry=StringToDouble(FileReadString(in)),stop=StringToDouble(FileReadString(in));
      Audit(out,symbol,strategy,order,side,canceled,expiry,entry,stop);
      rows++;
      FileFlush(out);
   }
   FileClose(in); FileClose(out);
   PrintFormat("TRB1_V32_CANCEL_AUDIT rows=%d",rows);
}
