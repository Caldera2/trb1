#property strict
#property version "1.00"
#property description "Calculation-only margin sizing tests; no account orders."
#include <ORB_Margin.mqh>

int checks=0,failures=0;
void Check(const bool ok,const string reason)
{
   checks++;
   if(!ok) { failures++; Print("ORB_MARGIN_TEST FAIL ",reason); }
}
void SizeCase(const ENUM_ORDER_TYPE type,const double entry,const double budget)
{
   double lots=0,margin=0;
   ORB_MARGIN_RESULT result=ORB_MarginVolume(_Symbol,type,entry,budget,lots,margin);
   Check(result==ORB_MARGIN_OK,"valid sizing result");
   if(result!=ORB_MARGIN_OK) return;
   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),native=0;
   Check(lots>=minimum && lots<=maximum && MathAbs(lots/step-MathRound(lots/step))<1e-7,"broker volume grid");
   Check(OrderCalcMargin(type,_Symbol,lots,entry,native) && native>0 && native<=budget && MathAbs(native-margin)<1e-8,
         "final native margin within budget");
   double next=NormalizeDouble(lots+step,8),next_margin=0,limit=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_LIMIT);
   bool bounded=next>maximum || (limit>0 && next>limit);
   Check(bounded || (OrderCalcMargin(type,_Symbol,next,entry,next_margin) && next_margin>budget),"largest affordable volume step");
}
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER)) return INIT_FAILED;
   MqlTick tick;
   SymbolInfoTick(_Symbol,tick);
   double ask=tick.ask>0 ? tick.ask : 1.1,bid=tick.bid>0 ? tick.bid : 1.1;
   SizeCase(ORDER_TYPE_BUY,ask,100);
   SizeCase(ORDER_TYPE_SELL,bid,100);
   SizeCase(ORDER_TYPE_BUY,ask,10);
   SizeCase(ORDER_TYPE_BUY,ask,1000000);
   double lots=0,margin=0,minimum_margin=0;
   Check(OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),ask,minimum_margin),"minimum margin available");
   Check(ORB_MarginVolume(_Symbol,ORDER_TYPE_BUY,ask,minimum_margin/2,lots,margin)==ORB_MARGIN_MINIMUM,"unaffordable minimum rejected");
   Check(ORB_MarginVolume(_Symbol,ORDER_TYPE_BUY,ask,0,lots,margin)==ORB_MARGIN_INVALID,"zero budget rejected");
   Check(ORB_MarginVolume(_Symbol,ORDER_TYPE_BUY,ask,-1,lots,margin)==ORB_MARGIN_INVALID,"negative budget rejected");
   Check(ORB_MarginVolume(_Symbol,ORDER_TYPE_BUY_LIMIT,ask,100,lots,margin)==ORB_MARGIN_INVALID,"unsupported action rejected");
   Check(ORB_MarginVolume("ORB_INVALID_SYMBOL",ORDER_TYPE_BUY,ask,100,lots,margin)==ORB_MARGIN_INVALID,"missing symbol rejected");
   PrintFormat("ORB_MARGIN_TEST_RESULT checks=%d failures=%d",checks,failures);
   return failures==0 ? INIT_SUCCEEDED : INIT_FAILED;
}
void OnTick() {}
