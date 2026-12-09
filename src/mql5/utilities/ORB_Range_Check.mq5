#property strict
#property script_show_inputs
#property version "1.00"
#include "../common/ORB_Common.mqh"

input string   InpSymbol="";                    // Empty = chart symbol, suffix preserved
input datetime InpDate=D'2026.10.20';           // Date in chosen session zone (time ignored)
input ORB_ZONE InpZone=ORB_SERVER;              // Same zone as the EA session
input string   InpStart="08:00";               // Session start HH:MM
input int      InpRangeMinutes=30;              // Range minutes [5..120, step 5]
input int      InpBrokerUTCMinutes=120;         // Broker STANDARD UTC offset in minutes
input ORB_DST  InpBrokerDST=ORB_DST_EU;          // Broker DST rule, verify with broker

void OnStart()
{
   int minutes=0;
   MqlDateTime date; TimeToStruct(InpDate,date);
   if(!ORB_HHMM(InpStart,minutes) || InpRangeMinutes<1 || InpRangeMinutes>720 ||
      InpBrokerUTCMinutes < -720 || InpBrokerUTCMinutes>840 || date.year<2007)
   { Print("ORB diagnostic: invalid inputs"); return; }
   datetime start=0;
   if(!ORB_LocalToServer(ORB_Midnight(InpDate)+minutes*60,InpZone,InpBrokerUTCMinutes,InpBrokerDST,start))
   { Print("ORB diagnostic: nonexistent DST wall time"); return; }
   datetime end=start+InpRangeMinutes*60;
   if(ORB_LocalNow(end,InpZone,InpBrokerUTCMinutes,InpBrokerDST)-
      ORB_LocalNow(start,InpZone,InpBrokerUTCMinutes,InpBrokerDST)!=InpRangeMinutes*60 ||
      ORB_FromServer(end,InpBrokerUTCMinutes,InpBrokerDST)-
      ORB_FromServer(start,InpBrokerUTCMinutes,InpBrokerDST)!=InpRangeMinutes*60)
   { Print("ORB diagnostic: range crosses DST transition"); return; }
   if(end>TimeCurrent()) { Print("ORB diagnostic: range has not closed yet"); return; }
   string symbol=(InpSymbol=="" ? _Symbol : InpSymbol);
   if(!SymbolSelect(symbol,true)) { Print("ORB diagnostic: unknown symbol ",symbol); return; }
   double high=0,low=0; int count=0; string reason=""; bool ok=false;
   for(int i=0;i<10 && !IsStopped();i++)
   {
      ok=ORB_Range(symbol,start,end,high,low,count,reason);
      if(ok) break;
      Sleep(500); // Scripts may wait for history download; EA never sleeps for history.
   }
   int digits=(int)SymbolInfoInteger(symbol,SYMBOL_DIGITS);
   PrintFormat("ORB %s local date=%s zone=%s broker-standard=%d DST=%s server [%s, %s) bars=%d",
               symbol,ORB_DateKey(InpDate),EnumToString(InpZone),InpBrokerUTCMinutes,EnumToString(InpBrokerDST),
               TimeToString(start,TIME_DATE|TIME_MINUTES),TimeToString(end,TIME_DATE|TIME_MINUTES),count);
   if(!ok) { Print("ORB diagnostic FAILED: ",reason); return; }
   PrintFormat("HIGH=%s LOW=%s SIZE=%s POINTS=%.1f | %s",DoubleToString(high,digits),
               DoubleToString(low,digits),DoubleToString(high-low,digits),
               (high-low)/SymbolInfoDouble(symbol,SYMBOL_POINT),reason);
}
