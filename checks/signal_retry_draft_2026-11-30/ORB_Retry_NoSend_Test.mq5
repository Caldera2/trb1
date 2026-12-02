#property strict
// Intercepts all order actions; the code under test is extracted from the isolated draft.
enum BUFFER { BUFFER_POINTS, BUFFER_ATR };
struct Window { datetime range_end,cutoff; };
struct Session { bool valid,ready; double high,low; int touch_side; datetime attempt_bar; string tag; Window w; };
Session g_sessions[4]; datetime g_day=0,g_bar=0,g_minute=0,g_retry_bar=0;
bool g_dirty=false,g_halt=false,g_history_ok=true,InpTouchEntry=false,InpPanel=false;
BUFFER InpBufferMode=BUFFER_POINTS; double InpBufferPoints=0,g_atr=0,InpBufferATR=0;
ENUM_TIMEFRAMES InpSignalTF=PERIOD_M5; datetime clock_now,clock_bar; bool fail_rates=false,missing_time=false,mock_busy=false,filters_allow=true; int attempts=0,checks=0,failures=0;
datetime FakeNow(){return clock_now;}
datetime FakeTime(const string symbol,const ENUM_TIMEFRAMES tf,const int shift){return missing_time ? 0 : clock_bar;}
int FakeRates(const string symbol,const ENUM_TIMEFRAMES tf,const int start,const int count,MqlRates &a[])
{
 if(fail_rates) return -1;
 ArrayResize(a,3); ArraySetAsSeries(a,true); ZeroMemory(a[0]); ZeroMemory(a[1]); ZeroMemory(a[2]);
 a[0].time=clock_bar; a[1].time=clock_bar-300; a[2].time=clock_bar-600;
 a[1].close=1.101; a[2].close=1.099; return 3;
}
bool FakeTick(const string symbol,MqlTick &tick){ZeroMemory(tick); tick.bid=1.101;tick.ask=1.1012;return true;}
#define TimeCurrent FakeNow
#define iTime FakeTime
#define CopyRates FakeRates
#define SymbolInfoTick FakeTick
void Diagnostic(const string a,const string b,const string c){}
void DiagnosticEntry(const string a,const datetime b){}
bool SymbolBusy(){return mock_busy;}
datetime EntryDeadline(const Session &s){return s.w.cutoff;}
bool SessionEntryBlocked(const Session &s){return false;}
void Save(const string a,const double b){}
bool EntryFilters(const Session &s,const int d,const double p,const datetime n){return filters_allow;}
void Log(const int l,const string s){}
void OpenTrade(Session &s,const int d,const datetime n){attempts++;}
void DailyReset(const datetime n){}
bool RefreshHistory(const datetime n){return true;}
void UpdateIndicators(){}
void UpdateSessions(const datetime n){}
void ManagePositions(const datetime n){}
void DrawPanel(){}
int ClosedDirection(const Session &s,const MqlRates &closed,const MqlRates &previous,
                    const datetime bar_start,const datetime now,const double buffer)
{
   if(now<s.w.range_end || now>=s.w.cutoff || closed.time<s.w.range_end ||
      closed.time+PeriodSeconds(InpSignalTF)!=bar_start || now-bar_start>=60) return 0;
   if(closed.close>s.high+buffer && previous.close<=s.high+buffer) return 1;
   if(closed.close<s.low-buffer && previous.close>=s.low-buffer) return -1;
   return 0;
}

bool Evaluate(const datetime now,const bool touch)
{
   if(g_halt || !g_history_ok) return true;
   bool busy=SymbolBusy();
   if(busy && !touch) { DiagnosticEntry("evaluate",now); return true; }
   double buffer=(InpBufferMode==BUFFER_POINTS ? InpBufferPoints*_Point : g_atr*InpBufferATR);
   if(InpBufferMode==BUFFER_ATR && g_atr<=0) return true;
   MqlRates bars[]; ArraySetAsSeries(bars,true);
   if(!touch && CopyRates(_Symbol,InpSignalTF,0,3,bars)!=3)
   { Diagnostic("L1","confirmation_bars_unavailable",StringFormat("timeframe=%d requested=3 array_size=%d last_error=%d",(int)InpSignalTF,ArraySize(bars),GetLastError())); return false; }
   MqlTick tick; if(touch && !SymbolInfoTick(_Symbol,tick)) return true;
   datetime current_bar=iTime(_Symbol,InpSignalTF,0);
   if(current_bar<=0)
   { Diagnostic("L1","current_bar_unavailable",StringFormat("timeframe=%d current_bar=%I64d last_error=%d",(int)InpSignalTF,(long)current_bar,GetLastError())); return false; }
   for(int i=0;i<4;i++)
   {
      if(!g_sessions[i].valid || !g_sessions[i].ready || now<g_sessions[i].w.range_end ||
         now>=EntryDeadline(g_sessions[i]) || SessionEntryBlocked(g_sessions[i])) continue;
      int direction=0;
      double price=(touch ? tick.bid : bars[1].close);
      if(touch)
      {
         int side=(price>g_sessions[i].high+buffer ? 1 : (price<g_sessions[i].low-buffer ? -1 : 0));
         if(g_sessions[i].touch_side!=99 && side!=0 && side!=g_sessions[i].touch_side) direction=side;
         g_sessions[i].touch_side=side;
      }
      else
      {
         direction=ClosedDirection(g_sessions[i],bars[1],bars[2],bars[0].time,now,buffer);
      }
      // Keep touch baselines current while a position is open; never replay a
      // crossing that occurred before the position finished closing.
      if(busy || direction==0 || g_sessions[i].attempt_bar==current_bar) continue;
      g_sessions[i].attempt_bar=current_bar; Save("A"+g_sessions[i].tag,(double)current_bar);
      if(!EntryFilters(g_sessions[i],direction,price,now)) continue;
      Log(1,g_sessions[i].tag+(touch ? " touch crossing " : " confirmed close crossing ")+(direction>0 ? "LONG" : "SHORT"));
      OpenTrade(g_sessions[i],direction,now);
      if(SymbolBusy()) return true;
   }
   return true;
}

void ProcessTick()
{
   datetime now=TimeCurrent(); DailyReset(now);
   if(g_dirty) RefreshHistory(now);
   bool minute=(now/60!=g_minute);
   datetime bar=iTime(_Symbol,InpSignalTF,0);
   bool new_bar=(bar>0 && bar!=g_bar);
   if(minute || new_bar)
   {
      g_minute=now/60; UpdateIndicators(); UpdateSessions(now);
   }
   ManagePositions(now);
   if(g_dirty) { RefreshHistory(now); UpdateSessions(now); }
   if(new_bar)
   {
      g_bar=bar;
      g_retry_bar=InpTouchEntry ? 0 : bar;
   }
   // Retry only unavailable confirmation data, and only within the existing
   // one-minute freshness window. An attach never schedules the current bar.
   if(!InpTouchEntry && g_retry_bar>0)
   {
      if(now<g_retry_bar || now-g_retry_bar>=60) g_retry_bar=0;
      else if(bar==g_retry_bar && Evaluate(now,false)) g_retry_bar=0;
   }
   if(InpTouchEntry) Evaluate(now,true);
   if(minute || new_bar) DrawPanel();
}


void Check(const bool value,const string label){checks++;if(!value)failures++;Print("RETRY_",value?"PASS ":"FAIL ",label);}
void ResetCase(){
 for(int i=0;i<4;i++)ZeroMemory(g_sessions[i]);
 g_sessions[0].valid=true;g_sessions[0].ready=true;g_sessions[0].high=1.100;g_sessions[0].low=1.090;
 clock_bar=D'2026.11.30 09:05:00';clock_now=clock_bar+1;g_bar=clock_bar-300;g_retry_bar=0;g_minute=clock_now/60;
 g_sessions[0].w.range_end=clock_bar-600;g_sessions[0].w.cutoff=clock_bar+3600;attempts=0;fail_rates=false;missing_time=false;mock_busy=false;filters_allow=true;g_halt=false;g_history_ok=true;
}
int OnInit(){
 ResetCase(); fail_rates=true;ProcessTick();Check(attempts==0,"failed first data read causes no order");
 fail_rates=false;clock_now++;ProcessTick();Check(attempts==1,"recovers same bar after unavailable rates");
 clock_now++;ProcessTick();Check(attempts==1,"no duplicate after successful evaluation");
 ResetCase();fail_rates=true;ProcessTick();fail_rates=false;missing_time=true;clock_now++;ProcessTick();missing_time=false;clock_now++;ProcessTick();Check(attempts==1,"retry survives temporarily unavailable bar time");
 ResetCase();fail_rates=true;ProcessTick();fail_rates=false;clock_now=clock_bar+60;ProcessTick();Check(attempts==0,"no retry after freshness deadline");
 ResetCase();g_bar=clock_bar;ProcessTick();Check(attempts==0,"no replay at attach");
 ResetCase();ProcessTick();clock_now++;ProcessTick();Check(attempts==1,"normal new bar executes once");
 ResetCase();fail_rates=true;ProcessTick();g_halt=true;fail_rates=false;clock_now++;ProcessTick();g_halt=false;clock_now++;ProcessTick();Check(attempts==0,"halt consumes pending retry");
 ResetCase();fail_rates=true;ProcessTick();fail_rates=false;mock_busy=true;clock_now++;ProcessTick();mock_busy=false;clock_now++;ProcessTick();Check(attempts==0,"busy symbol consumes pending retry");
 ResetCase();fail_rates=true;ProcessTick();fail_rates=false;filters_allow=false;clock_now++;ProcessTick();filters_allow=true;clock_now++;ProcessTick();Check(attempts==0,"filter rejection consumes pending retry");
 ResetCase();fail_rates=true;ProcessTick();fail_rates=false;clock_now++;g_sessions[0].w.cutoff=clock_now;ProcessTick();Check(attempts==0,"no retry at entry deadline");
 ResetCase();fail_rates=true;ProcessTick();fail_rates=false;clock_bar+=300;clock_now=clock_bar+1;ProcessTick();Check(attempts==1,"new bar supersedes pending stale signal");
 Print("RETRY_RESULT ",checks," checks; failures=",failures); ExpertRemove();return INIT_SUCCEEDED;
}
void OnTick(){}
