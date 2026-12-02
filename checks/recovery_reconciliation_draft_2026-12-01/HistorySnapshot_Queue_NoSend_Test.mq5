#property strict
// Actual ledger/queue functions extracted from the isolated candidate. No trade API.
struct TradeRecord { ulong id,order; datetime opened,closed; string tag; double net,vin,vout,entry_price; };
struct FakeDeal { ulong ticket,id,order; long magic,entry,type; datetime time; string symbol,comment; double profit,swap,commission,fee,volume,price; };
TradeRecord g_records[];
FakeDeal fake_deals[];
ulong g_pending_deals[];
bool g_history_ok=false,g_dirty=true,g_halt=false,g_reconciliation_waiting=false;
int g_streak=0,g_halt_cause=0,g_history_limit_streak=0;
double g_realized=0;
datetime g_day=D'2025.07.25 00:00:00';
ulong InpMagic=26021201,g_last_history_attempt_ms=0,g_history_retry_delay_ms=500;
int InpMaxConsecutiveLosses=3;
const int HALT_CONSECUTIVE=2;
string fake_keys[]; double fake_values[];
bool fake_selected=false,fake_select_ok=true,fake_position_alive=false,fake_recover_ok=true;
bool fake_order_ready=true;
ulong fake_clock=1000,fake_profit_failure=0;
int checks=0,failures=0,notifies=0,recoveries=0,flushes=0;
string notifications[];

int KeyIndex(const string key) { for(int i=0;i<ArraySize(fake_keys);i++) if(fake_keys[i]==key) return i; return -1; }
bool FakeGlobalCheck(const string key) { return KeyIndex(key)>=0; }
double FakeGlobalGet(const string key) { int i=KeyIndex(key); return i>=0?fake_values[i]:0; }
datetime FakeGlobalSet(const string key,const double value) { int i=KeyIndex(key); if(i<0){i=ArraySize(fake_keys);ArrayResize(fake_keys,i+1);ArrayResize(fake_values,i+1);fake_keys[i]=key;} fake_values[i]=value; return 1; }
bool FakeGlobalDel(const string key) {int i=KeyIndex(key);if(i<0)return false;for(int j=i;j<ArraySize(fake_keys)-1;j++){fake_keys[j]=fake_keys[j+1];fake_values[j]=fake_values[j+1];}ArrayResize(fake_keys,ArraySize(fake_keys)-1);ArrayResize(fake_values,ArraySize(fake_values)-1);return true;}
void FakeFlush(){flushes++;}
int FakeGlobalsTotal(){return ArraySize(fake_keys);}
string FakeGlobalName(const int index){return fake_keys[index];}
ulong FakeClock(){return fake_clock;}
int FakeDealIndex(const ulong ticket){for(int i=0;i<ArraySize(fake_deals);i++)if(fake_deals[i].ticket==ticket)return i;return -1;}
bool FakeSelect(const datetime first,const datetime last){fake_selected=fake_select_ok;return fake_select_ok;}
int FakeDealsTotal(){return fake_selected?ArraySize(fake_deals):0;}
ulong FakeDealTicket(const int index){return fake_selected && index>=0 && index<ArraySize(fake_deals)?fake_deals[index].ticket:0;}
bool FakeDealInteger(const ulong ticket,const ENUM_DEAL_PROPERTY_INTEGER property,long &value){int i=FakeDealIndex(ticket);if(!fake_selected||i<0)return false;value=0;if(property==DEAL_MAGIC)value=fake_deals[i].magic;else if(property==DEAL_ENTRY)value=fake_deals[i].entry;else if(property==DEAL_TYPE)value=fake_deals[i].type;else if(property==DEAL_POSITION_ID)value=(long)fake_deals[i].id;else if(property==DEAL_ORDER)value=(long)fake_deals[i].order;else if(property==DEAL_TIME)value=(long)fake_deals[i].time;else if(property==DEAL_TIME_MSC)value=(long)fake_deals[i].time*1000;return true;}
long FakeDealInteger(const ulong ticket,const ENUM_DEAL_PROPERTY_INTEGER property){long value=0;FakeDealInteger(ticket,property,value);return value;}
bool FakeDealString(const ulong ticket,const ENUM_DEAL_PROPERTY_STRING property,string &value){int i=FakeDealIndex(ticket);if(!fake_selected||i<0)return false;value=property==DEAL_SYMBOL?fake_deals[i].symbol:fake_deals[i].comment;return true;}
string FakeDealString(const ulong ticket,const ENUM_DEAL_PROPERTY_STRING property){string value="";FakeDealString(ticket,property,value);return value;}
bool FakeDealDouble(const ulong ticket,const ENUM_DEAL_PROPERTY_DOUBLE property,double &value){int i=FakeDealIndex(ticket);if(!fake_selected||i<0||(ticket==fake_profit_failure&&property==DEAL_PROFIT))return false;value=0;if(property==DEAL_PROFIT)value=fake_deals[i].profit;else if(property==DEAL_SWAP)value=fake_deals[i].swap;else if(property==DEAL_COMMISSION)value=fake_deals[i].commission;else if(property==DEAL_FEE)value=fake_deals[i].fee;else if(property==DEAL_VOLUME)value=fake_deals[i].volume;else if(property==DEAL_PRICE)value=fake_deals[i].price;return true;}
double FakeDealDouble(const ulong ticket,const ENUM_DEAL_PROPERTY_DOUBLE property){double value=0;FakeDealDouble(ticket,property,value);return value;}
bool FakeOrderDouble(const ulong order,const ENUM_ORDER_PROPERTY_DOUBLE property,double &value){if(!fake_order_ready)return false;value=property==ORDER_SL?1.09:1.12;return true;}
double FakeOrderDouble(const ulong order,const ENUM_ORDER_PROPERTY_DOUBLE property){double value=0;FakeOrderDouble(order,property,value);return value;}
bool FakeOrderString(const ulong order,const ENUM_ORDER_PROPERTY_STRING property,string &value){if(!fake_order_ready)return false;value="ORB|0|20250725";return true;}
int FakePositionsTotal(){return fake_position_alive?1:0;}
ulong FakePositionTicket(const int index){return fake_position_alive && index==0?77:0;}
long FakePositionInteger(const ENUM_POSITION_PROPERTY_INTEGER property){return property==POSITION_IDENTIFIER?77:0;}
bool ManagedSelected(){return fake_position_alive;}
bool RecoverPosition(const ulong ticket){recoveries++;return fake_recover_ok;}
bool PositionAlive(const ulong id){return fake_position_alive&&id==77;}
void Log(const int level,const string message){}
void Notify(const string message){int n=ArraySize(notifications);ArrayResize(notifications,n+1);notifications[n]=message;notifies++;}
string ORB_DateKey(const datetime time){return "20250725";}
string Key(const string suffix){return "TEST."+suffix;}
double Saved(const string suffix,const double fallback=0){string key=Key(suffix);return FakeGlobalCheck(key)?FakeGlobalGet(key):fallback;}
void Save(const string suffix,const double value){FakeGlobalSet(Key(suffix),value);}

#define HistorySelect FakeSelect
#define HistoryDealsTotal FakeDealsTotal
#define HistoryDealGetTicket FakeDealTicket
#define HistoryDealGetInteger FakeDealInteger
#define HistoryDealGetString FakeDealString
#define HistoryDealGetDouble FakeDealDouble
#define HistoryOrderGetDouble FakeOrderDouble
#define HistoryOrderGetString FakeOrderString
#define PositionsTotal FakePositionsTotal
#define PositionGetTicket FakePositionTicket
#define PositionGetInteger FakePositionInteger
#define GlobalVariableCheck FakeGlobalCheck
#define GlobalVariableGet FakeGlobalGet
#define GlobalVariableSet FakeGlobalSet
#define GlobalVariableDel FakeGlobalDel
#define GlobalVariablesFlush FakeFlush
#define GlobalVariablesTotal FakeGlobalsTotal
#define GlobalVariableName FakeGlobalName
#define ORB_ReconciliationClockMs FakeClock

int RecordIndex(const ulong id)
{ for(int i=0;i<ArraySize(g_records);i++) if(g_records[i].id==id) return i; return -1; }
bool RecoverPosition(const ulong ticket);
bool PositionAlive(const ulong id);
int PendingDealIndex(const ulong ticket)
{ for(int i=0;i<ArraySize(g_pending_deals);i++) if(g_pending_deals[i]==ticket) return i; return -1; }
void QueuePendingDeal(const ulong ticket)
{
   if(ticket==0 || PendingDealIndex(ticket)>=0) return;
   int n=ArraySize(g_pending_deals); ArrayResize(g_pending_deals,n+1); g_pending_deals[n]=ticket;
   Save("D"+(string)ticket,(double)ORB_ReconciliationClockMs()); GlobalVariablesFlush();
}
void RemovePendingDeal(const int index)
{
   if(index<0 || index>=ArraySize(g_pending_deals)) return;
   string key=Key("D"+(string)g_pending_deals[index]);
   if(GlobalVariableCheck(key)) GlobalVariableDel(key);
   for(int i=index;i<ArraySize(g_pending_deals)-1;i++) g_pending_deals[i]=g_pending_deals[i+1];
   ArrayResize(g_pending_deals,ArraySize(g_pending_deals)-1);
   GlobalVariablesFlush();
}
void LoadPendingDeals()
{
   ArrayResize(g_pending_deals,0);
   string root=Key("D");
   for(int i=GlobalVariablesTotal()-1;i>=0;i--)
   {
      string name=GlobalVariableName(i);
      if(StringFind(name,root)!=0) continue;
      long value=StringToInteger(StringSubstr(name,StringLen(root)));
      if(value<=0 || PendingDealIndex((ulong)value)>=0) continue;
      int n=ArraySize(g_pending_deals); ArrayResize(g_pending_deals,n+1); g_pending_deals[n]=(ulong)value;
   }
}
int SelectedHistoryDealIndex(const ulong ticket)
{
   int total=HistoryDealsTotal();
   for(int i=0;i<total;i++) if(HistoryDealGetTicket(i)==ticket) return i;
   return -1;
}
void SortPendingDealsByHistoryTime()
{
   for(int i=0;i<ArraySize(g_pending_deals)-1;i++)
      for(int j=i+1;j<ArraySize(g_pending_deals);j++)
      {
         double ti=1.0e30,tj=1.0e30; long value=0;
         int si=SelectedHistoryDealIndex(g_pending_deals[i]);
         if(si>=0 && HistoryDealGetInteger(g_pending_deals[i],DEAL_TIME_MSC,value)) ti=(double)value;
         int sj=SelectedHistoryDealIndex(g_pending_deals[j]);
         if(sj>=0 && HistoryDealGetInteger(g_pending_deals[j],DEAL_TIME_MSC,value)) tj=(double)value;
         if(tj<ti || (tj==ti && g_pending_deals[j]<g_pending_deals[i]))
         { ulong tmp=g_pending_deals[i]; g_pending_deals[i]=g_pending_deals[j]; g_pending_deals[j]=tmp; }
      }
}
bool NotifyPendingDeal(const ulong ticket,const int r,const ulong id,const ENUM_DEAL_ENTRY entry,const ENUM_DEAL_TYPE side)
{
   if(Saved("N"+(string)ticket)>0) return true;
   if(r<0) return false;
   bool alive=PositionAlive(id);
   if(alive)
   {
      bool recovered=false;
      for(int i=0;i<PositionsTotal();i++)
      {
         ulong position_ticket=PositionGetTicket(i);
         if(position_ticket>0 && ManagedSelected() && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id)
            recovered=RecoverPosition(position_ticket);
      }
      if(!recovered) return false;
   }
   else if((entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_INOUT) && g_records[r].closed==0)
      return false;
   double fill=0,volume=0,sl=0,tp=0;
   if(!HistoryDealGetDouble(ticket,DEAL_PRICE,fill) || !HistoryDealGetDouble(ticket,DEAL_VOLUME,volume) ||
      !HistoryOrderGetDouble(g_records[r].order,ORDER_SL,sl) || !HistoryOrderGetDouble(g_records[r].order,ORDER_TP,tp))
      return false;
   string action=(entry==DEAL_ENTRY_IN ? "OPEN " : (alive ? "PARTIAL CLOSE " : "CLOSE "));
   bool long_position=(entry==DEAL_ENTRY_IN ? side==DEAL_TYPE_BUY : side==DEAL_TYPE_SELL);
   string message=StringFormat("ORB %s %s%s entry=%s fill=%s SL=%s TP=%s lots=%.8f",_Symbol,action,
      long_position ? "LONG" : "SHORT",DoubleToString(g_records[r].entry_price,_Digits),
      DoubleToString(fill,_Digits),DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),volume);
   Save("N"+(string)ticket,1); GlobalVariablesFlush();
   Notify(message);
   return true;
}
bool ReconcilePendingDeals()
{
   g_reconciliation_waiting=false;
   SortPendingDealsByHistoryTime();
   bool pending=false;
   for(int i=ArraySize(g_pending_deals)-1;i>=0;i--)
   {
      ulong ticket=g_pending_deals[i];
      int selected=SelectedHistoryDealIndex(ticket);
      if(selected<0) { pending=true; continue; }
      ulong deal=HistoryDealGetTicket(selected);
      string symbol=""; long magic=0,position_value=0,entry_value=0,type_value=0;
      if(!HistoryDealGetString(deal,DEAL_SYMBOL,symbol) ||
         !HistoryDealGetInteger(deal,DEAL_MAGIC,magic) ||
         !HistoryDealGetInteger(deal,DEAL_POSITION_ID,position_value) ||
         !HistoryDealGetInteger(deal,DEAL_ENTRY,entry_value) ||
         !HistoryDealGetInteger(deal,DEAL_TYPE,type_value))
      { pending=true; continue; }
      ulong id=(ulong)position_value;
      int r=RecordIndex(id);
      if(symbol!=_Symbol || (magic!=(long)InpMagic && r<0))
      { RemovePendingDeal(i); continue; }
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)entry_value;
      ENUM_DEAL_TYPE type=(ENUM_DEAL_TYPE)type_value;
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL)
      { RemovePendingDeal(i); continue; }
      double deal_price=0,deal_volume=0,deal_profit=0,deal_swap=0,deal_commission=0,deal_fee=0;
      long deal_time_msc=0;
      double original_sl=0,original_tp=0;
      if(!HistoryDealGetDouble(deal,DEAL_PRICE,deal_price) ||
         !HistoryDealGetDouble(deal,DEAL_VOLUME,deal_volume) ||
         !HistoryDealGetDouble(deal,DEAL_PROFIT,deal_profit) ||
         !HistoryDealGetDouble(deal,DEAL_SWAP,deal_swap) ||
         !HistoryDealGetDouble(deal,DEAL_COMMISSION,deal_commission) ||
         !HistoryDealGetDouble(deal,DEAL_FEE,deal_fee) ||
         !HistoryDealGetInteger(deal,DEAL_TIME_MSC,deal_time_msc) ||
         deal_price<=0 || deal_volume<=0 || deal_time_msc<=0)
      { pending=true; continue; }
      if(r<0) { pending=true; continue; }
      if(!HistoryOrderGetDouble(g_records[r].order,ORDER_SL,original_sl) ||
         !HistoryOrderGetDouble(g_records[r].order,ORDER_TP,original_tp))
      { pending=true; continue; }
      if((entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_INOUT) && original_sl<=0)
      {
         pending=true; continue;
      }
      if(PositionAlive(id))
      {
         bool recovered=false;
         for(int p=0;p<PositionsTotal();p++)
         {
            ulong position_ticket=PositionGetTicket(p);
            if(position_ticket>0 && ManagedSelected() && (ulong)PositionGetInteger(POSITION_IDENTIFIER)==id)
               recovered=RecoverPosition(position_ticket);
         }
         if(!recovered) { pending=true; continue; }
      }
      else if((entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_INOUT) && g_records[r].closed==0)
      { pending=true; continue; }
   }
   if(pending)
   {
      g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false;
      return false;
   }
   // Send alerts only after every queued owned event is reconciled. Time-sort
   // keeps delayed OPEN/CLOSE notifications in the same order as the deals.
   for(int i=0;i<ArraySize(g_pending_deals);)
   {
      ulong ticket=g_pending_deals[i];
      int selected=SelectedHistoryDealIndex(ticket);
      if(selected<0) { pending=true; i++; continue; }
      ulong deal=HistoryDealGetTicket(selected);
      long position_value=0,entry_value=0,type_value=0;
      if(!HistoryDealGetInteger(deal,DEAL_POSITION_ID,position_value) ||
         !HistoryDealGetInteger(deal,DEAL_ENTRY,entry_value) ||
         !HistoryDealGetInteger(deal,DEAL_TYPE,type_value))
      { pending=true; i++; continue; }
      ulong id=(ulong)position_value; int r=RecordIndex(id);
      if(r<0 || !NotifyPendingDeal(ticket,r,id,(ENUM_DEAL_ENTRY)entry_value,(ENUM_DEAL_TYPE)type_value))
      { pending=true; i++; continue; }
      RemovePendingDeal(i);
   }
   if(pending)
   {
      g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false;
      return false;
   }
   return true;
}
bool HistoryRefreshDue(const ulong now_ms)
{
   return g_last_history_attempt_ms==0 || now_ms<g_last_history_attempt_ms ||
          now_ms-g_last_history_attempt_ms>=g_history_retry_delay_ms;
}
bool RefreshAndReconcile(const datetime now,const bool force=false)
{
   ulong tick_ms=ORB_ReconciliationClockMs();
   if(!force && !HistoryRefreshDue(tick_ms))
   {
      if(ArraySize(g_pending_deals)>0)
      { g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false; }
      return false;
   }
   bool selected=RefreshHistory(now);
   g_last_history_attempt_ms=ORB_ReconciliationClockMs();
   if(!selected)
   {
      g_history_retry_delay_ms=(ulong)MathMin((double)g_history_retry_delay_ms*2.0,5000.0);
      if(ArraySize(g_pending_deals)>0)
      { g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false; }
      return false;
   }
   bool reconciled=ReconcilePendingDeals();
   if(reconciled)
   {
      g_history_retry_delay_ms=500;
      if(g_history_limit_streak>0 && !g_halt)
      {
         g_halt=true; g_halt_cause=HALT_CONSECUTIVE;
         Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),g_halt_cause); GlobalVariablesFlush();
         Log(0,StringFormat("CONSECUTIVE LOSS LIMIT: streak=%d threshold=%d; halt until next broker day",g_history_limit_streak,InpMaxConsecutiveLosses));
      }
   }
   else g_history_retry_delay_ms=(ulong)MathMin((double)g_history_retry_delay_ms*2.0,5000.0);
   return reconciled;
}

bool HistoryReadFailed(const string stage)
{
   g_history_ok=false; g_dirty=true;
   Log(0,"History snapshot incomplete at "+stage+": previous ledger retained; entries blocked");
   return false;
}
int SnapshotRecordIndex(TradeRecord &records[],const ulong id)
{ for(int i=0;i<ArraySize(records);i++) if(records[i].id==id) return i; return -1; }
bool RefreshHistory(const datetime now)
{
   if(!HistorySelect(0,now)) return HistoryReadFailed("selection");
   TradeRecord records[];
   double realized=0;
   int streak=0,limit_streak=0;
   int total=HistoryDealsTotal();
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      string symbol=""; long magic=0,entry_value=0,type_value=0;
      if(d==0 || !HistoryDealGetString(d,DEAL_SYMBOL,symbol)) return HistoryReadFailed("deal symbol");
      if(symbol!=_Symbol) continue;
      if(!HistoryDealGetInteger(d,DEAL_MAGIC,magic)) return HistoryReadFailed("deal magic");
      if((ulong)magic!=InpMagic) continue;
      if(!HistoryDealGetInteger(d,DEAL_ENTRY,entry_value) || !HistoryDealGetInteger(d,DEAL_TYPE,type_value))
         return HistoryReadFailed("entry type");
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)entry_value;
      ENUM_DEAL_TYPE type=(ENUM_DEAL_TYPE)type_value;
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) continue;
      if(entry!=DEAL_ENTRY_IN && entry!=DEAL_ENTRY_INOUT) continue;
      long id_value=0,order_value=0,opened_value=0;
      string tag="";
      if(!HistoryDealGetInteger(d,DEAL_POSITION_ID,id_value) || id_value<=0 ||
         !HistoryDealGetInteger(d,DEAL_ORDER,order_value) || order_value<=0 ||
         !HistoryDealGetInteger(d,DEAL_TIME,opened_value) || opened_value<=0 ||
         !HistoryDealGetString(d,DEAL_COMMENT,tag)) return HistoryReadFailed("entry identity");
      ulong id=(ulong)id_value;
      if(SnapshotRecordIndex(records,id)>=0) continue;
      if(StringFind(tag,"ORB|")!=0 && !HistoryOrderGetString((ulong)order_value,ORDER_COMMENT,tag))
         return HistoryReadFailed("entry order comment");
      int n=ArraySize(records);
      if(ArrayResize(records,n+1)!=n+1) return HistoryReadFailed("entry allocation");
      ZeroMemory(records[n]);
      records[n].id=id; records[n].order=(ulong)order_value;
      records[n].opened=(datetime)opened_value; records[n].tag=tag;
   }
   for(int i=0;i<total;i++)
   {
      ulong d=HistoryDealGetTicket(i);
      long id_value=0;
      if(d==0 || !HistoryDealGetInteger(d,DEAL_POSITION_ID,id_value)) return HistoryReadFailed("deal position");
      int n=SnapshotRecordIndex(records,(ulong)id_value);
      if(n<0) continue; // Include manual/broker closing deals of an owned position.
      double profit=0,swap=0,commission=0,fee=0,volume=0,price=0;
      long time_value=0,entry_value=0;
      if(!HistoryDealGetDouble(d,DEAL_PROFIT,profit) || !MathIsValidNumber(profit) ||
         !HistoryDealGetDouble(d,DEAL_SWAP,swap) || !MathIsValidNumber(swap) ||
         !HistoryDealGetDouble(d,DEAL_COMMISSION,commission) || !MathIsValidNumber(commission) ||
         !HistoryDealGetDouble(d,DEAL_FEE,fee) || !MathIsValidNumber(fee) ||
         !HistoryDealGetInteger(d,DEAL_TIME,time_value) || time_value<=0 ||
         !HistoryDealGetInteger(d,DEAL_ENTRY,entry_value)) return HistoryReadFailed("owned deal values");
      double money=profit+swap+commission+fee;
      if(!MathIsValidNumber(money)) return HistoryReadFailed("owned deal total");
      records[n].net+=money;
      datetime t=(datetime)time_value;
      if(t>=g_day) realized+=money;
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)entry_value;
      if(entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY)
      {
         if(!HistoryDealGetDouble(d,DEAL_VOLUME,volume) || !MathIsValidNumber(volume) || volume<=0)
            return HistoryReadFailed("owned deal volume");
      }
      if(entry==DEAL_ENTRY_IN)
      {
         if(!HistoryDealGetDouble(d,DEAL_PRICE,price) || !MathIsValidNumber(price) || price<=0)
            return HistoryReadFailed("entry price");
         records[n].vin+=volume;
         records[n].entry_price+=price*volume;
      }
      if(entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY)
      { records[n].vout+=volume; records[n].closed=(datetime)MathMax((double)records[n].closed,(double)t); }
   }
   for(int i=0;i<ArraySize(records);i++)
   {
      if(records[i].vin>0) records[i].entry_price/=records[i].vin;
      if(!MathIsValidNumber(records[i].net) || !MathIsValidNumber(records[i].entry_price) ||
         !MathIsValidNumber(records[i].vin) || !MathIsValidNumber(records[i].vout))
         return HistoryReadFailed("record totals");
   }
   if(!MathIsValidNumber(realized)) return HistoryReadFailed("realized total");
   // Sort completed round trips by final close time, including partial-close P&L.
   datetime times[]; double profits[]; int count=0;
   for(int i=0;i<ArraySize(records);i++)
   {
      if(records[i].closed<g_day || PositionAlive(records[i].id)) continue;
      if(ArrayResize(times,count+1)!=count+1 || ArrayResize(profits,count+1)!=count+1)
         return HistoryReadFailed("streak allocation");
      int j=count;
      while(j>0 && times[j-1]>records[i].closed)
      { times[j]=times[j-1]; profits[j]=profits[j-1]; j--; }
      times[j]=records[i].closed; profits[j]=records[i].net; count++;
   }
   for(int i=0;i<count;i++)
   {
      if(profits[i]<-0.0000001) streak++; else streak=0;
      if(streak>=InpMaxConsecutiveLosses && limit_streak==0) limit_streak=streak;
   }
   // Swap only after every required read and calculation succeeded. A failed
   // snapshot cannot erase the previous ledger or persist an incorrect halt.
   if(!ArraySwap(g_records,records)) return HistoryReadFailed("ledger commit");
   g_realized=realized; g_streak=streak; g_history_limit_streak=limit_streak;
   g_history_ok=true; g_dirty=false; return true;
}



void Check(const bool pass,const string label){checks++;if(!pass)failures++;Print("HISTORY_SNAPSHOT_",pass?"PASS ":"FAIL ",label);}
void Reset(){ArrayResize(g_records,0);ArrayResize(fake_deals,0);ArrayResize(fake_keys,0);ArrayResize(fake_values,0);ArrayResize(g_pending_deals,0);ArrayResize(notifications,0);g_streak=0;g_realized=0;g_halt=false;g_halt_cause=0;g_history_limit_streak=0;g_dirty=true;g_history_ok=false;g_reconciliation_waiting=false;g_last_history_attempt_ms=0;g_history_retry_delay_ms=500;fake_profit_failure=0;fake_select_ok=true;fake_selected=false;fake_position_alive=false;fake_recover_ok=true;fake_order_ready=true;fake_clock=1000;notifies=0;recoveries=0;}
void AddDeal(const ulong ticket,const ulong id,const long entry,const double profit,const double commission,const int second){int n=ArraySize(fake_deals);ArrayResize(fake_deals,n+1);ZeroMemory(fake_deals[n]);fake_deals[n].ticket=ticket;fake_deals[n].id=id;fake_deals[n].order=id;fake_deals[n].magic=(long)InpMagic;fake_deals[n].entry=entry;fake_deals[n].type=entry==DEAL_ENTRY_IN?DEAL_TYPE_BUY:DEAL_TYPE_SELL;fake_deals[n].time=g_day+second;fake_deals[n].symbol=_Symbol;fake_deals[n].comment="ORB|0|20250725";fake_deals[n].profit=profit;fake_deals[n].commission=commission;fake_deals[n].volume=0.01;fake_deals[n].price=1.10;}
void ClosedTrades(){AddDeal(1,11,DEAL_ENTRY_IN,0,0,1);AddDeal(2,11,DEAL_ENTRY_OUT,-4,0,2);AddDeal(3,22,DEAL_ENTRY_IN,0,0,3);AddDeal(4,22,DEAL_ENTRY_OUT,-5,0,4);AddDeal(5,33,DEAL_ENTRY_IN,0,0,5);AddDeal(6,33,DEAL_ENTRY_OUT,5,-1,6);}
int OnInit(){
 Reset();ClosedTrades();ArrayResize(g_records,1);ZeroMemory(g_records[0]);g_records[0].id=999;g_records[0].net=12;g_realized=12;g_streak=1;fake_profit_failure=6;
 Check(!RefreshAndReconcile(g_day+100,true),"winning profit getter failure rejects snapshot");
 Check(ArraySize(g_records)==1&&g_records[0].id==999&&g_records[0].net==12&&g_realized==12&&g_streak==1,"failed snapshot preserves prior ledger and streak");
 Check(!g_halt&&Saved("H20250725")==0&&g_dirty&&!g_history_ok,"failed winning getter cannot persist false loss halt");
 fake_profit_failure=0;fake_clock=2000;
 Check(RefreshAndReconcile(g_day+100,true),"next complete snapshot reconciles");
 Check(ArraySize(g_records)==3&&MathAbs(g_realized+5)<1e-8&&g_streak==0&&!g_halt,"retry commits actual net and winning streak reset");
 Reset();ClosedTrades();fake_deals[5].profit=-5;QueuePendingDeal(99999);
 Check(!RefreshAndReconcile(g_day+100,true)&&!g_halt,"complete losses cannot commit halt before missing queued close reconciles");
 RemovePendingDeal(PendingDealIndex(99999));fake_clock=2000;
 Check(RefreshAndReconcile(g_day+100,true)&&g_halt&&Saved("H20250725")==1,"validated three-loss snapshot persists real halt");
 Reset();AddDeal(100,77,DEAL_ENTRY_IN,0,0,1);fake_position_alive=true;fake_recover_ok=false;QueuePendingDeal(100);
 Check(!RefreshAndReconcile(g_day+100,true)&&notifies==0&&ArraySize(g_pending_deals)==1,"entry stays queued until actual recovery succeeds");
 fake_recover_ok=true;fake_order_ready=false;fake_clock=2000;
 Check(!RefreshAndReconcile(g_day+100,true)&&notifies==0,"visible entry waits for original order stop history");
 fake_order_ready=true;fake_clock=3000;
 Check(RefreshAndReconcile(g_day+100,true)&&notifies==1&&ArraySize(g_pending_deals)==0,"late entry recovers and emits OPEN once");
 QueuePendingDeal(100);fake_clock=4000;
 Check(RefreshAndReconcile(g_day+100,true)&&notifies==1,"repeated deal notification is idempotent");
 Reset();AddDeal(100,77,DEAL_ENTRY_IN,0,0,1);AddDeal(101,77,DEAL_ENTRY_OUT,-3,0,2);QueuePendingDeal(101);QueuePendingDeal(100);ArrayResize(g_pending_deals,0);LoadPendingDeals();
 Check(ArraySize(g_pending_deals)==2,"pending tickets restore from persisted names");
 Check(RefreshAndReconcile(g_day+100,true)&&notifies==2&&StringFind(notifications[0],"OPEN")>=0&&StringFind(notifications[1],"CLOSE")>=0,"restored entry and close replay chronologically");
 Reset();AddDeal(100,77,DEAL_ENTRY_IN,0,0,1);fake_deals[0].magic=999;QueuePendingDeal(100);
 Check(RefreshAndReconcile(g_day+100,true)&&ArraySize(g_pending_deals)==0&&notifies==0,"unowned same-symbol event is discarded");
 Reset();QueuePendingDeal(999);RefreshAndReconcile(g_day+100,true);ulong last=g_last_history_attempt_ms;fake_clock=last+g_history_retry_delay_ms-1;
 Check(!HistoryRefreshDue(fake_clock),"adaptive retry waits until scheduled clock");fake_clock++;
 Check(HistoryRefreshDue(fake_clock),"adaptive retry becomes due at boundary");
 Print("HISTORY_SNAPSHOT_RESULT ",checks," checks; failures=",failures);ExpertRemove();return INIT_SUCCEEDED;
}
void OnTick(){}
