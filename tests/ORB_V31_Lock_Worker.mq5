// No orders. Each instance runs on its own symbol and chart.
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots 1
#property indicator_type1 DRAW_NONE
input string InpFixtureNamespace="";
input string InpFixtureSlot="";
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

double fixture_buffer[];
bool owner=false;

int OnInit()
{
   if(StringFind(InpFixtureNamespace,"TRB1_Fixture_")!=0 || InpFixtureSlot=="")
      return INIT_PARAMETERS_INCORRECT;
   SetIndexBuffer(0,fixture_buffer,INDICATOR_DATA);
   g_v3_account=InpFixtureNamespace;
   owner=V3TryLock();
   V3Save(g_v3_account+InpFixtureSlot,owner ? 1 : -1);
   return INIT_SUCCEEDED;
}
int OnCalculate(const int total,const int previous,const int start,const double &price[])
{ return total; }
void OnDeinit(const int reason)
{
   if(owner) V3Unlock();
}
