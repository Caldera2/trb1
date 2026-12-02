#property strict
// Extracted history/transaction code with synthetic in-memory deal history; no orders.
struct TradeRecord {ulong id,order;datetime opened,closed;string tag;double net,vin,vout,entry_price;};
TradeRecord g_records[]; datetime g_day=D'2025.07.25 00:00:00'; bool g_history_ok=false,g_dirty=false,g_halt=false;
int g_streak=0,g_halt_cause=0,InpMaxConsecutiveLosses=3;const int HALT_CONSECUTIVE=2;ulong InpMagic=26021201;double g_realized=0;
datetime fake_now=D'2025.07.25 08:40:02',fake_deal_time=D'2025.07.25 08:40:03';bool selected=false,select_ok=true;int checks=0,failures=0;
bool FakeHistorySelect(const datetime a,const datetime b){selected=select_ok && b>=fake_deal_time;return select_ok;}
int FakeHistoryDealsTotal(){return selected?1:0;}
ulong FakeHistoryDealGetTicket(const int i){return selected&&i==0?42:0;}
long FakeHistoryDealGetInteger(const ulong id,const ENUM_DEAL_PROPERTY_INTEGER p){
 if(!selected || id!=42)return 0;
 if(p==DEAL_MAGIC)return (long)InpMagic;if(p==DEAL_ENTRY)return DEAL_ENTRY_IN;if(p==DEAL_TYPE)return DEAL_TYPE_BUY;
 if(p==DEAL_POSITION_ID)return 123;if(p==DEAL_ORDER)return 55;if(p==DEAL_TIME)return (long)fake_deal_time;return 0;}
string FakeHistoryDealGetString(const ulong id,const ENUM_DEAL_PROPERTY_STRING p){if(!selected || id!=42)return "";if(p==DEAL_SYMBOL)return _Symbol;if(p==DEAL_COMMENT)return "ORB|0|20250725";return "";}
double FakeHistoryDealGetDouble(const ulong id,const ENUM_DEAL_PROPERTY_DOUBLE p){if(!selected || id!=42)return 0;if(p==DEAL_VOLUME)return 0.01;if(p==DEAL_PRICE)return 1.1;return 0;}
string FakeHistoryOrderGetString(const ulong order,const ENUM_ORDER_PROPERTY_STRING p){return "ORB|0|20250725";}
double FakeHistoryOrderGetDouble(const ulong order,const ENUM_ORDER_PROPERTY_DOUBLE p){return p==ORDER_SL?1.09:1.12;}
datetime FakeNow(){return fake_now;}
int FakePositionsTotal(){return 0;}
ulong FakePositionGetTicket(const int i){return 0;}
long FakePositionGetInteger(const ENUM_POSITION_PROPERTY_INTEGER p){return 0;}
bool ManagedSelected(){return false;}
bool RecoverPosition(const ulong t){return true;}
bool PositionAlive(const ulong id){return false;}
void Log(const int l,const string s){}
void Save(const string s,const double d){}
string ORB_DateKey(const datetime d){return "fake";}
void FakeFlush(){}
void Notify(const string s){}
void UpdateSessions(const datetime n){}
void DrawPanel(){}
#define HistorySelect FakeHistorySelect
#define HistoryDealsTotal FakeHistoryDealsTotal
#define HistoryDealGetTicket FakeHistoryDealGetTicket
#define HistoryDealGetInteger FakeHistoryDealGetInteger
#define HistoryDealGetString FakeHistoryDealGetString
#define HistoryDealGetDouble FakeHistoryDealGetDouble
#define HistoryOrderGetString FakeHistoryOrderGetString
#define HistoryOrderGetDouble FakeHistoryOrderGetDouble
#define TimeCurrent FakeNow
#define PositionsTotal FakePositionsTotal
#define PositionGetTicket FakePositionGetTicket
#define PositionGetInteger FakePositionGetInteger
#define GlobalVariablesFlush FakeFlush
int RecordIndex(const ulong id)
{ for(int i=0;i<ArraySize(g_records);i++) if(g_records[i].id==id) return i; return -1; }
bool RefreshHistory(const datetime now)
{
   if(!HistorySelect(0,now)) { g_history_ok=false; Log(0,"History unavailable: entries blocked"); return false; }
   ArrayResize(g_records,0); g_realized=0; g_streak=0;
   int total=HistoryDealsTotal();
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      if(HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || (ulong)HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic) continue;
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(d,DEAL_ENTRY);
      ENUM_DEAL_TYPE type=(ENUM_DEAL_TYPE)HistoryDealGetInteger(d,DEAL_TYPE);
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) continue;
      if(entry!=DEAL_ENTRY_IN && entry!=DEAL_ENTRY_INOUT) continue;
      ulong id=(ulong)HistoryDealGetInteger(d,DEAL_POSITION_ID);
      if(RecordIndex(id)>=0) continue;
      int n=ArraySize(g_records); ArrayResize(g_records,n+1); ZeroMemory(g_records[n]);
      g_records[n].id=id; g_records[n].order=(ulong)HistoryDealGetInteger(d,DEAL_ORDER);
      g_records[n].opened=(datetime)HistoryDealGetInteger(d,DEAL_TIME);
      g_records[n].tag=HistoryDealGetString(d,DEAL_COMMENT);
      if(StringFind(g_records[n].tag,"ORB|")!=0)
         g_records[n].tag=HistoryOrderGetString(g_records[n].order,ORDER_COMMENT);
   }
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      int n=RecordIndex((ulong)HistoryDealGetInteger(d,DEAL_POSITION_ID));
      if(n<0) continue; // Include manual/broker closing deals of an owned position.
      double money=HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_SWAP)+
                   HistoryDealGetDouble(d,DEAL_COMMISSION)+HistoryDealGetDouble(d,DEAL_FEE);
      g_records[n].net+=money;
      datetime t=(datetime)HistoryDealGetInteger(d,DEAL_TIME);
      if(t>=g_day) g_realized+=money;
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(d,DEAL_ENTRY);
      if(entry==DEAL_ENTRY_IN)
      {
         double volume=HistoryDealGetDouble(d,DEAL_VOLUME);
         g_records[n].vin+=volume;
         g_records[n].entry_price+=HistoryDealGetDouble(d,DEAL_PRICE)*volume;
      }
      if(entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY)
      { g_records[n].vout+=HistoryDealGetDouble(d,DEAL_VOLUME); g_records[n].closed=t; }
   }
   for(int i=0;i<ArraySize(g_records);i++)
      if(g_records[i].vin>0) g_records[i].entry_price/=g_records[i].vin;
   // Sort completed round trips by final close time, including partial-close P&L.
   datetime times[]; double profits[]; int count=0;
   for(int i=0;i<ArraySize(g_records);i++)
   {
      if(g_records[i].closed<g_day || PositionAlive(g_records[i].id)) continue;
      ArrayResize(times,count+1); ArrayResize(profits,count+1);
      int j=count;
      while(j>0 && times[j-1]>g_records[i].closed)
      { times[j]=times[j-1]; profits[j]=profits[j-1]; j--; }
      times[j]=g_records[i].closed; profits[j]=g_records[i].net; count++;
   }
   for(int i=0;i<count;i++)
   {
      if(profits[i]<-0.0000001) g_streak++; else g_streak=0;
      if(g_streak>=InpMaxConsecutiveLosses && !g_halt)
      {
         g_halt=true; g_halt_cause=HALT_CONSECUTIVE;
         Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),g_halt_cause); GlobalVariablesFlush();
         Log(0,StringFormat("CONSECUTIVE LOSS LIMIT: streak=%d threshold=%d; halt until next broker day",g_streak,InpMaxConsecutiveLosses));
      }
   }
   g_history_ok=true; g_dirty=false; return true;
}

void ProcessTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result)
{
   if(trans.type!=TRADE_TRANSACTION_DEAL_ADD || trans.deal==0) return;
   g_dirty=true;
   if(!RefreshHistory(TimeCurrent())) return;
   ulong id=(ulong)HistoryDealGetInteger(trans.deal,DEAL_POSITION_ID);
   int r=RecordIndex(id); if(r<0) { g_dirty=true; return; }
   ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(trans.deal,DEAL_ENTRY);
   ENUM_DEAL_TYPE side=(ENUM_DEAL_TYPE)HistoryDealGetInteger(trans.deal,DEAL_TYPE);
   if(side!=DEAL_TYPE_BUY && side!=DEAL_TYPE_SELL) return;
   double sl=HistoryOrderGetDouble(g_records[r].order,ORDER_SL),tp=HistoryOrderGetDouble(g_records[r].order,ORDER_TP);
   if(entry==DEAL_ENTRY_IN)
   {
      for(int i=0;i<PositionsTotal();i++)
      {
         ulong ticket=PositionGetTicket(i);
         if(ticket>0 && ManagedSelected() && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id) RecoverPosition(ticket);
      }
   }
   string action=(entry==DEAL_ENTRY_IN ? "OPEN " : (PositionAlive(id) ? "PARTIAL CLOSE " : "CLOSE "));
   // On closing deals the deal direction is the opposite of the original position.
   bool long_position=(entry==DEAL_ENTRY_IN ? side==DEAL_TYPE_BUY : side==DEAL_TYPE_SELL);
   Notify(StringFormat("ORB %s %s%s entry=%s fill=%s SL=%s TP=%s lots=%.8f",_Symbol,action,
          long_position ? "LONG" : "SHORT",DoubleToString(g_records[r].entry_price,_Digits),
          DoubleToString(HistoryDealGetDouble(trans.deal,DEAL_PRICE),_Digits),DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),
          HistoryDealGetDouble(trans.deal,DEAL_VOLUME)));
   UpdateSessions(TimeCurrent()); DrawPanel();
}


void Check(const bool pass,const string label){checks++;if(!pass)failures++;Print("RECOVERY_",pass?"PASS ":"FAIL ",label);}
void ResetCase(){ArrayResize(g_records,0);fake_now=D'2025.07.25 08:40:02';fake_deal_time=D'2025.07.25 08:40:03';selected=false;select_ok=true;g_dirty=false;g_history_ok=false;g_halt=false;}
int OnInit(){
 MqlTradeTransaction t={};MqlTradeRequest r={};MqlTradeResult x={};t.type=TRADE_TRANSACTION_DEAL_ADD;t.deal=42;
 ResetCase();ProcessTransaction(t,r,x);Check(g_dirty && g_history_ok && ArraySize(g_records)==0,"deal outside history window remains dirty");
 fake_now=fake_deal_time+5;if(g_dirty)RefreshHistory(fake_now);Check(RecordIndex(123)>=0,"next tick reconciles previously unseen deal");
 ResetCase();fake_now=fake_deal_time;ProcessTransaction(t,r,x);Check(!g_dirty && RecordIndex(123)>=0,"visible deal is reconciled immediately");
 ResetCase();select_ok=false;ProcessTransaction(t,r,x);Check(g_dirty && !g_history_ok,"history selection failure stays dirty");
 ResetCase();t.type=TRADE_TRANSACTION_ORDER_ADD;ProcessTransaction(t,r,x);Check(!g_dirty,"unrelated transaction does not mark dirty");
 Print("RECONCILE_RESULT ",checks," checks; failures=",failures);ExpertRemove();return INIT_SUCCEEDED;
}
void OnTick(){}
