// Staged after the frozen engine. No strategy predicate is implemented here.
input bool InpForwardEnabled=false;

int fd_file=INVALID_HANDLE;
bool fd_journal_ok=false,fd_owns_chart=false;
string fd_status="",fd_chart_key="";

// This callback records the independent detector windows in the experimental
// route. It does not alter a signal or bypass the frozen admission checks.
void V42RouteExposure(const V3Model model,const int nominal_session_id,const int direction,
                      const datetime now,const bool scheduled,const bool available,const string reason)
{
   string status=(scheduled ? (available ? "independent_window_eligible" : reason) : "outside_window");
   FDWrite("route_scan",status,(int)model,-1,direction,nominal_session_id,now,0);
}

string FDControl(const string leaf) { return "TRB1Forward\\"+FD_RUN+"\\"+leaf; }

bool FDReserveMargin(const double margin,const ulong setup)
{
   if(margin<=0 || !MathIsValidNumber(margin) || setup==0) return false;
   string target=FDControl("margin_reservation.txt");
   string stage=target+"."+(string)InpMagic+".partial";
   if(FileIsExist(target,FILE_COMMON)) return false;
   string row=FD_RUN+"|"+(string)FD_LOGIN+"|Headway-Demo|"+FD_APPROVAL+"|"+
      DoubleToString(margin,8)+"|"+_Symbol+"|"+(string)InpMagic+"|"+(string)setup+"|"+
      (string)(long)TimeGMT();
   uchar data[],key[],digest[];
   if(StringToCharArray(row,data,0,StringLen(row),CP_UTF8)!=StringLen(row) ||
      CryptEncode(CRYPT_HASH_SHA256,data,key,digest)!=32) return false;
   row+="|";
   for(int i=0;i<32;i++) row+=StringFormat("%02x",digest[i]);
   row+="\r\n";
   int file=FileOpen(stage,FILE_COMMON|FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file==INVALID_HANDLE) return false;
   bool ok=FileWriteString(file,row)==(uint)StringLen(row);
   FileFlush(file);
   FileClose(file);
   // No FILE_REWRITE. A surviving intent remains a hard admission barrier.
   return ok && FileMove(stage,FILE_COMMON,target,FILE_COMMON);
}

void FDClearMarginReserve(const ulong setup)
{
   string target=FDControl("margin_reservation.txt");
   int file=FileOpen(target,FILE_COMMON|FILE_READ|FILE_TXT|FILE_ANSI);
   if(file==INVALID_HANDLE) return;
   string fields[],row=FileReadString(file);
   FileClose(file);
   if(StringSplit(row,'|',fields)!=10 || fields[0]!=FD_RUN || fields[1]!=(string)FD_LOGIN ||
      fields[2]!="Headway-Demo" || fields[3]!=FD_APPROVAL || fields[5]!=_Symbol ||
      fields[6]!=(string)InpMagic || fields[7]!=(string)setup) return;
   string payload=StringSubstr(row,0,StringLen(row)-StringLen(fields[9])-1);
   uchar data[],key[],digest[];
   if(StringToCharArray(payload,data,0,StringLen(payload),CP_UTF8)!=StringLen(payload) ||
      CryptEncode(CRYPT_HASH_SHA256,data,key,digest)!=32) return;
   string expected="";
   for(int i=0;i<32;i++) expected+=StringFormat("%02x",digest[i]);
   if(expected==fields[9]) FileDelete(target,FILE_COMMON);
}

bool FDAccount()
{
   return FD_LOGIN>0 && !MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION) &&
          AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO &&
          AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING &&
          AccountInfoInteger(ACCOUNT_LOGIN)==FD_LOGIN && AccountInfoString(ACCOUNT_SERVER)=="Headway-Demo" &&
          StringCompare(TerminalInfoString(TERMINAL_DATA_PATH),FD_DATA_PATH,false)==0;
}

bool FDCalendarLease(const string symbol,int &expected_minutes)
{
   int file=FileOpen(FDControl("calendar_"+symbol+".txt"),FILE_COMMON|FILE_READ|FILE_TXT|FILE_ANSI);
   if(file==INVALID_HANDLE) return false;
   string fields[],line=FileReadString(file);
   FileClose(file);
   if(StringSplit(line,'|',fields)!=10) return false;
   long now=(long)TimeGMT(),checked=StringToInteger(fields[7]);
   datetime broker=TimeTradeServer();
   if(fields[0]!=FD_RUN || fields[1]!=(string)FD_LOGIN || fields[2]!="Headway-Demo" ||
      fields[3]!=FD_APPROVAL || fields[4]!=FD_CALENDAR_POLICY_SHA256 ||
      fields[5]!=TimeToString(broker,TIME_DATE) || fields[8]!=symbol ||
      StringLen(fields[9])!=64 || checked<=0 || checked>now || now-checked>15 ||
      now<FD_START || now>=FD_END) return false;
   expected_minutes=(int)StringToInteger(fields[6]);
   long observed=(long)broker-(long)now;
   return MathAbs((double)(observed-(long)expected_minutes*60))<=90.0;
}

datetime FDHistoryStart()
{
   return (datetime)(FD_START+(long)TimeTradeServer()-(long)TimeGMT());
}

bool FDSessionContains(const string symbol,const ENUM_DAY_OF_WEEK day,const long second,
                       const bool quote)
{
   for(uint i=0;i<32;i++)
   {
      datetime from=0,to=0;
      bool found=quote ? SymbolInfoSessionQuote(symbol,day,i,from,to) :
                         SymbolInfoSessionTrade(symbol,day,i,from,to);
      if(!found) break;
      long start=(long)from,finish=(long)to;
      if(finish>start && second>=start && second<finish) return true;
   }
   return false;
}

bool FDLiveQuoteAndTradeSession(const string symbol,const datetime broker)
{
   MqlDateTime clock;
   if(!TimeToStruct(broker,clock)) return false;
   long second=clock.hour*3600+clock.min*60+clock.sec;
   ENUM_DAY_OF_WEEK today=(ENUM_DAY_OF_WEEK)clock.day_of_week;
   ENUM_DAY_OF_WEEK yesterday=(ENUM_DAY_OF_WEEK)((clock.day_of_week+6)%7);
   for(int carry=0;carry<=1;carry++)
   {
      ENUM_DAY_OF_WEEK day=carry==0 ? today : yesterday;
      long at=second+(carry==0 ? 0 : 86400);
      bool quote=FDSessionContains(symbol,day,at,true);
      bool trade=FDSessionContains(symbol,day,at,false);
      if(quote && trade) return true;
   }
   return false;
}

bool FDClock()
{
   datetime utc=TimeGMT(),broker=TimeTradeServer();
   if(utc<FD_START || utc>=FD_END || utc<=0 || broker<=0) return false;
   int expected_minutes=0;
   if(!FDCalendarLease(_Symbol,expected_minutes)) return false;
   long observed_seconds=(long)broker-(long)utc;
   if(MathAbs((double)(observed_seconds-(long)expected_minutes*60))>90.0) return false;
   return FDLiveQuoteAndTradeSession(_Symbol,broker);
}

void FDWriteClock()
{
   if(!TerminalInfoInteger(TERMINAL_CONNECTED)) return;
   datetime utc=TimeGMT(),broker=TimeTradeServer();
   MqlTick tick;
   if(utc<=0 || broker<=0 || !SymbolInfoTick(_Symbol,tick) || tick.time<=0) return;
   int file=FileOpen(FDControl("clock_"+_Symbol+".txt"),FILE_COMMON|FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file==INVALID_HANDLE) return;
   FileWriteString(file,FD_RUN+"|"+(string)FD_LOGIN+"|Headway-Demo|"+(string)(long)utc+"|"+
      (string)(long)broker+"|"+TimeToString(broker,TIME_DATE)+"|"+_Symbol+"|"+(string)InpMagic+"|"+
      (string)(long)tick.time+"\n");
   FileFlush(file);
   FileClose(file);
}

bool FDScoped(const string symbol,const ulong magic)
{ return FDExpectedMagic(symbol)>0 && magic==FDExpectedMagic(symbol); }

bool FDOwnedPosition()
{
   return FDScoped(PositionGetString(POSITION_SYMBOL),(ulong)PositionGetInteger(POSITION_MAGIC)) &&
          V3CommentID(PositionGetString(POSITION_COMMENT))>0;
}

bool FDOwnedOrder()
{
   return FDScoped(OrderGetString(ORDER_SYMBOL),(ulong)OrderGetInteger(ORDER_MAGIC)) &&
          V3CommentID(OrderGetString(ORDER_COMMENT))>0;
}

bool FDInventory()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
      if(PositionGetTicket(i)==0 || !FDOwnedPosition() || PositionGetDouble(POSITION_SL)<=0 || PositionGetDouble(POSITION_TP)<=0)
         return false;
   for(int i=OrdersTotal()-1;i>=0;i--)
      if(OrderGetTicket(i)==0 || !FDOwnedOrder() || OrderGetDouble(ORDER_SL)<=0 || OrderGetDouble(ORDER_TP)<=0)
         return false;
   return true;
}

bool FDLease()
{
   if(FileIsExist(FDControl("STOP"),FILE_COMMON)) return false;
   int file=FileOpen(FDControl("lease.txt"),FILE_COMMON|FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(file==INVALID_HANDLE) return false;
   string items[],first=FileReadString(file);
   FileClose(file);
   if(StringSplit(first,'|',items)!=5) return false;
   long now=(long)TimeGMT(),beat=StringToInteger(items[4]);
   return items[0]==FD_RUN && items[1]==(string)FD_LOGIN && items[2]=="Headway-Demo" &&
          items[3]==FD_APPROVAL && beat>0 && beat<=now && now-beat<=15;
}

bool FDWrite(const string kind,const string status,const int model=-1,const int regime=-1,
             const int side=0,const int session=-1,const datetime origin=0,const ulong position=0)
{
   if(!fd_journal_ok || fd_file==INVALID_HANDLE) return false;
   uint result=FileWrite(fd_file,(long)TimeGMT(),kind,status,_Symbol,(string)InpMagic,
               model>=0 ? V3_MODEL_NAMES[model] : "",regime>=0 ? V3_REGIME_NAMES[regime] : "",side,
               session,(long)origin,(string)position,AccountInfoDouble(ACCOUNT_BALANCE),AccountInfoDouble(ACCOUNT_EQUITY));
   FileFlush(fd_file);
   if(result==0) fd_journal_ok=false;
   return result>0;
}

string FDEntryGate()
{
   if(!FDAccount() || !InpForwardEnabled) return "forward_disarmed_or_account";
   if(!FDClock()) return "forward_outside_window";
   if(!TerminalInfoInteger(TERMINAL_CONNECTED) || !FDLease()) return "forward_stop_or_stale_lease";
   if(!FDClock()) return "forward_calendar_or_symbol_session_unverified";
   if(!fd_journal_ok || !V3JournalOpen()) return "forward_telemetry_unavailable";
   if(!FDInventory()) return "forward_foreign_or_unprotected_exposure";
   return "";
}

bool FDInit()
{
   if(!FDAccount() || !FDSettings() || _Period!=PERIOD_M5 || !TerminalInfoInteger(TERMINAL_CONNECTED))
      return false;
   // Causal warm-up uses only completed history. A nonzero older shift is
   // required; the frozen signal path reads closed bars and no future data.
   int lookback=MathMax(V32FrameBars()+InpV32ATRPeriod+5,InpVolatilityFilter ? InpVolatilityDays+InpATRPeriod+4 : 0);
   if(Bars(_Symbol,PERIOD_D1)<=lookback+1 || iTime(_Symbol,PERIOD_D1,lookback)<=0 ||
      (InpEMAFilter && (Bars(_Symbol,InpTrendTF)<=InpEMAPeriod+3 ||
                       iTime(_Symbol,InpTrendTF,InpEMAPeriod+2)<=0))) return false;
   fd_chart_key="TRB1.Forward."+(string)InpMagic;
   if(!GlobalVariableTemp(fd_chart_key) && !GlobalVariableCheck(fd_chart_key)) return false;
   if(!GlobalVariableSetOnCondition(fd_chart_key,1,0)) return false;
   fd_owns_chart=true;
   string name="TRB1Forward_"+FD_RUN+"_"+_Symbol+".csv";
   fd_file=FileOpen(name,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,';');
   if(fd_file==INVALID_HANDLE) return false;
   if(FileSize(fd_file)==0 && FileWrite(fd_file,"utc_epoch","kind","status","symbol","magic","strategy","regime",
          "side","session_slot","origin_broker_epoch","position_id","balance","equity")==0) return false;
   fd_journal_ok=FileSeek(fd_file,0,SEEK_END);
   if(!FDWrite("health","chart_initialized")) return false;
   return EventSetTimer(3);
}

void FDRelease()
{
   EventKillTimer();
   if(fd_file!=INVALID_HANDLE) FileClose(fd_file);
   fd_file=INVALID_HANDLE;
   if(fd_owns_chart) GlobalVariableSetOnCondition(fd_chart_key,0,1);
   fd_owns_chart=false;
}

void OnTimer()
{
   if(!FDAccount() || !fd_owns_chart) return;
   FDWriteClock();
   string gate=FDEntryGate();
   if(gate!=fd_status) { FDWrite("health",gate=="" ? "entry_enabled" : gate); fd_status=gate; }
   static long minute=0;
   long current=(long)TimeGMT()/60;
   if(_Symbol=="EURUSD" && FDClock() && TerminalInfoInteger(TERMINAL_CONNECTED) && current>minute)
   { FDWrite("equity","snapshot"); minute=current; }
   // Stop new risk without disabling management of existing protected positions.
   if(gate=="" || !TerminalInfoInteger(TERMINAL_CONNECTED) || !V3TryLock()) return;
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong ticket=OrderGetTicket(i);
      if(ticket==0 || OrderGetString(ORDER_SYMBOL)!=_Symbol || !FDOwnedOrder() ||
         (ulong)OrderGetInteger(ORDER_MAGIC)!=InpMagic) continue;
      if(!g_trade.OrderDelete(ticket) || !TradeDone()) FDWrite("error","owned_pending_stop_cancel_unconfirmed");
   }
   V3Unlock();
}
