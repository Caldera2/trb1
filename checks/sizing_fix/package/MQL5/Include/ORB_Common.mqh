#ifndef ORB_COMMON_MQH
#define ORB_COMMON_MQH

// All datetime values are wall-clock values in the stated zone. No PC clock
// or TimeGMT() inference is used: tester and live use identical rules.
enum ORB_ZONE { ORB_SERVER=0, ORB_UTC=1, ORB_LONDON=2, ORB_NEW_YORK=3 };
enum ORB_DST { ORB_DST_NONE=0, ORB_DST_EU=1, ORB_DST_US=2 };

datetime ORB_Midnight(const datetime t)
{
   MqlDateTime d; TimeToStruct(t,d); d.hour=0; d.min=0; d.sec=0;
   return StructToTime(d);
}

datetime ORB_Date(const int year,const int month,const int day,const int hour=0)
{
   MqlDateTime d={}; d.year=year; d.mon=month; d.day=day; d.hour=hour;
   return StructToTime(d);
}

int ORB_Sunday(const int year,const int month,const int occurrence)
{
   MqlDateTime d; TimeToStruct(ORB_Date(year,month,1),d);
   return 1+(7-d.day_of_week)%7+7*(occurrence-1);
}

int ORB_LastSunday(const int year,const int month)
{
   datetime next=(month==12 ? ORB_Date(year+1,1,1) : ORB_Date(year,month+1,1));
   MqlDateTime d; TimeToStruct(next-86400,d);
   return d.day-d.day_of_week;
}

bool ORB_IsDST(const datetime utc,const ORB_DST rule)
{
   MqlDateTime d; TimeToStruct(utc,d);
   if(rule==ORB_DST_EU)
      return utc>=ORB_Date(d.year,3,ORB_LastSunday(d.year,3),1) &&
             utc< ORB_Date(d.year,10,ORB_LastSunday(d.year,10),1);
   if(rule==ORB_DST_US)
   {
      // Current US rules, effective 2007. Earlier years are rejected by EA.
      return utc>=ORB_Date(d.year,3,ORB_Sunday(d.year,3,2),7) &&
             utc< ORB_Date(d.year,11,ORB_Sunday(d.year,11,1),6);
   }
   return false;
}

int ORB_BrokerOffset(const datetime utc,const int standard_minutes,const ORB_DST rule)
{ return standard_minutes+(ORB_IsDST(utc,rule) ? 60 : 0); }

datetime ORB_ToServer(const datetime utc,const int standard_minutes,const ORB_DST rule)
{ return utc+ORB_BrokerOffset(utc,standard_minutes,rule)*60; }

datetime ORB_FromServer(const datetime server,const int standard_minutes,const ORB_DST rule)
{
   datetime utc=server-standard_minutes*60;
   for(int i=0;i<4;i++) utc=server-ORB_BrokerOffset(utc,standard_minutes,rule)*60;
   return utc;
}

int ORB_ZoneOffset(const datetime utc,const ORB_ZONE zone)
{
   if(zone==ORB_LONDON) return ORB_IsDST(utc,ORB_DST_EU) ? 60 : 0;
   if(zone==ORB_NEW_YORK) return ORB_IsDST(utc,ORB_DST_US) ? -240 : -300;
   return 0;
}

datetime ORB_LocalNow(const datetime server,const ORB_ZONE zone,
                      const int broker_minutes,const ORB_DST rule)
{
   if(zone==ORB_SERVER) return server;
   datetime utc=ORB_FromServer(server,broker_minutes,rule);
   return utc+ORB_ZoneOffset(utc,zone)*60;
}

bool ORB_LocalToServer(const datetime local,const ORB_ZONE zone,
                       const int broker_minutes,const ORB_DST rule,datetime &server)
{
   if(zone==ORB_SERVER) { server=local; return true; }
   datetime utc=local-(zone==ORB_NEW_YORK ? -300 : 0)*60;
   for(int i=0;i<4;i++) utc=local-ORB_ZoneOffset(utc,zone)*60;
   // Nonexistent spring-forward wall time: reject instead of shifting it.
   if(utc+ORB_ZoneOffset(utc,zone)*60!=local) return false;
   // Repeated autumn wall time has two valid UTC interpretations: also reject.
   if(zone!=ORB_UTC)
   {
      datetime earlier=utc-3600,later=utc+3600;
      if(earlier+ORB_ZoneOffset(earlier,zone)*60==local ||
         later+ORB_ZoneOffset(later,zone)*60==local) return false;
   }
   server=ORB_ToServer(utc,broker_minutes,rule);
   return true;
}

bool ORB_HHMM(const string value,int &minutes)
{
   if(StringLen(value)!=5 || StringSubstr(value,2,1)!=":") return false;
   for(int i=0;i<5;i++)
      if(i!=2 && (StringGetCharacter(value,i)<'0' || StringGetCharacter(value,i)>'9')) return false;
   int h=(int)StringToInteger(StringSubstr(value,0,2));
   int m=(int)StringToInteger(StringSubstr(value,3,2));
   if(h>23 || m>59) return false;
   minutes=h*60+m; return true;
}

struct ORB_Window
{
   datetime day,start,range_end,cutoff,end,exit_time;
};

bool ORB_MakeWindow(const datetime local_day,const ORB_ZONE zone,
                    const int broker_minutes,const ORB_DST rule,
                    const int start_min,const int end_min,const int cutoff_min,
                    const int range_minutes,const int exit_min,ORB_Window &w)
{
   w.day=ORB_Midnight(local_day);
   datetime a=w.day+start_min*60;
   datetime b=w.day+end_min*60+(end_min<=start_min ? 86400 : 0);
   datetime c=w.day+cutoff_min*60+(cutoff_min<=start_min ? 86400 : 0);
   datetime x=(exit_min<0 ? b : w.day+exit_min*60+(exit_min<=start_min ? 86400 : 0));
   if(!ORB_LocalToServer(a,zone,broker_minutes,rule,w.start) ||
      !ORB_LocalToServer(b,zone,broker_minutes,rule,w.end) ||
      !ORB_LocalToServer(c,zone,broker_minutes,rule,w.cutoff) ||
      !ORB_LocalToServer(x,zone,broker_minutes,rule,w.exit_time)) return false;
   // Reject any range/session crossing a clock discontinuity.
   if(w.end-w.start!=b-a || w.cutoff-w.start!=c-a || w.exit_time-w.start!=x-a) return false;
   if(ORB_FromServer(w.end,broker_minutes,rule)-ORB_FromServer(w.start,broker_minutes,rule)!=b-a) return false;
   w.range_end=w.start+range_minutes*60;
   return w.range_end<w.cutoff && w.cutoff<=w.end && w.exit_time>w.range_end && w.exit_time<=w.end;
}

// Strict, closed M1 coverage: [start, end). A missing minute blocks the setup.
bool ORB_Range(const string symbol,const datetime start,const datetime end,
               double &high,double &low,int &count,string &reason)
{
   MqlRates bars[]; ArraySetAsSeries(bars,false);
   count=CopyRates(symbol,PERIOD_M1,start,end-1,bars);
   int expected=(int)((end-start)/60);
   if(expected<=0 || count!=expected)
   { reason=StringFormat("M1 coverage %d/%d (history unavailable or missing minutes)",count,expected); return false; }
   high=-DBL_MAX; low=DBL_MAX;
   for(int i=0;i<count;i++)
   {
      if(bars[i].time!=start+i*60)
      { reason="Non-contiguous M1 range"; return false; }
      high=MathMax(high,bars[i].high); low=MathMin(low,bars[i].low);
   }
   if(high<=low || low<=0) { reason="Zero/invalid range"; return false; }
   reason="Complete M1 coverage"; return true;
}

string ORB_DateKey(const datetime day)
{
   MqlDateTime d; TimeToStruct(day,d);
   return StringFormat("%04d%02d%02d",d.year,d.mon,d.day);
}
#endif
