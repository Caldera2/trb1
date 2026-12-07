// Exercises native pending orders on EURUSD and XAGUSD from an XAUUSD tester chart.
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

int checks=0,failures=0;
bool tested=false;
void Check(const bool passed,const string label)
{
   checks++;
   if(!passed) failures++;
   Print(passed ? "PASS " : "FAIL ",label);
}
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || !V32Metal(_Symbol) ||
      !SymbolSelect("EURUSD",true) || !SymbolSelect("XAGUSD",true)) return INIT_FAILED;
   return EA_OnInit();
}
bool FixtureOrder(const string symbol,const MqlTick &tick,const int stop_points)
{
   if(!g_trade.SetTypeFillingBySymbol(symbol)) return false;
   int digits=(int)SymbolInfoInteger(symbol,SYMBOL_DIGITS);
   double point=SymbolInfoDouble(symbol,SYMBOL_POINT);
   double amount=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN);
   double price=NormalizeDouble(tick.ask-250*point,digits);
   bool sent=g_trade.BuyLimit(amount,price,symbol,NormalizeDouble(price-stop_points*point,digits),
                              NormalizeDouble(price+200*point,digits),ORDER_TIME_GTC,0,"V32 mixed");
   return sent && (TradeDone() || g_trade.ResultRetcode()==TRADE_RETCODE_PLACED) && g_trade.ResultOrder()>0;
}
void OnTick()
{
   if(tested) return;
   MqlTick gold={},silver={},forex={};
   if(!SymbolInfoTick(_Symbol,gold) || !SymbolInfoTick("XAGUSD",silver) || !SymbolInfoTick("EURUSD",forex) ||
      gold.bid<=0 || silver.bid<=0 || forex.bid<=0) return;
   tested=true;
   Check(V32Metal(_Symbol) && V32Metal("XAGUSD") && !V32Metal("EURUSD"),"native base currencies classify metals");
   Check(FixtureOrder("EURUSD",forex,100),"native EURUSD pending order");
   Check(FixtureOrder("XAGUSD",silver,50),"native XAGUSD pending order");
   Check(OrdersTotal()==2,"forex and silver pending simultaneously");
   double loss_gold=0,loss_silver=0,minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   Check(OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,minimum,gold.ask,gold.ask-1,loss_gold) &&
         OrderCalcProfit(ORDER_TYPE_BUY,"XAGUSD",SymbolInfoDouble("XAGUSD",SYMBOL_VOLUME_MIN),
                         silver.ask,silver.ask-1,loss_silver) &&
         loss_gold<0 && loss_silver<loss_gold,"contract sizes give different native stop risk");
   PrintFormat("V32_METAL_RISK gold_USD_per_unit=%.4f silver_USD_per_unit=%.4f",-loss_gold,-loss_silver);
   Check(V3PortfolioAllowed(1,gold.ask,gold.ask-1,minimum),"smaller gold risk fits alongside silver and forex");
   Check(!V3PortfolioAllowed(1,gold.ask,gold.ask-3,minimum),"gold plus silver breaches the metals cap");
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong order=OrderGetTicket(i);
      if(order>0 && (ulong)OrderGetInteger(ORDER_MAGIC)==InpMagic) g_trade.OrderDelete(order);
   }
   Check(OrdersTotal()==0,"fixture cleared simulated exposure");
   PrintFormat("TRB1_V32_MIXED_PORTFOLIO checks=%d failures=%d",checks,failures);
}
void OnDeinit(const int reason)
{
   if(!tested) Print("TRB1_V32_MIXED_PORTFOLIO insufficient symbol quotes");
   EA_OnDeinit(reason);
}
