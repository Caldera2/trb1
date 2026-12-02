#property strict
// The production functions under test are extracted from the isolated draft;
// mock account data, timers and Sample do not access an account or write a file.
bool g_ready=false,g_waiting=false,g_stopped=false;long g_account=0;string g_server="",g_currency="",g_filename="fake.csv";double g_peak=0;
long fake_account=0;string fake_server="",fake_currency="";bool fake_timer_ok=true,fake_timer_active=false,fake_sample_ok=true,fake_tester=false;int samples=0,checks=0,failures=0;
long FakeAccountInteger(const ENUM_ACCOUNT_INFO_INTEGER p){return fake_account;}
string FakeAccountString(const ENUM_ACCOUNT_INFO_STRING p){return p==ACCOUNT_SERVER?fake_server:fake_currency;}
long FakeMql(const ENUM_MQL_INFO_INTEGER p){return fake_tester?1:0;}
bool FakeSetTimer(const int n){fake_timer_active=fake_timer_ok;return fake_timer_ok;}
void FakeKillTimer(){fake_timer_active=false;}
string FakeTerminal(const ENUM_TERMINAL_INFO_STRING p){return "isolated";}
void CloseOutput(){}
bool Error(const string message){return false;}
string Stamp(const datetime n){return "mock";}
bool FakeSample(){samples++;return fake_sample_ok && fake_account==g_account && fake_server==g_server && fake_currency==g_currency;}
#define AccountInfoInteger FakeAccountInteger
#define AccountInfoString FakeAccountString
#define MQLInfoInteger FakeMql
#define EventSetTimer FakeSetTimer
#define EventKillTimer FakeKillTimer
#define TerminalInfoString FakeTerminal
#define Sample FakeSample
bool PlainField(const string value)
{
   return StringLen(value)>0 && StringFind(value,",")<0 && StringFind(value,"\r")<0 &&
          StringFind(value,"\n")<0 && StringFind(value,"\"")<0;
}

int StartWhenIdentityReady()
{
   long account=AccountInfoInteger(ACCOUNT_LOGIN);
   string server=AccountInfoString(ACCOUNT_SERVER),currency=AccountInfoString(ACCOUNT_CURRENCY);
   if(account<=0 || StringLen(server)==0 || StringLen(currency)==0)
   {
      if(!g_waiting) Print("EQUITY_LOGGER waiting for account identity; will retry on timer");
      g_waiting=true;
      return 0;
   }
   if(!PlainField(server) || !PlainField(currency))
   { Error("account identity contains CSV delimiters"); return -1; }
   g_account=account; g_server=server; g_currency=currency;
   Print("EQUITY_LOGGER init account=",g_account," server=",g_server," currency=",g_currency,
         " UTC=",Stamp(TimeGMT())," broker=",Stamp(TimeTradeServer())," interval_seconds=60");
   if(!Sample()) { CloseOutput(); return -1; }
   g_waiting=false; g_ready=true;
   Print("EQUITY_LOGGER ready path=",TerminalInfoString(TERMINAL_DATA_PATH),"\\MQL5\\Files\\",g_filename,
         " peak=",DoubleToString(g_peak,8)," monitoring_only=true");
   return 1;
}

int LoggerInit()
{
   // TimeGMT is simulated server time in the tester; do not present it as live UTC.
   if(MQLInfoInteger(MQL_TESTER)!=0) { Error("live account logger; tester UTC is simulated"); return INIT_FAILED; }
   ResetLastError();
   if(!EventSetTimer(60)) { Error("cannot start 60-second timer"); return INIT_FAILED; }
   if(StartWhenIdentityReady()<0) { EventKillTimer(); CloseOutput(); return INIT_FAILED; }
   return INIT_SUCCEEDED;
}

void LoggerTimer()
{
   if(g_stopped) return;
   if(!g_ready)
   {
      if(StartWhenIdentityReady()<0)
      {
         g_stopped=true; EventKillTimer(); CloseOutput();
         Print("EQUITY_LOGGER startup stopped after error; investigate and reload");
      }
      return;
   }
   if(!Sample())
   {
      g_ready=false; g_stopped=true;
      EventKillTimer();
      CloseOutput();
      Print("EQUITY_LOGGER sampling stopped after error; account/other programs unchanged; investigate and reload");
   }
}


void Check(const bool pass,const string label){checks++;if(!pass)failures++;Print("LOGGER_",pass?"PASS ":"FAIL ",label);}
void ResetCase(){g_ready=false;g_waiting=false;g_stopped=false;g_account=0;g_server="";g_currency="";fake_account=0;fake_server="";fake_currency="";fake_timer_ok=true;fake_timer_active=false;fake_sample_ok=true;fake_tester=false;samples=0;}
void SetIdentity(){fake_account=123;fake_server="Demo";fake_currency="USD";}
int OnInit(){
 ResetCase();fake_account=123;fake_server="Demo";Check(LoggerInit()==INIT_SUCCEEDED && g_waiting && fake_timer_active && !g_ready && samples==0,"wait on missing startup currency");
 LoggerTimer();Check(!g_ready && samples==0 && fake_timer_active,"continue waiting without sampling");
 fake_currency="USD";LoggerTimer();Check(g_ready && !g_waiting && samples==1 && fake_timer_active,"recover after identity available");
 LoggerTimer();Check(g_ready && samples==2,"subsequent sample runs");
 ResetCase();SetIdentity();Check(LoggerInit()==INIT_SUCCEEDED && g_ready && samples==1,"ready identity starts immediately");
 ResetCase();SetIdentity();fake_server="bad,server";Check(LoggerInit()==INIT_FAILED && !fake_timer_active && samples==0,"invalid identity fails closed");
 ResetCase();LoggerInit();SetIdentity();fake_currency="bad,currency";LoggerTimer();Check(g_stopped && !fake_timer_active && samples==0,"invalid later identity stops logger");
 ResetCase();SetIdentity();fake_sample_ok=false;Check(LoggerInit()==INIT_FAILED && !fake_timer_active,"initial sample failure stops logger");
 ResetCase();SetIdentity();LoggerInit();fake_sample_ok=false;LoggerTimer();Check(g_stopped && !g_ready && !fake_timer_active,"sample failure stops logger");
 int before=samples;fake_sample_ok=true;LoggerTimer();Check(samples==before && !g_ready,"queued timer cannot restart stopped logger");
 ResetCase();SetIdentity();fake_timer_ok=false;Check(LoggerInit()==INIT_FAILED && samples==0,"timer setup failure fails closed");
 ResetCase();SetIdentity();fake_tester=true;Check(LoggerInit()==INIT_FAILED && !fake_timer_active,"live logger rejects actual tester mode");
 ResetCase();SetIdentity();LoggerInit();fake_account=456;LoggerTimer();Check(g_stopped && !fake_timer_active,"identity change stops sampling");
 Print("LOGGER_RESULT ",checks," checks; failures=",failures);ExpertRemove();return INIT_SUCCEEDED;
}
void OnTick(){}
