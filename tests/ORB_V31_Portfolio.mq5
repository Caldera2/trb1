// Uses simulated broker orders on both symbols. Chart attachment is rejected.
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

input string InpPortfolioPeer="GBPUSD";
int checks=0,failures=0;
bool ran=false;

void Check(const bool result,const string message)
{
   checks++;
   if(!result) failures++;
   Print(result ? "PASS " : "FAIL ",message);
}
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || InpPortfolioPeer==_Symbol ||
      InpV3PortfolioPositions!=3 || !SymbolSelect(InpPortfolioPeer,true)) return INIT_FAILED;
   if(EA_OnInit()!=INIT_SUCCEEDED) return INIT_FAILED;
   g_v3_account="Fixture."+g_prefix;
   return INIT_SUCCEEDED;
}
bool Place(const string symbol,const MqlTick &tick)
{
   if(!g_trade.SetTypeFillingBySymbol(symbol)) return false;
   int digits=(int)SymbolInfoInteger(symbol,SYMBOL_DIGITS);
   double point=SymbolInfoDouble(symbol,SYMBOL_POINT);
   double price=NormalizeDouble(tick.ask-100*point,digits);
   return g_trade.BuyLimit(0.01,price,symbol,NormalizeDouble(price-150*point,digits),
                          NormalizeDouble(price+200*point,digits),ORDER_TIME_GTC,0,"V31 fixture") &&
          (TradeDone() || g_trade.ResultRetcode()==TRADE_RETCODE_PLACED) && g_trade.ResultOrder()>0;
}
void OnTick()
{
   if(ran) return;
   MqlTick main={},peer={};
   if(!SymbolInfoTick(_Symbol,main) || !SymbolInfoTick(InpPortfolioPeer,peer) || main.bid<=0 || peer.bid<=0)
      return;
   ran=true;
   string first_chart=g_prefix;
   bool held=V3TryLock();
   Check(held,"first chart acquires shared lock");
   if(held)
   {
      Check(V3BeginIntent(811),"first chart retains an ambiguous reservation");
      g_prefix="FixturePeer."+first_chart;
      Check(!V3TryLock() && V3AccountValue("Intent")>0,"second chart cannot bypass first chart reservation");
      g_prefix=first_chart;
      V3ClearIntent();
      V3Unlock();
      Check(V3AccountValue("Intent")==0,"confirmed reconciliation releases both charts");
   }
   Check(Place(_Symbol,main),"protected pending on primary symbol");
   Check(Place(InpPortfolioPeer,peer),"separate symbol has simultaneous pending exposure");
   double point=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
   Check(OrdersTotal()==2,"native account contains both pending orders");
   Check(V3PortfolioAllowed(1,main.ask,main.ask-150*point,0.01),"small third risk remains within portfolio limits");
   Check(!V3PortfolioAllowed(1,main.ask,main.ask-150*point,1.0),"aggregate risk rejects excessive proposed exposure");
   Check(Place(_Symbol,main),"fixture places the third pending order");
   Check(!V3PortfolioAllowed(1,main.ask,main.ask-150*point,0.01),"existing pending count blocks a fourth order");
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong ticket=OrderGetTicket(i);
      if(ticket>0 && (ulong)OrderGetInteger(ORDER_MAGIC)==InpMagic) g_trade.OrderDelete(ticket);
   }
   Check(OrdersTotal()==0,"fixture cancelled all simulated risk");
   PrintFormat("TRB1_V31_PORTFOLIO checks=%d failures=%d",checks,failures);
}
void OnDeinit(const int reason)
{
   if(!ran) Print("TRB1_V31_PORTFOLIO never received both quotes");
   GlobalVariablesDeleteAll(g_v3_account);
   EA_OnDeinit(reason);
}
