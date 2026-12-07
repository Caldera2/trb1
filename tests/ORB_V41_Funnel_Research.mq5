// Shadow-only formation observer. The build injects this hook at V3Emit's entry.
int formation_file=INVALID_HANDLE;
void V41Formation(const int model,const int slot,const int direction,
                  const datetime origin,const datetime decision)
{
   if(formation_file!=INVALID_HANDLE) FileWrite(formation_file,model,slot,direction,(long)origin,(long)decision);
}
#define OnInit FrozenOnInit
#define OnTick FrozenOnTick
#define OnDeinit FrozenOnDeinit
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit

input long InpV41FromMsc=0;
input long InpV41ToMsc=0;
bool audit_initialized=false;

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      InpEntryModel!=ENTRY_V3 || InpV3AllowDemo || !InpV32JournalTrace ||
      InpV32ShadowMask!=((1<<V3_MODEL_COUNT)-1) || InpV32RestrictedMask!=0 ||
      InpV32ValidatedCells!="" || InpV31Fault!=0 || InpV31ResearchCase!=0 ||
      InpV32ResearchCase!=0 || InpV33ExitCase!=0 || InpV3JournalRun=="" ||
      InpV41FromMsc<=0 || InpV41FromMsc>=InpV41ToMsc || InpV41ToMsc>(long)D'2026.12.01'*1000)
      return INIT_PARAMETERS_INCORRECT;
   int code=FrozenOnInit();
   if(code!=INIT_SUCCEEDED) return code;
   audit_initialized=true;
   formation_file=FileOpen("V41Formations_"+InpV3JournalRun+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(formation_file==INVALID_HANDLE) return INIT_FAILED;
   FileWrite(formation_file,"model_index","slot","direction","origin","decision");
   return INIT_SUCCEEDED;
}
void OnTick()
{
   MqlTick quote={};
   if(SymbolInfoTick(_Symbol,quote) && quote.time_msc>=InpV41FromMsc && quote.time_msc<InpV41ToMsc)
      FrozenOnTick();
}
void OnDeinit(const int reason)
{
   if(formation_file!=INVALID_HANDLE) FileClose(formation_file);
   if(audit_initialized) FrozenOnDeinit(reason);
}
