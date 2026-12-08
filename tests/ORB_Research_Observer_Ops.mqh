#ifndef TRB1_RESEARCH_OBSERVER_OPS
#define TRB1_RESEARCH_OBSERVER_OPS

input int InpResearchSegmentMiB=256;
input int InpResearchSpoolMiB=2048;
input int InpResearchMinimumFreeMiB=1024;
input int InpResearchHeartbeatSeconds=30;

const ulong RR_MIB=1048576;
const ulong RR_RESERVE=65536;
int rr_health=INVALID_HANDLE,rr_formation=INVALID_HANDLE,rr_coverage=INVALID_HANDLE;
ulong rr_spool=0,rr_open_spool=0;
long rr_sequence=0,rr_free=0;
string rr_stop="";

ulong RRSize(const int handle)
{
   return handle==INVALID_HANDLE ? 0 : FileTell(handle);
}

ulong RRWritten()
{
   return RRSize(journal)+RRSize(exposure)+RRSize(v42_tape_file)+RRSize(rr_health)+
          RRSize(rr_formation)+RRSize(rr_coverage);
}

ulong RRSegment()
{
   return RRWritten()+(ulong)quote_count*24;
}

void RRMeasureDisk()
{
   rr_free=TerminalInfoInteger(TERMINAL_DISK_SPACE);
   string name="";
   long search=FileFindFirst("TRB1_V42_*",name);
   rr_spool=0;
   if(search!=INVALID_HANDLE)
   {
      do
      {
         long size=FileGetInteger(name,FILE_SIZE);
         if(size>0) rr_spool+=(ulong)size;
      }
      while(FileFindNext(search,name));
      FileFindClose(search);
   }
   rr_open_spool=RRWritten();
}

ulong RRSpoolNow()
{
   ulong written=RRWritten();
   return rr_spool+(written>rr_open_spool ? written-rr_open_spool : 0)+(ulong)quote_count*24;
}

void RRHealth(const string state)
{
   if(rr_health==INVALID_HANDLE) return;
   uint wrote=FileWrite(rr_health,state,++rr_sequence,(long)TimeGMT(),last_quote,RRSegment(),RRSpoolNow(),rr_free);
   if(wrote==0) record_failed=true;
   FileFlush(rr_health);
}

bool RRAllow(const ulong upcoming)
{
   if(rr_stop!="" || record_failed) return false;
   if(rr_free<InpResearchMinimumFreeMiB) rr_stop="insufficient_free_disk";
   else if(RRSegment()+upcoming+RR_RESERVE>(ulong)InpResearchSegmentMiB*RR_MIB)
      rr_stop="segment_limit";
   else if(RRSpoolNow()+upcoming+RR_RESERVE>(ulong)InpResearchSpoolMiB*RR_MIB)
      rr_stop="spool_limit";
   if(rr_stop=="") return true;
   RRHealth(rr_stop);
   ExpertRemove();
   return false;
}

bool RRInit()
{
   if(InpResearchSegmentMiB<1 || InpResearchSpoolMiB<InpResearchSegmentMiB ||
      InpResearchMinimumFreeMiB<0 || InpResearchHeartbeatSeconds<5 || InpResearchHeartbeatSeconds>300)
      return false;
   RRMeasureDisk();
   if(!RRAllow(8192)) return false;
   if(FileIsExist(run_prefix+"formations.csv") || FileIsExist(run_prefix+"scan_coverage.csv") ||
      FileIsExist(run_prefix+"health.csv")) return false;
   rr_formation=FileOpen(run_prefix+"formations.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   rr_coverage=FileOpen(run_prefix+"scan_coverage.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   rr_health=FileOpen(run_prefix+"health.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(rr_formation==INVALID_HANDLE || rr_coverage==INVALID_HANDLE || rr_health==INVALID_HANDLE) return false;
   if(FileWrite(rr_formation,"symbol","arm","strategy","direction","session","origin","decision_msc","stage",
                "native_setup","reference","structural_stop")==0 ||
      FileWrite(rr_coverage,"decision","bar","symbol","strategy","nominal_session","direction",
                "scheduled","available","reason")==0 ||
      FileWrite(rr_health,"state","sequence","wall_time","quote_msc","segment_bytes","spool_bytes","free_mib")==0)
      return false;
   RRHealth("started");
   return !record_failed && EventSetTimer(InpResearchHeartbeatSeconds);
}

void OnTimer()
{
   if(record_failed || rr_stop!="") return;
   V42FlushTape();
   FileFlush(journal);
   FileFlush(exposure);
   RRFlushSidecars();
   RRMeasureDisk();
   if(!RRAllow(512)) return;
   RRHealth(TerminalInfoInteger(TERMINAL_CONNECTED) ? "collecting" : "disconnected");
}

void RRCoverage(const datetime now,const datetime closed_open,const bool market)
{
   for(int slot=0;slot<4;slot++)
   {
      Session session=g_sessions[slot];
      if(!V42MarketScheduled(session,now)) continue;
      bool opening=V42OpeningAvailable(session,now,closed_open);
      datetime london=V3LondonOpen(now);
      for(int model=0;model<V3_MODEL_COUNT;model++)
      {
         V3Model strategy=(V3Model)model;
         if(V42IndependentModel(strategy)) continue;
         if(strategy==V3_JUDAS && (london<=0 || now<london || now>=london+7200)) continue;
         string reason=(!opening ? "opening_range_unavailable" : (!market ? "market_context_unavailable" : ""));
         for(int side=-1;side<=1;side+=2)
         {
            if(!RRAllow(512)) return;
            if(FileWrite(rr_coverage,(long)now,(long)open_bar,_Symbol,V3_MODEL_NAMES[model],
                         session.id,side,true,opening && market,reason)==0) record_failed=true;
         }
      }
   }
}

void RRFormation(const int model,const int slot,const int side,const datetime origin,const datetime now,
                 const double reference,const double invalidation)
{
   if(rr_formation==INVALID_HANDLE || !RRAllow(768)) return;
   V3Model strategy=(V3Model)model;
   if(InpV42IndependentRouting && (rr_independent_pass!=V42IndependentModel(strategy))) return;
   const string stage=rr_independent_pass ? "before_independent_session_filter" : "before_native_emission";
   if(FileWrite(rr_formation,_Symbol,InpV42IndependentRouting ? "independent" : "original",V3_MODEL_NAMES[model],side,
                g_sessions[slot].id,(long)origin,(long)now*1000,stage,(string)V3SignalID(origin,strategy,side),
                reference,invalidation)==0) record_failed=true;
}

void RRFlushSidecars()
{
   if(rr_formation!=INVALID_HANDLE) FileFlush(rr_formation);
   if(rr_coverage!=INVALID_HANDLE) FileFlush(rr_coverage);
}

void RRClose()
{
   EventKillTimer();
   if(rr_health!=INVALID_HANDLE)
   {
      RRMeasureDisk();
      RRHealth(record_failed ? "write_failed" : (rr_stop=="" ? "closed" : "closed_after_"+rr_stop));
      FileClose(rr_health);
   }
   if(rr_formation!=INVALID_HANDLE) FileClose(rr_formation);
   if(rr_coverage!=INVALID_HANDLE) FileClose(rr_coverage);
}

#endif
