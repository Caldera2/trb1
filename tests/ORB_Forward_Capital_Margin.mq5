// No-send tester fixture for the forward capital and margin admission guards.
#define OnInit TRB1_ForwardEngineInit
#define OnTick TRB1_ForwardEngineTick
#define OnDeinit TRB1_ForwardEngineDeinit
#define OnTradeTransaction TRB1_ForwardEngineTransaction
#include "ORB_TRB1_Forward_Demo.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

int checks=0,failures=0;
bool completed=false;

void CapitalCheck(const bool passed,const string label)
{
   checks++;
   if(!passed) failures++;
   Print(passed ? "PASS " : "FAIL ",label);
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER)) return INIT_FAILED;
   g_v3_account="TRB1.CapitalMarginFixture."+(string)GetTickCount64()+".";
   return INIT_SUCCEEDED;
}

void OnTick()
{
   if(completed) return;
   completed=true;
   double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   MqlTick tick={};
   bool quote=SymbolInfoTick(_Symbol,tick) && tick.ask>tick.bid && tick.bid>0 &&
              tick.time>0 && TimeTradeServer()>=tick.time && TimeTradeServer()-tick.time<60;
   CapitalCheck(equity>0 && InpCapitalAllocationPercent==10.0 &&
                MathAbs(equity*InpCapitalAllocationPercent/100.0-equity*0.10)<0.000001,
                "dynamic trading capital is 10 percent of current tester equity");
   CapitalCheck(FD_EXECUTION_AUTHORIZED==false && InpForwardEnabled==false && InpV3AllowDemo==false,
                "account-bound fixture has no execution authority");
   double risk=quote ? V42ForwardRiskCash(_Symbol,ORDER_TYPE_BUY,0.01,tick.ask,tick.ask-2000*_Point) : -1;
   CapitalCheck(risk>0 && MathIsValidNumber(risk),"OrderCalcProfit produces finite buffered structural-stop risk");

   double calc=0,projected=0,capacity=0;
   string reason="";
   bool approved=quote && V42ForwardMarginCheck(ORDER_TYPE_BUY,0.01,tick.ask,
      tick.ask-2000*_Point,tick.ask+4000*_Point,false,calc,projected,capacity,reason);
   PrintFormat("FIXTURE market approved=%d reason=%s calc=%.8f projected=%.8f capacity=%.8f equity=%.8f free=%.8f",
               approved,reason,calc,projected,capacity,equity,AccountInfoDouble(ACCOUNT_MARGIN_FREE));
   CapitalCheck(approved && calc>0 && projected>0 && calc<=capacity+1e-8,
                "OrderCalcMargin and OrderCheck accept a risk-contained market request");

   double pending_price=tick.ask-100*_Point;
   calc=0; projected=0; capacity=0; reason="";
   bool pending=quote && V42ForwardMarginCheck(ORDER_TYPE_BUY,0.01,pending_price,
      pending_price-2000*_Point,pending_price+4000*_Point,true,calc,projected,capacity,reason);
   PrintFormat("FIXTURE pending approved=%d reason=%s calc=%.8f projected=%.8f capacity=%.8f",
               pending,reason,calc,projected,capacity);
   CapitalCheck(pending && calc>0 && projected>0 && calc<=capacity+1e-8,
                "DAY pending request passes OrderCalcMargin and OrderCheck without submission");

   string reservation_key=g_v3_account+"ForwardMarginReserve";
   GlobalVariableSet(reservation_key,equity*0.11);
   calc=0; projected=0; capacity=0; reason="";
   bool rejected=!V42ForwardMarginCheck(ORDER_TYPE_BUY,0.01,tick.ask,
      tick.ask-2000*_Point,tick.ask+4000*_Point,false,calc,projected,capacity,reason) &&
      reason=="capital_existing_margin_over_allocation";
   CapitalCheck(rejected,"11 percent preexisting/reserved margin fails the 10 percent cap");
   GlobalVariableDel(reservation_key);
   GlobalVariablesFlush();
   CapitalCheck(PositionsTotal()==0 && OrdersTotal()==0,
                "fixture submits no orders and leaves no positions or pending orders");
   PrintFormat("TRB1_FORWARD_CAPITAL_MARGIN checks=%d failures=%d",checks,failures);
}

void OnDeinit(const int reason)
{
   GlobalVariablesDeleteAll(g_v3_account);
   if(!completed) Print("TRB1_FORWARD_CAPITAL_MARGIN received no tester quote");
}
