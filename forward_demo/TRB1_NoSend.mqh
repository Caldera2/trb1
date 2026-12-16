// This file is staged only for a hard-disarmed nosend-* diagnostic plan.
int OnInit()
{
   if(FD_EXECUTION_AUTHORIZED || InpForwardEnabled || InpV3AllowDemo ||
      TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || StringFind(FD_RUN,"nosend-")!=0 ||
      !FDInit()) return INIT_FAILED;
// IDENTITY
   g_v3_file="TRB1_"+Key("")+"v33_"+FD_RUN+".csv";
   if(!V3JournalOpen()) return INIT_FAILED;
   int file=FileOpen(FDControl("sessions_"+_Symbol+".txt"),FILE_COMMON|FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(file==INVALID_HANDLE) return INIT_FAILED;
   for(int mode=0;mode<2;mode++)
      for(int d=0;d<7;d++)
         for(uint index=0;index<32;index++)
         {
            datetime from=0,to=0;
            bool found=(mode==0 ? SymbolInfoSessionQuote(_Symbol,(ENUM_DAY_OF_WEEK)d,index,from,to) :
                                  SymbolInfoSessionTrade(_Symbol,(ENUM_DAY_OF_WEEK)d,index,from,to));
            if(!found) break;
            FileWriteString(file,StringFormat("%d|%d|%d|%d|%d\n",mode,d,index,(int)from,(int)to));
         }
   FileClose(file);
   if(_Symbol=="EURUSD" && !FileIsExist(FDControl("STOP"),FILE_COMMON))
   {
      // Synthetic reservation only. No trade API or trade intent is invoked.
      bool saved=FDReserveMargin(1.07,314159);
      bool duplicate=FDReserveMargin(1.08,314160);
      if(!saved || duplicate) return INIT_FAILED;
      FDWrite("health","reservation_exclusive");
   }
   return INIT_SUCCEEDED;
}

void OnTimer()
{
   if(!FDAccount() || !fd_owns_chart || TerminalInfoInteger(TERMINAL_TRADE_ALLOWED)) return;
   FDWriteClock();
   int minutes=0;
   string status=FileIsExist(FDControl("STOP"),FILE_COMMON) ? "stopped" :
      (FDLease() && FDCalendarLease(_Symbol,minutes) ? "paired_read_only" : "no_valid_pair");
   if(status!=fd_status)
   {
      FDWrite("health",status);
      fd_status=status;
   }
   if(_Symbol=="EURUSD" && FileIsExist(FDControl("release_sample"),FILE_COMMON))
      FDClearMarginReserve(314159);
   static long previous=0;
   if((long)TimeGMT()-previous>=30)
   {
      FDWrite("equity","read_only");
      previous=(long)TimeGMT();
   }
}

void OnDeinit(const int reason)
{
   FDRelease();
   if(g_v3_journal!=INVALID_HANDLE) FileClose(g_v3_journal);
}
