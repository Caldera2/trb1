#property strict
#property version "1.00"
#property description "Read-only account equity snapshots every 60 seconds; no execution operations."

// Independent utility. No includes, parameters, chart changes or account-state writes.
const string CSV_HEADER="utc_time,broker_time,balance,equity,margin,open_positions,running_peak,drawdown_pct,account,server,currency,connected,last_quote_broker";
int g_file=INVALID_HANDLE;
string g_filename="",g_server="",g_currency="";
long g_account=0,g_last_minute=-1;
double g_peak=0;
bool g_ready=false,g_waiting=false,g_stopped=false;

string Stamp(const datetime value)
{
   return TimeToString(value,TIME_DATE|TIME_SECONDS);
}

void CloseOutput()
{
   if(g_file!=INVALID_HANDLE)
   {
      FileFlush(g_file);
      FileClose(g_file);
      g_file=INVALID_HANDLE;
   }
}

bool Error(const string message)
{
   Print("EQUITY_LOGGER ERROR ",message," last_error=",GetLastError());
   return false;
}

bool PlainField(const string value)
{
   return StringLen(value)>0 && StringFind(value,",")<0 && StringFind(value,"\r")<0 &&
          StringFind(value,"\n")<0 && StringFind(value,"\"")<0;
}

bool Number(const string value,double &result)
{
   int digits=0,dots=0;
   for(int i=0;i<StringLen(value);i++)
   {
      ushort ch=StringGetCharacter(value,i);
      if(ch>='0' && ch<='9') digits++;
      else if(ch=='.' && dots==0) dots++;
      else if(ch=='-' && i==0) {}
      else return false;
   }
   result=StringToDouble(value);
   return digits>0 && MathIsValidNumber(result);
}

bool MonthlyName(const string name)
{
   if(StringLen(name)!=22 || StringSubstr(name,0,11)!="equity_log_" ||
      StringSubstr(name,15,1)!="-" || StringSubstr(name,18)!=".csv") return false;
   for(int i=11;i<18;i++)
   {
      if(i==15) continue;
      ushort ch=StringGetCharacter(name,i);
      if(ch<'0' || ch>'9') return false;
   }
   int month=(int)StringToInteger(StringSubstr(name,16,2));
   return month>=1 && month<=12;
}

bool RecoverFile(const int handle,const string name,const datetime now)
{
   if(!FileSeek(handle,0,SEEK_SET)) return Error("cannot seek "+name);
   if(FileReadString(handle)!=CSV_HEADER) return Error("unexpected CSV header "+name);
   while(!FileIsEnding(handle))
   {
      string line=FileReadString(handle);
      string cells[];
      if(StringSplit(line,',',cells)!=13) return Error("incomplete/malformed row; preserve file and review "+name);
      double balance=0,equity=0,margin=0,positions=0,peak=0,drawdown=0;
      if(!Number(cells[2],balance) || !Number(cells[3],equity) || !Number(cells[4],margin) ||
         !Number(cells[5],positions) || !Number(cells[6],peak) || !Number(cells[7],drawdown) ||
         peak<=0 || peak+1e-8<equity || margin<0 || positions<0 || positions!=MathFloor(positions) ||
         drawdown<0 || MathAbs(drawdown-100.0*(peak-equity)/peak)>1e-6)
         return Error("invalid sample values; preserve file and review "+name);
      datetime utc=StringToTime(cells[0]);
      if(utc<=0 || Stamp(utc)!=cells[0]) return Error("invalid UTC timestamp "+name);
      if(cells[8]!=(string)g_account || cells[9]!=g_server || cells[10]!=g_currency) continue;
      if(utc>now+120) return Error("clock precedes saved samples; review PC UTC clock "+name);
      g_peak=MathMax(g_peak,MathMax(peak,equity));
      long saved_minute=(long)utc/60;
      if(saved_minute>g_last_minute) g_last_minute=saved_minute;
   }
   return true;
}

bool RecoverPeak(const datetime now)
{
   string name;
   long finder=FileFindFirst("equity_log_*.csv",name);
   if(finder==INVALID_HANDLE) return Error("cannot enumerate monthly files (current file already exists)");
   bool ok=true;
   do
   {
      if(!MonthlyName(name)) continue;
      int handle=g_file;
      if(name!=g_filename)
         handle=FileOpen(name,FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE,0,CP_UTF8);
      if(handle==INVALID_HANDLE) { ok=Error("cannot read "+name); break; }
      ok=RecoverFile(handle,name,now);
      if(name!=g_filename) FileClose(handle);
      if(!ok) break;
   }
   while(FileFindNext(finder,name));
   FileFindClose(finder);
   return ok;
}

bool OpenMonth(const datetime utc)
{
   MqlDateTime clock={};
   if(!TimeToStruct(utc,clock)) return Error("cannot decode UTC date");
   string name=StringFormat("equity_log_%04d-%02d.csv",clock.year,clock.mon);
   if(name==g_filename && g_file!=INVALID_HANDLE) return true;
   CloseOutput();
   g_filename=name;
   ResetLastError();
   // Read+write preserves existing data. No shared-write flag: one writer per terminal.
   g_file=FileOpen(name,FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ,0,CP_UTF8);
   if(g_file==INVALID_HANDLE) return Error("cannot open output; check permissions or duplicate logger "+name);
   if(FileSize(g_file)==0)
   {
      if(FileWriteString(g_file,CSV_HEADER+"\r\n")!=(uint)(StringLen(CSV_HEADER)+2))
         return Error("cannot write complete CSV header "+name);
      ResetLastError();
      FileFlush(g_file);
      if(GetLastError()!=0) return Error("cannot flush CSV header "+name);
   }
   if(!RecoverPeak(utc)) return false;
   if(!FileSeek(g_file,0,SEEK_END)) return Error("cannot seek output end "+name);
   Print("EQUITY_LOGGER file=",name," restored_peak=",DoubleToString(g_peak,8),
         " last_UTC_minute=",g_last_minute);
   return true;
}

bool Sample()
{
   if(AccountInfoInteger(ACCOUNT_LOGIN)!=g_account || AccountInfoString(ACCOUNT_SERVER)!=g_server ||
      AccountInfoString(ACCOUNT_CURRENCY)!=g_currency) return Error("account identity changed; reload utility");
   datetime utc=TimeGMT(),broker=TimeTradeServer();
   if(utc<=0 || broker<=0) return Error("UTC/broker clock unavailable");
   long minute=(long)utc/60;
   if(minute<g_last_minute) return Error("UTC clock moved backwards; review saved time before restart");
   if(!OpenMonth(utc)) return false;
   if(minute<g_last_minute) return Error("UTC clock precedes recovered samples; review before restart");
   if(minute==g_last_minute) return true; // Restart within a recorded minute does not duplicate it.
   double balance=AccountInfoDouble(ACCOUNT_BALANCE),equity=AccountInfoDouble(ACCOUNT_EQUITY);
   double margin=AccountInfoDouble(ACCOUNT_MARGIN);
   if(!MathIsValidNumber(balance) || !MathIsValidNumber(equity) || !MathIsValidNumber(margin) || margin<0)
      return Error("account values unavailable/invalid");
   double peak=MathMax(g_peak,equity);
   if(peak<=0) return Error("cannot establish positive initial equity peak");
   double drawdown=100.0*(peak-equity)/peak;
   string line=Stamp(utc)+","+Stamp(broker)+","+DoubleToString(balance,8)+","+
               DoubleToString(equity,8)+","+DoubleToString(margin,8)+","+(string)PositionsTotal()+","+
               DoubleToString(peak,8)+","+DoubleToString(drawdown,8)+","+(string)g_account+","+
               g_server+","+g_currency+","+(TerminalInfoInteger(TERMINAL_CONNECTED)!=0 ? "1" : "0")+","+
               Stamp(TimeCurrent())+"\r\n";
   uchar encoded[];
   int byte_count=StringToCharArray(line,encoded,0,WHOLE_ARRAY,CP_UTF8);
   if(byte_count<=1) return Error("cannot encode sample");
   ResetLastError();
   uint written=FileWriteString(g_file,line);
   int error=GetLastError();
   if(written!=(uint)(byte_count-1) || error!=0) return Error("sample write failed; preserve file and review");
   ResetLastError();
   FileFlush(g_file);
   if(GetLastError()!=0) return Error("sample flush failed; preserve file and review");
   g_peak=peak;
   g_last_minute=minute;
   return true;
}

// Delay only an unavailable identity. Invalid identity and file/sample errors
// still stop the logger so existing files and account history are preserved.
int StartWhenIdentityReady()
{
   long account=AccountInfoInteger(ACCOUNT_LOGIN);
   string server=AccountInfoString(ACCOUNT_SERVER),currency=AccountInfoString(ACCOUNT_CURRENCY);
   if(account<=0 || StringLen(server)==0 || StringLen(currency)==0)
   {
      if(!g_waiting) Print("EQUITY_LOGGER waiting for account identity; will retry on timer");
      g_waiting=true;
      return 0;
   }
   if(!PlainField(server) || !PlainField(currency))
   { Error("account identity contains CSV delimiters"); return -1; }
   g_account=account; g_server=server; g_currency=currency;
   Print("EQUITY_LOGGER init account=",g_account," server=",g_server," currency=",g_currency,
         " UTC=",Stamp(TimeGMT())," broker=",Stamp(TimeTradeServer())," interval_seconds=60");
   if(!Sample()) { CloseOutput(); return -1; }
   g_waiting=false; g_ready=true;
   Print("EQUITY_LOGGER ready path=",TerminalInfoString(TERMINAL_DATA_PATH),"\\MQL5\\Files\\",g_filename,
         " peak=",DoubleToString(g_peak,8)," monitoring_only=true");
   return 1;
}

int OnInit()
{
   // TimeGMT is simulated server time in the tester; do not present it as live UTC.
   if(MQLInfoInteger(MQL_TESTER)!=0) { Error("live account logger; tester UTC is simulated"); return INIT_FAILED; }
   ResetLastError();
   if(!EventSetTimer(60)) { Error("cannot start 60-second timer"); return INIT_FAILED; }
   if(StartWhenIdentityReady()<0) { EventKillTimer(); CloseOutput(); return INIT_FAILED; }
   return INIT_SUCCEEDED;
}

void OnTimer()
{
   if(g_stopped) return;
   if(!g_ready)
   {
      if(StartWhenIdentityReady()<0)
      {
         g_stopped=true; EventKillTimer(); CloseOutput();
         Print("EQUITY_LOGGER startup stopped after error; investigate and reload");
      }
      return;
   }
   if(!Sample())
   {
      g_ready=false; g_stopped=true;
      EventKillTimer();
      CloseOutput();
      Print("EQUITY_LOGGER sampling stopped after error; account/other programs unchanged; investigate and reload");
   }
}

void OnDeinit(const int reason)
{
   EventKillTimer();
   CloseOutput();
   g_ready=false;
   Print("EQUITY_LOGGER deinit reason=",reason," UTC=",Stamp(TimeGMT()),
         " final_recorded_peak=",DoubleToString(g_peak,8));
}
