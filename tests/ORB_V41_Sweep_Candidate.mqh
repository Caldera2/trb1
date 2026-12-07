// Replacement for the frozen 'if(fvg)' block in V3FollowUpSignals.
// General sweep still takes its first qualifying raid. The market-maker
// detector independently takes its first still-intact accumulation and raid.
   if(fvg)
   {
      bool general_found=false, market_maker_found=false;
      double trigger=V3ZoneEdge(gap,-direction);
      for(int j=k+1;j<=k+4;j++)
      {
         double external=V3Raided(levels,bars[j],direction,atr*InpICTSweepATR,V3_EXTERNAL|V3_EQUAL);
         double rolling=(direction>0 ? V3Low(bars,j+1,5) : V3High(bars,j+1,5));
         double invalidation=V3Edge(bars[j],-direction);
         if(!general_found &&
            (V3Raided(levels,bars[j],direction,atr*InpICTSweepATR,V3_EXTERNAL|V3_EQUAL|V3_ORB_LEVEL)>0 ||
             ICTSweep(bars[j],direction,rolling,atr*InpICTSweepATR)))
         {
            V3Emit(out,c,V3_SWEEP,V3_CONFIRM,index,regime,direction,bars[k].time,price,trigger,
                   invalidation,1.0,body,true,true,now);
            if(ICTNYWindow(bars[k].time,true) && ICTNYWindow(bars[1].time,true) && ICTNYWindow(now,true))
               V3Emit(out,c,V3_SILVER,V3_CONFIRM,index,regime,direction,bars[k].time,price,trigger,
                      invalidation,1.0,body,true,true,now);
            general_found=true;
         }
         if(!market_maker_found && external>0 && V3High(bars,j+1,5)-V3Low(bars,j+1,5)<=3.0*atr)
         {
            bool intact=true;
            for(int recent=j-1;recent>=1;recent--)
            {
               if(direction*(V3Edge(bars[recent],-direction)-invalidation)<0) { intact=false; break; }
            }
            if(intact)
            {
               V3Emit(out,c,direction>0 ? V3_MMBM : V3_MMSM,V3_CONFIRM,index,regime,direction,
                      bars[k].time,price,trigger,invalidation,1.0,body,true,true,now);
               market_maker_found=true;
            }
         }
         if(general_found && market_maker_found) break;
      }
   }
