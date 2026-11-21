#property strict
#property version "1.00"
#include <ORB_Sizing.mqh>

void OnStart()
{
   int output=FileOpen("ORB_Prompt1_Crypto_Units.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(output==INVALID_HANDLE) { Print("PROMPT1 UNIT FILE OPEN FAILED"); return; }
   FileWrite(output,"symbol","type","entry","SL","budget","raw_lots","lots","minimum_native_loss","final_native_loss","ratio","result","check");
   string symbols[]={"ETHUSD","SOLUSD","BTCUSD"};
   double entries[]={1925.40,99.94,60000.00};
   double distances[]={1.00,7.42,1000.00, 0.10,0.38,60.00, 100.00,200.00,1000.00};
   double budget=4.965; int checks=0,failures=0;
   for(int s=0;s<3;s++)
   {
      SymbolSelect(symbols[s],true);
      for(int d=0;d<3;d++) for(int side=0;side<2;side++)
      {
         ENUM_ORDER_TYPE type=(side==0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
         double entry=entries[s],sl=NormalizeDouble(entry+(side==0?-1:1)*distances[s*3+d],2);
         double raw=0,lots=0,minimum_loss=0,loss=0,profit=0,ratio=0;
         ORB_SIZE_RESULT result=ORB_RiskVolume(symbols[s],type,entry,sl,budget,raw,lots,minimum_loss,loss);
         bool pass=false;
         if(result==ORB_SIZE_OK)
         {
            bool ok=OrderCalcProfit(type,symbols[s],lots,entry,sl,profit);
            ratio=-profit/budget;
            pass=ok && -profit==loss && loss<=budget && lots>=SymbolInfoDouble(symbols[s],SYMBOL_VOLUME_MIN);
         }
         else if(result==ORB_SIZE_MINIMUM)
         {
            bool ok=OrderCalcProfit(type,symbols[s],SymbolInfoDouble(symbols[s],SYMBOL_VOLUME_MIN),entry,sl,profit);
            pass=ok && -profit>budget;
         }
         checks++; if(!pass) failures++;
         FileWrite(output,symbols[s],EnumToString(type),DoubleToString(entry,8),DoubleToString(sl,8),DoubleToString(budget,8),
                   DoubleToString(raw,8),DoubleToString(lots,8),DoubleToString(minimum_loss,8),DoubleToString(loss,8),
                   DoubleToString(ratio,10),EnumToString(result),pass?"PASS":"FAIL");
         PrintFormat("PROMPT1_CRYPTO_UNIT %s %s SL=%.8f lots=%.8f native=%.8f budget=%.8f %s %s",
                     symbols[s],EnumToString(type),sl,lots,loss,budget,EnumToString(result),pass?"PASS":"FAIL");
      }
   }
   FileClose(output);
   PrintFormat("PROMPT1_CRYPTO_UNIT_RESULT checks=%d failures=%d",checks,failures);
}
