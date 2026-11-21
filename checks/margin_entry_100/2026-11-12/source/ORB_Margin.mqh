#ifndef ORB_MARGIN_MQH
#define ORB_MARGIN_MQH

enum ORB_MARGIN_RESULT { ORB_MARGIN_OK, ORB_MARGIN_MINIMUM, ORB_MARGIN_LIMIT, ORB_MARGIN_INVALID };

// Calculation only. Margin is standalone account-currency collateral, not SL risk.
// Search broker volume steps and verify the final volume with OrderCalcMargin.
ORB_MARGIN_RESULT ORB_MarginVolume(const string symbol,const ENUM_ORDER_TYPE type,
                                  const double entry,const double budget,
                                  double &lots,double &native_margin)
{
   lots=0; native_margin=0;
   if((type!=ORDER_TYPE_BUY && type!=ORDER_TYPE_SELL) || !MathIsValidNumber(entry) || entry<=0 ||
      !MathIsValidNumber(budget) || budget<=0) return ORB_MARGIN_INVALID;
   double minimum=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN);
   double maximum=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP);
   double limit=SymbolInfoDouble(symbol,SYMBOL_VOLUME_LIMIT);
   if(!MathIsValidNumber(minimum) || !MathIsValidNumber(maximum) || !MathIsValidNumber(step) ||
      minimum<=0 || step<=0 || maximum<minimum) return ORB_MARGIN_INVALID;
   if(limit>0) maximum=MathMin(maximum,limit);
   long first=(long)MathCeil(minimum/step-1e-9);
   long last=(long)MathFloor(maximum/step+1e-9);
   if(first<1) first=1;
   if(last<first) return ORB_MARGIN_LIMIT;
   long low=first,high=last,best=0;
   // The broker's standalone margin schedule is treated as nondecreasing in volume.
   while(low<=high)
   {
      long middle=low+(high-low)/2;
      double candidate=NormalizeDouble(middle*step,8),margin=0;
      if(!OrderCalcMargin(type,symbol,candidate,entry,margin) || !MathIsValidNumber(margin) || margin<=0)
         return ORB_MARGIN_INVALID;
      if(margin<=budget) { best=middle; low=middle+1; }
      else high=middle-1;
   }
   if(best<first) return ORB_MARGIN_MINIMUM;
   lots=NormalizeDouble(best*step,8);
   if(!OrderCalcMargin(type,symbol,lots,entry,native_margin) || !MathIsValidNumber(native_margin) ||
      native_margin<=0 || native_margin>budget)
   { lots=0; native_margin=0; return ORB_MARGIN_INVALID; }
   return ORB_MARGIN_OK;
}

#endif
