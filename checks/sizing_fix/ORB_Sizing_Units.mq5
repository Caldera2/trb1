#property strict
#property version "1.00"
#include <ORB_Sizing.mqh>
#include <ORB_Common.mqh>

int checks=0,failures=0,output=INVALID_HANDLE;
void Row(const string symbol,const ENUM_ORDER_TYPE type,const double entry,const double sl,
         const double budget=4.965)
{
   SymbolSelect(symbol,true);
   double raw=0,lots=0,minimum_loss=0,native_loss=0,independent=0;
   ORB_SIZE_RESULT result=ORB_RiskVolume(symbol,type,entry,sl,budget,raw,lots,minimum_loss,native_loss);
   bool calculated=OrderCalcProfit(type,symbol,SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN),entry,sl,independent);
   bool pass=false;
   double ratio=0;
   if(result==ORB_SIZE_OK)
   {
      calculated=OrderCalcProfit(type,symbol,lots,entry,sl,independent);
      ratio=-independent/budget;
      pass=calculated && -independent==native_loss && native_loss<=budget && lots>=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN);
   }
   else if(result==ORB_SIZE_MINIMUM) pass=calculated && -independent>budget;
   checks++; if(!pass) failures++;
   FileWrite(output,symbol,EnumToString(type),DoubleToString(entry,8),DoubleToString(sl,8),
             DoubleToString(budget,8),DoubleToString(raw,8),DoubleToString(lots,8),
             DoubleToString(minimum_loss,8),DoubleToString(native_loss,8),DoubleToString(ratio,10),
             EnumToString(result),pass?"PASS":"FAIL");
   PrintFormat("SIZING_UNIT %s %s entry=%.8f SL=%.8f budget=%.8f lots=%.8f native=%.8f ratio=%.10f %s %s",
               symbol,EnumToString(type),entry,sl,budget,lots,native_loss,ratio,EnumToString(result),pass?"PASS":"FAIL");
}
void OnStart()
{
   output=FileOpen("ORB_Sizing_Units.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(output==INVALID_HANDLE) { Print("UNIT FILE OPEN FAILED"); return; }
   FileWrite(output,"symbol","type","entry","SL","budget","raw_lots","lots","minimum_native_loss","final_native_loss","ratio","result","check");
   string symbols[]={"EURUSD","GBPUSD","USDJPY","XAUUSD"};
   double entries[]={1.14000,1.33800,160.000,4000.00};
   double distances[]={0.00010,0.00053,0.00100,0.01000, 0.00010,0.00053,0.00100,0.01000,
                       0.050,0.114,0.500,1.000, 1.00,3.00,4.00,10.00};
   for(int s=0;s<4;s++) for(int d=0;d<4;d++) for(int side=0;side<2;side++)
      Row(symbols[s],side==0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,entries[s],entries[s]+(side==0?-1:1)*distances[s*4+d]);
   // Exactly one calculation fixture per crypto symbol; never a crypto backtest.
   Row("ETHUSD",ORDER_TYPE_BUY,1925.40,1917.98);
   Row("SOLUSD",ORDER_TYPE_BUY,99.94,99.56);
   Row("BTCUSD",ORDER_TYPE_BUY,60000.00,59900.00);
   FileClose(output);
   PrintFormat("SIZING_UNIT_RESULT checks=%d failures=%d",checks,failures);
   string dates[]={"2025.10.24","2025.10.27","2025.10.31","2025.11.03","2026.10.24","2026.10.25","2026.11.01"};
   for(int i=0;i<ArraySize(dates);i++)
   {
      datetime local=StringToTime(dates[i]+" 08:00"),server=0,ny=0;
      ORB_LocalToServer(local,ORB_SERVER,120,ORB_DST_EU,server);
      datetime utc=ORB_FromServer(server,120,ORB_DST_EU);
      ORB_LocalToServer(StringToTime(dates[i]+" 09:30"),ORB_NEW_YORK,120,ORB_DST_EU,ny);
      PrintFormat("CLOCK_UNIT date=%s SERVER08_UTC=%s SERVER08_London=%s NY0930_SERVER=%s",
                  dates[i],TimeToString(utc,TIME_DATE|TIME_MINUTES),
                  TimeToString(ORB_LocalNow(server,ORB_LONDON,120,ORB_DST_EU),TIME_DATE|TIME_MINUTES),TimeToString(ny,TIME_DATE|TIME_MINUTES));
   }
}
