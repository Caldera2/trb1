
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <map>
#include <string>
using string = std::string;
using datetime = long long;
#define ulong unsigned long long
enum { ACCOUNT_EQUITY, POSITION_IDENTIFIER, POSITION_TIME, POSITION_COMMENT,
       POSITION_PRICE_OPEN, POSITION_VOLUME, POSITION_TYPE, POSITION_TYPE_BUY,
       ORDER_SL, HALT_UNKNOWN, HALT_DAILY_LOSS, HALT_CONSECUTIVE };
std::map<string,double> store;
bool fail_save=false,g_halt=false,g_dirty=false,g_history_ok=true;
int g_halt_cause=HALT_UNKNOWN,g_streak=0,InpMaxTrades=0;
double g_baseline=0,g_equity=0,g_entry=1.1006,g_volume=.10;
double InpMaxDailyLoss=2,InpPartialPercent=25;
datetime g_day=0;
string g_prefix="AUDIT.";
int _Digits=5,InpRetries=2,InpRetryDelayMs=0;
bool InpHardExit=true;
int InpBrokerUTCMinutes=120,InpBrokerDST=1,InpRangeMinutes=30,g_exit=-1;
int g_start[2]={480,570},g_end[2]={1020,960},g_cutoff[2]={720,720};
int requests=0;
struct ORB_Window { datetime day=0,start=0,range_end=0,cutoff=0,end=0,exit_time=9999999999LL; };
struct Session { bool ready=true; double high=1.101,low=1.099; ORB_Window w; };
Session g_sessions[4];
struct Record { ulong order=1; double vin=.10,vout=0; };
Record g_records[1];
bool GlobalVariableCheck(const string &key) { return store.count(key)>0; }
double GlobalVariableGet(const string &key) { return store[key]; }
datetime GlobalVariableSet(const string &key,double value) { if(fail_save) return 0; store[key]=value; return 1; }
void GlobalVariablesFlush() {}
datetime ORB_Midnight(datetime now) { return now/86400*86400; }
string ORB_DateKey(datetime value) { return std::to_string(value/86400); }
double AccountInfoDouble(int) { return g_equity; }
template<class... Args> string StringFormat(const string &format,Args...) { return format; }
void Log(int,const string &) {}
string PositionKey(ulong id,const string &field) { return "P"+std::to_string(id)+field; }
bool PositionSelectByTicket(ulong) { return true; }
bool ManagedSelected() { return true; }
double PositionGetDouble(int prop) { return prop==POSITION_PRICE_OPEN ? g_entry : prop==POSITION_VOLUME ? g_volume : 0; }
long long PositionGetInteger(int prop) { return prop==POSITION_IDENTIFIER ? 1 : prop==POSITION_TYPE ? POSITION_TYPE_BUY : 1794481200; }
string PositionGetString(int) { return "ORB|0|20261112"; }
int RecordIndex(ulong) { return 0; }
int SessionIndex(const string &,datetime) { return 0; }
double HistoryOrderGetDouble(ulong,int) { return 1.099; }
bool Enabled(int) { return true; }
int Zone(int) { return 0; }
datetime ORB_LocalNow(datetime t,int,int,int) { return t; }
bool ORB_MakeWindow(datetime,int,int,int,int,int,int,int,int,ORB_Window &) { return false; }
bool ORB_Range(const string &,datetime,datetime,double &,double &,int &,string &) { return false; }
string _Symbol="AUDIT";
string DoubleToString(double x,int) { return std::to_string(x); }
string IntegerToString(int x) { return std::to_string(x); }
int StringFind(const string &text,const string &part) { auto p=text.find(part); return p==string::npos ? -1 : static_cast<int>(p); }
enum { SYMBOL_VOLUME_MIN };
double SymbolInfoDouble(const string &,int) { return .01; }
double VolumeFloor(double x) { return std::floor(x/.01+1e-9)*.01; }
bool IsStopped() { return false; }
bool TradeDone() { return true; }
bool Uncertain() { return false; }
bool Retryable() { return false; }
void Sleep(int) {}
struct FakeTrade {
  bool Reduce(ulong,double volume) { requests++; g_volume=std::round((g_volume-volume)*100)/100; return true; }
  string ResultRetcodeDescription() { return "AUDIT"; }
} g_trade;

string Key(const string suffix) { return g_prefix+suffix; }

double Saved(const string suffix,const double fallback=0)
{ string k=Key(suffix); return GlobalVariableCheck(k) ? GlobalVariableGet(k) : fallback; }

void Save(const string suffix,const double value) { GlobalVariableSet(Key(suffix),value); }

void ClearDisabledDailyHalt()
{
   if(InpMaxDailyLoss>0 || !g_halt || g_halt_cause!=HALT_DAILY_LOSS) return;
   g_halt=false; g_halt_cause=HALT_UNKNOWN;
   string date=ORB_DateKey(g_day);
   Save("H"+date,0); Save("HC"+date,HALT_UNKNOWN); GlobalVariablesFlush();
   Log(0,"Daily equity loss limit disabled: cleared its saved halt; other limits and session counts retained");
}

void DailyReset(const datetime now)
{
   datetime day=ORB_Midnight(now);
   if(day==g_day) return;
   g_day=day;
   string date=ORB_DateKey(day);
   g_baseline=Saved("E"+date,0);
   if(g_baseline<=0)
   { g_baseline=AccountInfoDouble(ACCOUNT_EQUITY); Save("E"+date,g_baseline); GlobalVariablesFlush(); }
   g_halt=(Saved("H"+date)>0); g_halt_cause=(int)Saved("HC"+date,HALT_UNKNOWN);
   ClearDisabledDailyHalt();
   g_streak=0; g_dirty=true;
   Log(1,StringFormat("Broker day %s equity baseline %.2f",date,g_baseline));
}

bool RecoverPosition(const ulong ticket)
{
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return false;
   ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
   double risk=Saved(PositionKey(id,"R"));
   if(risk>0 && Saved(PositionKey(id,"E"))>0) return true;
   double entry=PositionGetDouble(POSITION_PRICE_OPEN);
   datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
   string tag=PositionGetString(POSITION_COMMENT);
   int r=RecordIndex(id),s=SessionIndex(tag,opened);
   double original_sl=0;
   if(r>=0) original_sl=HistoryOrderGetDouble(g_records[r].order,ORDER_SL);
   if(original_sl<=0 || s<0 || !g_sessions[s].ready)
   {
      // Recover an older session using its original entry's local date, even after a long outage.
      ORB_Window w; bool found=false;
      for(int j=0;j<2 && !found;j++)
      {
         if(!Enabled(j)) continue;
         datetime day=ORB_Midnight(ORB_LocalNow(opened,Zone(j),InpBrokerUTCMinutes,InpBrokerDST));
         for(int back=0;back<2 && !found;back++)
         {
            if(!ORB_MakeWindow(day-back*86400,Zone(j),InpBrokerUTCMinutes,InpBrokerDST,
                g_start[j],g_end[j],g_cutoff[j],InpRangeMinutes,g_exit,w)) continue;
            string expected="ORB|"+IntegerToString(j)+"|"+ORB_DateKey(w.day);
            if(StringFind(tag,expected)!=0 && !(StringFind(tag,"ORB|")!=0 && opened>=w.range_end && opened<w.cutoff)) continue;
            double hi=0,lo=0; int n=0; string why="";
            if(!ORB_Range(_Symbol,w.start,w.range_end,hi,lo,n,why)) continue;
            Save(PositionKey(id,"W"),hi-lo);
            Save(PositionKey(id,"E"),(double)(InpHardExit ? w.exit_time : w.end));
            found=true;
         }
      }
      if(!found || original_sl<=0) return false;
   }
   else
   {
      Save(PositionKey(id,"W"),g_sessions[s].high-g_sessions[s].low);
      Save(PositionKey(id,"E"),(double)(InpHardExit ? g_sessions[s].w.exit_time : g_sessions[s].w.end));
   }
   bool buy=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
   risk=(buy ? entry-original_sl : original_sl-entry);
   if(risk<=0) return false;
   Save(PositionKey(id,"R"),risk);
   Save(PositionKey(id,"V"),r>=0 ? g_records[r].vin : PositionGetDouble(POSITION_VOLUME));
   // History makes partial close idempotent if the terminal crashed before saving its flag.
   if(r>=0 && g_records[r].vout>0) Save(PositionKey(id,"P"),1);
   GlobalVariablesFlush();
   Log(1,StringFormat("Recovered position %I64u original risk=%s",id,DoubleToString(risk,_Digits)));
   return true;
}

void PartialClose(const ulong ticket,const ulong id)
{
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return;
   double volume=PositionGetDouble(POSITION_VOLUME),minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double close=VolumeFloor(Saved(PositionKey(id,"V"),volume)*InpPartialPercent/100.0);
   if(close<minimum || volume-close<minimum)
   { Save(PositionKey(id,"P"),1); Log(1,"Partial skipped: broker minimum/step cannot leave a valid remainder"); return; }
   // Persist BEFORE sending: at most one partial action, even on a crash/timeout.
   Save(PositionKey(id,"P"),1); GlobalVariablesFlush();
   for(int attempt=0;attempt<=InpRetries && !IsStopped();attempt++)
   {
      bool sent=g_trade.Reduce(ticket,close);
      if(sent && TradeDone()) { g_dirty=true; Log(1,"Partial close confirmed"); return; }
      Log(0,"Partial close failed: "+g_trade.ResultRetcodeDescription());
      if(Uncertain()) return;
      if(!Retryable() || attempt==InpRetries) { Save(PositionKey(id,"P"),0); return; }
      Sleep(InpRetryDelayMs);
   }
}
int main() {
  std::cout << std::setprecision(12) << std::boolalpha;
  constexpr datetime today=1794481200;
  g_equity=0; DailyReset(today);
  double initial=g_baseline;
  g_equity=1000; DailyReset(today+60);
  std::cout << "{\"zero_equity_startup\":{\"initial_baseline\":" << initial
            << ",\"connected_equity\":" << g_equity << ",\"baseline_after_next_tick\":" << g_baseline
            << ",\"guard_has_positive_baseline\":" << (g_baseline>0) << "},";
  store.clear();fail_save=true;g_volume=.10;requests=0;
  for(int tick=0;tick<2;tick++)
    if(Saved(PositionKey(1,"P"))==0) PartialClose(1,1);
  std::cout << "\"failed_partial_state_write\":{\"close_requests\":" << requests
            << ",\"initial_volume\":0.1,\"remaining_volume\":" << g_volume
            << ",\"saved_partial_flag\":" << Saved(PositionKey(1,"P")) << "},";
  store.clear();fail_save=false;g_entry=1.1006;g_volume=.10;
  Save(PositionKey(1,"R"),.001);Save(PositionKey(1,"E"),today+3600);Save(PositionKey(1,"V"),.04);
  bool recovered=RecoverPosition(1);
  std::cout << "\"later_entry_fill\":{\"recovery_returned_success\":" << recovered
            << ",\"final_entry\":" << g_entry << ",\"original_SL\":1.099,\"actual_volume\":" << g_volume
            << ",\"cached_risk\":" << Saved(PositionKey(1,"R"))
            << ",\"correct_risk\":" << (g_entry-1.099)
            << ",\"cached_original_volume\":" << Saved(PositionKey(1,"V")) << "}}\n";
}
