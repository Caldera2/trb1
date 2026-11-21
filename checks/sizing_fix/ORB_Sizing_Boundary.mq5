#property strict
#property version "1.00"
#include <ORB_Sizing.mqh>
void OnStart()
{
   SymbolSelect("USDJPY",true);
   double raw=0,lots=0,minimum_loss=0,loss=0,profit=0,budget=2.188407;
   ORB_SIZE_RESULT result=ORB_RiskVolume("USDJPY",ORDER_TYPE_SELL,160.0,160.05,budget,raw,lots,minimum_loss,loss);
   bool calculated=OrderCalcProfit(ORDER_TYPE_SELL,"USDJPY",lots,160.0,160.05,profit);
   bool pass=result==ORB_SIZE_OK && MathFloor(raw/0.01+1e-9)==7 && lots==0.06 && calculated && -profit==loss && loss<=budget;
   int f=FileOpen("ORB_Sizing_Boundary.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(f==INVALID_HANDLE) { Print("BOUNDARY FILE OPEN FAILED"); return; }
   FileWrite(f,"symbol","type","entry","SL","budget","raw_lots","lots","minimum_native_loss","final_native_loss","ratio","result","check");
   FileWrite(f,"USDJPY","ORDER_TYPE_SELL","160.00000000","160.05000000",DoubleToString(budget,8),DoubleToString(raw,8),DoubleToString(lots,8),DoubleToString(minimum_loss,8),DoubleToString(loss,8),DoubleToString(loss/budget,10),EnumToString(result),pass?"PASS":"FAIL");
   FileClose(f);
   PrintFormat("SIZING_BOUNDARY_RESULT initial_candidate=0.07 final=%.8f loss=%.8f budget=%.8f %s",lots,loss,budget,pass?"PASS":"FAIL");
}
