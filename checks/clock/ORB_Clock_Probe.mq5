#property strict
#property version "1.00"
#include <ORB_Common.mqh>
void OnStart()
{
   int f=FileOpen("ORB_Clock_Probe.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(f==INVALID_HANDLE) { Print("CLOCK_PROBE_FILE_FAILED"); return; }
   FileWrite(f,"date","zone","window_ok","server_start","server_range_end","server_cutoff","server_exit",
             "UTC_start","UTC_range_end","UTC_cutoff","UTC_exit","London_start","NY_start","broker_offset_minutes");
   string dates[]={"2025.03.07","2025.03.10","2025.03.28","2025.03.31","2025.10.24","2025.10.27","2025.10.31","2025.11.03",
                   "2026.10.23","2026.10.25","2026.10.26","2026.11.01","2026.11.02"};
   int checks=0;
   for(int i=0;i<ArraySize(dates);i++) for(int z=0;z<3;z++)
   {
      ORB_ZONE zone=(z==0 ? ORB_SERVER : z==1 ? ORB_LONDON : ORB_NEW_YORK);
      ORB_Window w; datetime day=StringToTime(dates[i]);
      bool ok=ORB_MakeWindow(day,zone,120,ORB_DST_EU,z==2 ? 570 : 480,z==2 ? 960 : 1020,720,30,-1,w);
      if(ok) checks++;
      FileWrite(f,dates[i],EnumToString(zone),ok?"true":"false",TimeToString(w.start,TIME_DATE|TIME_MINUTES),
         TimeToString(w.range_end,TIME_DATE|TIME_MINUTES),TimeToString(w.cutoff,TIME_DATE|TIME_MINUTES),TimeToString(w.exit_time,TIME_DATE|TIME_MINUTES),
         TimeToString(ORB_FromServer(w.start,120,ORB_DST_EU),TIME_DATE|TIME_MINUTES),TimeToString(ORB_FromServer(w.range_end,120,ORB_DST_EU),TIME_DATE|TIME_MINUTES),
         TimeToString(ORB_FromServer(w.cutoff,120,ORB_DST_EU),TIME_DATE|TIME_MINUTES),TimeToString(ORB_FromServer(w.exit_time,120,ORB_DST_EU),TIME_DATE|TIME_MINUTES),
         TimeToString(ORB_LocalNow(w.start,ORB_LONDON,120,ORB_DST_EU),TIME_DATE|TIME_MINUTES),TimeToString(ORB_LocalNow(w.start,ORB_NEW_YORK,120,ORB_DST_EU),TIME_DATE|TIME_MINUTES),
         ORB_BrokerOffset(ORB_FromServer(w.start,120,ORB_DST_EU),120,ORB_DST_EU));
   }
   FileClose(f);
   PrintFormat("CLOCK_PROBE_RESULT windows=%d expected=39",checks);
}
