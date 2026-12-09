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

bool FDAccount()
{
   return FD_LOGIN>0 && !MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION) &&
          AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO &&
          AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING &&
          AccountInfoInteger(ACCOUNT_LOGIN)==FD_LOGIN && AccountInfoString(ACCOUNT_SERVER)=="Headway-Demo" &&
          StringCompare(TerminalInfoString(TERMINAL_DATA_PATH),FD_DATA_PATH,false)==0;
}

bool FDClock()
{
   datetime utc=TimeGMT(),broker=TimeTradeServer();
   string broker_date=TimeToString(broker,TIME_DATE);
   string marker=","+broker_date+":";
   int offset_at=StringFind(FD_OFFSETS,marker);
   if(offset_at<0) return false;
   int offset_start=offset_at+StringLen(marker);
   int offset_end=StringFind(FD_OFFSETS,",",offset_start);
   if(offset_end<0) return false;
   int expected_minutes=(int)StringToInteger(StringSubstr(FD_OFFSETS,offset_start,offset_end-offset_start));
   long observed_seconds=(long)broker-(long)utc;
   if(MathAbs((double)(observed_seconds-(long)expected_minutes*60))>90.0) return false;
   return utc>=FD_START && utc<FD_END &&
          StringFind(FD_DATES,","+broker_date+",")>=0;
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
   if(!fd_journal_ok || !V3JournalOpen()) return "forward_telemetry_unavailable";
   if(!FDInventory()) return "forward_foreign_or_unprotected_exposure";
   return "";
}

bool FDInit()
{
   if(!FDAccount() || !FDClock() || !FDSettings() || _Period!=PERIOD_M5 || !TerminalInfoInteger(TERMINAL_CONNECTED))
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
