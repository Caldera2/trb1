#ifndef ORB_SIZING_MQH
#define ORB_SIZING_MQH

enum ORB_SIZE_RESULT { ORB_SIZE_OK, ORB_SIZE_MINIMUM, ORB_SIZE_LIMIT, ORB_SIZE_INVALID };

// Calculation only: no order submission or account-state changes.
// Use the largest valid reference volume so cent quantization is not scaled up.
// The full-volume native check, rather than the estimate, decides admissibility.
ORB_SIZE_RESULT ORB_RiskVolume(const string symbol,const ENUM_ORDER_TYPE type,
                              const double entry,const double sl,const double budget,
                              double &raw,double &lots,double &minimum_loss,double &final_loss)
{
   raw=0; lots=0; minimum_loss=0; final_loss=0;
   double minimum=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN);
   double maximum=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP);
   if(!MathIsValidNumber(budget) || budget<=0 || minimum<=0 || step<=0 || maximum<minimum)
      return ORB_SIZE_INVALID;
   double reference=NormalizeDouble(MathFloor(maximum/step+1e-9)*step,8),profit=0;
   if(reference<minimum || !OrderCalcProfit(type,symbol,reference,entry,sl,profit) ||
      !MathIsValidNumber(profit) || profit>=0) return ORB_SIZE_INVALID;
   raw=budget*reference/(-profit);
   if(!MathIsValidNumber(raw) || !OrderCalcProfit(type,symbol,minimum,entry,sl,profit) ||
      !MathIsValidNumber(profit) || profit>0) return ORB_SIZE_INVALID;
   minimum_loss=-profit;
   lots=NormalizeDouble(MathFloor(MathMin(raw,maximum)/step+1e-9)*step,8);
   if(lots<minimum) return ORB_SIZE_MINIMUM;
   double limit=SymbolInfoDouble(symbol,SYMBOL_VOLUME_LIMIT);
   if(limit>0 && lots>limit) lots=NormalizeDouble(MathFloor(limit/step+1e-9)*step,8);
   if(lots<minimum) return ORB_SIZE_LIMIT;
   while(lots>=minimum)
   {
      if(!OrderCalcProfit(type,symbol,lots,entry,sl,profit) ||
         !MathIsValidNumber(profit) || profit>0) return ORB_SIZE_INVALID;
      final_loss=-profit;
      if(final_loss<=budget) return ORB_SIZE_OK; // Strict cash budget; no price-tick tolerance.
      // Integer step index avoids a floating subtraction that fails to decrease.
      lots=NormalizeDouble((MathRound(lots/step)-1)*step,8);
   }
   return ORB_SIZE_MINIMUM;
}

#endif
