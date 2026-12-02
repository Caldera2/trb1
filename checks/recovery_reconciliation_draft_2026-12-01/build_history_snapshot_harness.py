"""Extract the candidate's real ledger and queue functions into a no-order MQL harness."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
source_path = HERE / 'ORB_EA_reconciliation_queue_draft.mq5'
source = source_path.read_text(encoding='utf-8')
queue = source[source.index('int RecordIndex('):source.index('bool PositionAlive(const ulong id)\n{')]
ledger = source[source.index('bool HistoryReadFailed('):source.index('void ClearDisabledDailyHalt()')]
header = r'''#property strict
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
'''
tests = r'''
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
'''
path = HERE / 'HistorySnapshot_Queue_NoSend_Test.mq5'
path.write_text(header + '\n' + queue + '\n' + ledger + '\n' + tests, encoding='utf-8')
manifest = {'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
            'harness_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'extracted_functions': ['queue and reconciliation functions', 'RefreshHistory and checked ledger helpers'],
            'stubs': ['history API', 'terminal globals', 'position access', 'RecoverPosition', 'Notify', 'clock'],
            'scope': 'compiled native MQL harness; no trade API; must be run separately in a dedicated tester',
            'runtime_status': 'UNRUN'}
(HERE / 'history_snapshot_harness_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
print(json.dumps(manifest, indent=2))
