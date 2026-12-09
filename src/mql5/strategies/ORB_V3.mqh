#ifndef ORB_V3_MQH
#define ORB_V3_MQH
#include "../execution/ORB_V3_Execution.mqh"
#include "../management/ORB_V31_Management.mqh"
#include "../telemetry/ORB_V32_Evidence.mqh"

bool V3Validate()
{
   if(InpEntryModel!=ENTRY_V3) return true;
   if(InpSignalTF!=PERIOD_M5 || InpICTMinAgreement!=1 || InpTouchEntry ||
      InpV3AdvancedMask<0 || InpV3AdvancedMask>=(1<<(V3_MODEL_COUNT-V3_SMT)) ||
      InpV3Score<0 || InpV3Score>97 || InpV3ConflictPoints<0 || InpV3ConflictPoints>30 ||
      InpV3LimitBars<1 || InpV3LimitBars>40 || InpV3PortfolioPositions<1 ||
      !MathIsValidNumber(InpV3EqualATR) || InpV3EqualATR<=0 || InpV3EqualATR>1 ||
      !MathIsValidNumber(InpV3MinVolatility) || InpV3MinVolatility<0 || InpV3MinVolatility>1 ||
      !MathIsValidNumber(InpV3SpreadRisk) || InpV3SpreadRisk<=0 || InpV3SpreadRisk>=1 ||
      !MathIsValidNumber(InpV3MaxChaseATR) || InpV3MaxChaseATR<=0 ||
      !MathIsValidNumber(InpV3LimitDistanceATR) || InpV3LimitDistanceATR<=0 ||
      !MathIsValidNumber(InpV3PortfolioRisk) || InpV3PortfolioRisk<=0 || InpV3PortfolioRisk>100 ||
      !MathIsValidNumber(InpV3CurrencyRisk) || InpV3CurrencyRisk<=0 || InpV3CurrencyRisk>InpV3PortfolioRisk ||
      !MathIsValidNumber(InpV3PortfolioDailyLoss) || InpV3PortfolioDailyLoss<=0 || InpV3PortfolioDailyLoss>100 ||
      !MathIsValidNumber(InpV3ScaleOutPercent) || InpV3ScaleOutPercent<0 || InpV3ScaleOutPercent>=50 ||
      InpV3SMTSymbol==_Symbol) return false;
   if(InpV31ResearchCase<0 || InpV31ResearchCase>V31_FIXED_MILESTONES ||
      InpV31Fault<0 || InpV31Fault>6 ||
      (!MQLInfoInteger(MQL_TESTER) && (InpV31ResearchCase!=0 || InpV31Fault!=0 || InpV31Excursions)))
      return false;
   uint model_bits=(1<<V3_MODEL_COUNT)-1;
   if(InpV32ResearchCase<0 || InpV32ResearchCase>V32_RESTRICT_TURTLE ||
      (!MQLInfoInteger(MQL_TESTER) && InpV32ResearchCase!=0) ||
      (InpV32ShadowMask&~model_bits)!=0 || (InpV32RestrictedMask&~model_bits)!=0 ||
      InpV32ATRPeriod<5 || InpV32ATRPeriod>60 ||
      !MathIsValidNumber(InpV32MetalRisk) || InpV32MetalRisk<=0 || InpV32MetalRisk>InpV3PortfolioRisk ||
      !MathIsValidNumber(InpV32SpreadReward) || InpV32SpreadReward<=0 || InpV32SpreadReward>=1 ||
      (!MQLInfoInteger(MQL_TESTER) && InpV3AllowDemo &&
       !V32DemoIdentity(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO,
                        AccountInfoInteger(ACCOUNT_LOGIN),AccountInfoString(ACCOUNT_SERVER),
                        InpV32DemoLogin,InpV32DemoServer))) return false;
   if(InpV33ExitCase<0 || InpV33ExitCase>2 ||
      (InpV33ExitCase!=0 && (!MQLInfoInteger(MQL_TESTER) || InpV31ResearchCase!=0 || InpV32ResearchCase!=0)))
      return false;
   return V32ParseSettings();
}
bool V3Init()
{
   if(InpEntryModel!=ENTRY_V3) return true;
   string account=AccountInfoString(ACCOUNT_SERVER)+"|"+(string)AccountInfoInteger(ACCOUNT_LOGIN);
   uint hash=2166136261,other=5381;
   for(int i=0;i<StringLen(account);i++)
   {
      uint ch=(uint)StringGetCharacter(account,i);
      hash=(hash^ch)*16777619;
      other=other*33+ch;
   }
   g_v3_account=(MQLInfoInteger(MQL_TESTER) ? "Test." : "")+
                 StringFormat("TRB1.%08X%08X.",hash,other);
   if(MQLInfoInteger(MQL_TESTER)) GlobalVariablesDeleteAll(g_v3_account);
   string run=InpV3JournalRun;
   if(run=="") run=(MQLInfoInteger(MQL_TESTER) ? "tester_"+(string)GetTickCount64() : "demo");
   for(int i=0;i<StringLen(run);i++)
   {
      ushort ch=StringGetCharacter(run,i);
      if(!(ch>='a' && ch<='z') && !(ch>='A' && ch<='Z') && !(ch>='0' && ch<='9') && ch!='_' && ch!='-')
         return false;
   }
   if(MQLInfoInteger(MQL_OPTIMIZATION)) run+="_p"+IntegerToString(
      InpV31ResearchCase>0 ? InpV31ResearchCase : MathMax(InpV32ResearchCase,InpV33ExitCase));
   g_v3_file="TRB1_"+Key("")+"v33_"+run+".csv";
   if(InpV3SMTSymbol!="" && !SymbolSelect(InpV3SMTSymbol,true))
   { Log(0,"V3 cannot select configured SMT comparison symbol"); return false; }
   if(!V3JournalOpen())
   { Log(0,"V3 journal unavailable: "+g_v3_file); return false; }
   Log(1,"V3 journal "+g_v3_file+" portfolio namespace "+g_v3_account);
   if(!V3TradeAllowed()) Log(1,"V3 signal collection enabled with order submission disabled on this account");
   return true;
}
void V3Deinit()
{
   if(g_v3_journal!=INVALID_HANDLE)
   {
      V31ObserveExcursions(TimeCurrent(),true);
      V32ObservePending(TimeCurrent(),true);
      V32ScanSummary(TimeCurrent());
      FileClose(g_v3_journal);
      g_v3_journal=INVALID_HANDLE;
   }
}

void V3SessionSignals(const int index,const MqlRates &bars[],const MqlRates &setup[],
                      const datetime now,V3Signal &signals[])
{
   Session s=g_sessions[index];
   if(!s.valid || !s.ready || bars[1].time<s.w.range_end || now>=EntryDeadline(s)) return;
   V3Regime regime=V3Classify(g_v3_context,now,s.w.range_end);
   double buffer=(InpBufferMode==BUFFER_POINTS ? InpBufferPoints*_Point : InpBufferATR*g_v3_context.atr);
   double retest_buffer=(s.pending_direction!=0 ? s.pending_buffer : buffer);
   int fresh=ClosedDirection(s,bars[1],bars[2],bars[0].time,now,buffer);
   if(V31LegacyEntry())
   {
      if(fresh!=0)
      {
         double edge=fresh>0 ? s.high : s.low;
         V3Emit(signals,g_v3_context,V3_ORB,V3_BREAKOUT,index,regime,fresh,bars[1].time,bars[1].close,
                edge+fresh*buffer,fresh>0 ? s.low : s.high,0.7,V3Body(bars[1],g_v3_context.atr),true,false,now);
      }
      return;
   }
   int retest=RetestSignal(s,bars[1],fresh,buffer);
   g_sessions[index]=s;
   V3Level levels[];
   ArrayResize(levels,0);
   ArrayCopy(levels,g_v3_levels);
   V3AddLevel(levels,s.high,1,V3_EXTERNAL|V3_ORB_LEVEL,s.w.range_end);
   V3AddLevel(levels,s.low,-1,V3_EXTERNAL|V3_ORB_LEVEL,s.w.range_end);
   for(int side=-1;side<=1;side+=2)
   {
      if(InpV32JournalTrace)
      {
         int bucket=side>0 ? 0 : 1;
         g_v32_scans[s.id][bucket]++;
         bool silver=ICTNYWindow(now,true);
         datetime london=V3LondonOpen(now);
         bool judas=london>0 && now>=london && now<london+2*3600;
         for(int model=0;model<V3_MODEL_COUNT;model++)
            if((model!=V3_SILVER || silver) && (model!=V3_JUDAS || judas))
               g_v32_windows[model][s.id][bucket]++;
      }
      V3OpeningSignals(s,index,g_v3_context,regime,bars,levels,side,buffer,fresh,retest,retest_buffer,now,signals);
      V3RetracementSignals(bars,g_v3_context,index,regime,side,g_v3_context.atr,now,signals);
      V3M15Signals(setup,bars,g_v3_context,levels,index,regime,side,now,signals);
      for(int k=2;k<=InpICTSetupBars+1 && bars[k].time>=s.w.range_end && bars[k].time>=g_attach_bar;k++)
      {
         if(!V3Contiguous(bars,k+5,300)) break;
         double atr=V3ATR(bars,k+1,InpV32ATRPeriod);
         if(atr>0 && V3Impulse(bars,k,side,atr))
            V3FollowUpSignals(bars,g_v3_context,levels,k,index,regime,side,atr,now,signals);
      }
   }
}
void V3SessionLevels(const int index,V3Level &levels[])
{
   ArrayResize(levels,0);
   ArrayCopy(levels,g_v3_levels);
   V3AddLevel(levels,g_sessions[index].high,1,V3_EXTERNAL|V3_ORB_LEVEL,g_sessions[index].w.range_end);
   V3AddLevel(levels,g_sessions[index].low,-1,V3_EXTERNAL|V3_ORB_LEVEL,g_sessions[index].w.range_end);
}
bool V3Better(const V3Signal &a,const V3Signal &b)
{
   if(a.score!=b.score) return a.score>b.score;
   double first=MathAbs(a.target-a.entry)/MathAbs(a.entry-a.stop);
   double second=MathAbs(b.target-b.entry)/MathAbs(b.entry-b.stop);
   if(MathAbs(first-second)>1e-8) return first>second;
   if(a.id!=b.id) return a.id>b.id;
   return a.session<b.session;
}
void V3Arbitrate(V3Signal &signals[],const MqlTick &tick,const datetime now)
{
   int count=ArraySize(signals);
   if(count==0) return;
   string status[];
   ArrayResize(status,count);
   int best_long=-1,best_short=-1;
   bool busy=SymbolBusy(),halt=g_halt || !g_history_ok;
   V3Level levels[];
   int occupied_score=busy && InpV32JournalTrace ? V32OccupiedScore() : -1;
   for(int i=0;i<count;i++)
   {
      V3SessionLevels(signals[i].session,levels);
      signals[i].occupant_score=occupied_score;
      signals[i].decision_msc=tick.time_msc;
      signals[i].decision_bid=tick.bid;
      signals[i].decision_ask=tick.ask;
      signals[i].decision_atr=g_v3_context.atr;
      signals[i].decision_min_distance=MinStopDistance();
      string rejected=V3Quality(signals[i],g_v3_context,levels,tick);
      if(rejected!="") status[i]=rejected;
      else if(GlobalVariableCheck(V3PlanKey(signals[i].id,"z"))) status[i]="duplicate_setup";
      else if(!EntryFilters(g_sessions[signals[i].session],signals[i].direction,signals[i].reference,now))
         status[i]="legacy_risk_filter";
      else if(signals[i].mode==V32_SHADOW) status[i]="shadow_eligible";
      else if(signals[i].mode==V32_RESTRICTED && !V32CellAllowed(signals[i],_Symbol)) status[i]="restricted_unvalidated";
      else if(busy) status[i]="occupied_shadow";
      else if(halt) status[i]="local_risk_halt";
      else if(SessionEntryBlocked(g_sessions[signals[i].session])) status[i]="session_cap_or_reservation";
      else if(signals[i].direction>0)
      {
         if(best_long<0 || V3Better(signals[i],signals[best_long])) best_long=i;
      }
      else if(best_short<0 || V3Better(signals[i],signals[best_short])) best_short=i;
   }
   int best=(best_long>=0 ? best_long : best_short);
   if(best_long>=0 && best_short>=0 &&
      MathAbs(signals[best_long].score-signals[best_short].score)<=InpV3ConflictPoints)
   {
      for(int i=0;i<count;i++) if(StringLen(status[i])==0) status[i]="direction_conflict";
      best=-1;
   }
   else if(best_short>=0 && best_long>=0 && V3Better(signals[best_short],signals[best_long]))
      best=best_short;

   if(best>=0)
   {
      // A candidate blocked before order submission may leave another
      // qualified candidate in the selected direction available.
      int side=signals[best].direction;
      while(best>=0)
      {
         V3SessionLevels(signals[best].session,levels);
         string result=V3Submit(signals[best],now,levels);
         status[best]=result;
         if(result=="filled" || result=="pending" || result=="uncertain" || result=="portfolio_lock" ||
            result=="unreconciled_request" || result=="trading_disabled" || result=="portfolio_daily_loss" ||
            result=="durable_state_unavailable" || result=="exposure_or_halt") break;
         best=-1;
         for(int i=0;i<count;i++)
            if(StringLen(status[i])==0 && signals[i].direction==side && (best<0 || V3Better(signals[i],signals[best])))
               best=i;
      }
      for(int i=0;i<count;i++) if(StringLen(status[i])==0)
         status[i]=(signals[i].direction==side ? "lower_rank" : "opposing_rank");
   }
   for(int i=0;i<count;i++) V3Audit("signal",now,signals[i],status[i]);
   FileFlush(g_v3_journal);
}
void V3Evaluate(const datetime now)
{
   bool active=false;
   for(int i=0;i<4 && !active;i++)
      active=g_sessions[i].valid && g_sessions[i].ready && now>=g_sessions[i].w.range_end &&
             now<EntryDeadline(g_sessions[i]);
   if(!active) return;
   MqlRates bars[],setup[];
   ArraySetAsSeries(bars,true);
   ArraySetAsSeries(setup,true);
   int required=(int)MathMax(V32FrameBars(),MathMax(InpICTSetupBars+InpICTStructureBars+22,
                                                 InpICTSetupBars+InpV32ATRPeriod+5));
   MqlTick tick={};
   if(CopyRates(_Symbol,PERIOD_M5,0,required,bars)!=required ||
      bars[1].time<g_attach_bar || now<bars[0].time || now-bars[0].time>=60 ||
      !V3Contiguous(bars,MathMax(6,InpICTStructureBars+1),300) || !V3Quote(now,tick) ||
      !V3BuildContext(bars,now,g_v3_context,g_v3_levels))
   {
      g_v32_context_gaps++;
      for(int i=0;i<4;i++) ResetRetest(g_sessions[i]);
      return;
   }
   int m15_required=MathMax(V32FrameBars(),InpICTStructureBars+12);
   int received=CopyRates(_Symbol,PERIOD_M15,0,m15_required,setup);
   if(received!=m15_required) ArrayResize(setup,0);
   V3Signal signals[];
   for(int i=0;i<4;i++) V3SessionSignals(i,bars,setup,now,signals);
   V3Arbitrate(signals,tick,now);
}

void V3MonitorPortfolio(const datetime now)
{
   static datetime checked=0;
   if(g_v3_account=="" || checked==now) return;
   checked=now;
   V3Pending(now);
   if(!V3TradeAllowed()) return;
   string key="D"+ORB_DateKey(ORB_Midnight(now));
   double baseline=V3AccountValue(key);
   if(baseline>0 && (V3AccountValue(key+"H")>0 ||
      AccountInfoDouble(ACCOUNT_EQUITY)>baseline*(1-InpV3PortfolioDailyLoss/100.0))) return;
   if(!V3TryLock()) return;
   V3DailyAllowed(now);
   V3Unlock();
}
bool V3CaptureRisk(const int index,const V3Signal &s)
{
   if(index<0 || g_records[index].vin<=0) return false;
   TradeRecord r=g_records[index];
   if(Saved(PositionKey(r.id,"VV"))==r.vin && Saved(PositionKey(r.id,"VR"))>0) return true;
   double risk=0;
   if(!OrderCalcProfit(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,_Symbol,r.vin,
                       r.entry_price,s.stop,risk) || risk>=0) return false;
   if(!V3Save(Key(PositionKey(r.id,"VR")),-risk) || !V3Save(Key(PositionKey(r.id,"VV")),r.vin)) return false;
   GlobalVariablesFlush();
   return true;
}
bool V3PositionStructure(const datetime now,const datetime opened,const int direction,
                         V3Frame &frame,bool &opposite,double &close,int &age)
{
   static datetime last=0,signal=0,cached_open=0;
   static V3Frame cached;
   static bool confirmed=false,opposing=false;
   static double last_close=0;
   static int bars_open=0;
   datetime current=iTime(_Symbol,PERIOD_M5,0);
   if(current<=0) return false;
   if(current!=last || opened!=cached_open)
   {
      MqlRates bars[];
      ArraySetAsSeries(bars,true);
      int required=(int)MathMax(V32FrameBars(),35);
      if(CopyRates(_Symbol,PERIOD_M5,0,required,bars)!=required) return false;
      last=current; cached_open=opened; signal=bars[1].time; last_close=bars[1].close;
      confirmed=V3Contiguous(bars,4,300); opposing=false;
      if(confirmed && signal>=opened)
      {
         V3Level unused[];
         V3ReadFrame(bars,PERIOD_M5,now,0,cached,unused);
         if(cached.bos==-direction && V3Break(bars,1,-direction,(int)MathMin(InpICTStructureBars,24)))
         {
            V3Frame m15={};
            V3CopyFrame(PERIOD_M15,now,0,m15,unused);
            opposing=m15.bos==-direction || m15.bias==-direction;
         }
         bars_open=iBarShift(_Symbol,PERIOD_M5,opened,false);
      }
   }
   if(!confirmed || signal<opened) return false;
   frame=cached; opposite=opposing; close=last_close; age=bars_open;
   return true;
}
void V31ManageLegacy(const ulong ticket,const ulong position,const V3Signal &s,const datetime now,
                     const MqlTick &tick,const double entry,const double risk,const double initial)
{
   if(InpHardExit && now>=s.end && !HoldLosingSelected("session hard time exit"))
   { V3Close(ticket,position,"SESSION",now); return; }
   int direction=s.direction;
   double market=direction>0 ? tick.bid : tick.ask;
   double tick_size=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   bool at_break_even=RiskMultipleReached(direction,market,entry,risk,InpBreakEvenR,tick_size);
   bool at_partial=RiskMultipleReached(direction,market,entry,risk,InpPartialR,tick_size);
   if(InpPartial) V3ScaleOut(ticket,position,V31_PARTIAL_ONE,initial,InpPartialPercent,at_partial,now);
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return;
   if(at_break_even && Saved(PositionKey(position,"B"))==0)
   { Save(PositionKey(position,"B"),1); GlobalVariablesFlush(); }
   bool reached=Saved(PositionKey(position,"B"))>0;
   if(!InpBreakEven || !reached) return;
   double current=PositionGetDouble(POSITION_SL);
   double candidate=BreakEvenPrice(direction,entry,InpBreakEvenCostPoints);
   if(InpTrailing!=TRAIL_OFF && direction*(current-entry)>=-0.1*tick_size)
   {
      int session=SessionIndex(PositionGetString(POSITION_COMMENT),(datetime)PositionGetInteger(POSITION_TIME));
      double distance=(InpTrailing==TRAIL_ATR ? g_atr*InpTrailATR :
                       (session>=0 ? (g_sessions[session].high-g_sessions[session].low)*InpTrailRange : 0));
      if(distance>0) candidate=direction>0 ? MathMax(candidate,market-distance) :
                                            MathMin(candidate,market+distance);
   }
   ImproveStop(ticket,direction,candidate);
}
bool V3Manage(const ulong ticket,const datetime now)
{
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return false;
   ulong position=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
   int record=RecordIndex(position);
   ulong id=V3RecordID(record);
   if(id==0) id=V3CommentID(PositionGetString(POSITION_COMMENT));
   if(id==0) return false;
   if(!V3TradeAllowed()) return true;
   static V3Signal s;
   if(PositionGetDouble(POSITION_SL)<=0) { V3Close(ticket,position,"MISSING_SL",now); return true; }
   if(s.id!=id && !V3Load(id,s))
   {
      ZeroMemory(s);
      Diagnostic("V3","missing management plan","position="+(string)position+" setup="+(string)id,position);
      return true;
   }
   double entry=PositionGetDouble(POSITION_PRICE_OPEN);
   datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
   MqlTick tick={};
   if(!V3Quote(now,tick)) return true;
   double volume=PositionGetDouble(POSITION_VOLUME);
   if(V31Resolve(position,V31_FULL,volume,now)==V31_SUBMITTING) return true;
   int direction=s.direction;
   double market=direction>0 ? tick.bid : tick.ask;
   double risk=direction*(entry-s.stop);
   if(risk<=0) { V3Close(ticket,position,"INVALID_FILL",now); return true; }
   V3CaptureRisk(record,s);
   double initial=(record>=0 ? g_records[record].vin : GlobalVariableGet(V3PlanKey(id,"v")));
   if(V31LegacyExit())
   {
      V31ManageLegacy(ticket,position,s,now,tick,entry,risk,initial);
      return true;
   }
   if(now>=s.end) { V3Close(ticket,position,"SESSION",now); return true; }
   if(s.policy==V32_FIXED_2R || s.policy==V32_LIQUIDITY) return true;
   bool adaptive=s.policy==V32_ADAPTIVE || s.policy==V32_NO_PARTIAL;
   double r=direction*(market-entry)/risk;
   string peak_key=PositionKey(position,"VM");
   double peak=Saved(peak_key);
   // Save management milestones immediately; finer peak measurements are not
   // needed by stagnation or trailing rules.
   double tick_size=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   double first_r=0,second_r=0,trail_r=0;
   V31Milestones(s,direction*(s.target-entry)/risk,first_r,second_r,trail_r);
   if(s.policy==V32_DELAYED_BE) first_r=1.50;
   if(adaptive && Saved(PositionKey(position,"V31M"))==0)
   {
      V3Signal milestones=s;
      milestones.entry=entry; milestones.first_r=first_r; milestones.second_r=second_r; milestones.trail_r=trail_r;
      V3Audit("milestones",now,milestones,"active",position);
      Save(PositionKey(position,"V31M"),1);
   }
   bool first=RiskMultipleReached(direction,market,entry,risk,first_r,tick_size);
   bool second=RiskMultipleReached(direction,market,entry,risk,second_r,tick_size);
   bool trail=RiskMultipleReached(direction,market,entry,risk,trail_r,tick_size);
   double reached=trail ? trail_r : (second ? second_r : (first ? first_r : 0));
   if(r>=s.progress_r) reached=MathMax(reached,s.progress_r);
   if(reached>peak) { peak=reached; Save(peak_key,peak); GlobalVariablesFlush(); }

   V3Frame recent={};
   double close=0;
   bool opposite=false;
   int age=0;
   bool closed=(adaptive || s.policy==V32_STRUCTURE_TRAIL || s.policy==V32_FAILED_SETUP ||
                s.policy==V32_VOLATILITY_TRAIL) &&
               V3PositionStructure(now,opened,direction,recent,opposite,close,age);
   if(closed)
   {
      if((adaptive || s.policy==V32_FAILED_SETUP) && direction*(close-s.invalidation)<0)
      { V3Close(ticket,position,"STRUCTURE",now); return true; }
      if(adaptive && opposite)
      { V3Close(ticket,position,"OPPOSITE_MSS",now); return true; }
      if(adaptive && s.stagnation>0 && age>=s.stagnation && peak<s.progress_r)
      { V3Close(ticket,position,"STAGNATION",now); return true; }
   }
   if(direction*(market-s.target)>=0)
   { V3Close(ticket,position,"LIQUIDITY",now); return true; }

   if(s.policy==V32_ADAPTIVE && s.scale_pct>0)
   {
      V3ScaleOut(ticket,position,V31_PARTIAL_ONE,initial,s.scale_pct,first,now);
      if(V31ReadIntent(position,V31_PARTIAL_ONE).phase==V31_FINISHED)
         V3ScaleOut(ticket,position,V31_PARTIAL_TWO,initial,s.scale_pct,second,now);
   }
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return true;
   double candidate=PositionGetDouble(POSITION_SL);
   if((adaptive || s.policy==V32_DELAYED_BE) && peak>=first_r)
   {
      double be=BreakEvenPrice(direction,entry,GlobalVariableGet(V3PlanKey(id,"p")));
      candidate=(direction>0 ? MathMax(candidate,be) : MathMin(candidate,be));
   }
   if(s.policy==V32_VOLATILITY_TRAIL && peak>=trail_r && closed && recent.atr>0)
   {
      double price=market-direction*recent.atr*s.trail_atr;
      candidate=(direction>0 ? MathMax(candidate,price) : MathMin(candidate,price));
   }
   if((adaptive || s.policy==V32_STRUCTURE_TRAIL) && peak>=trail_r && closed)
   {
      double swing=(direction>0 ? recent.swing_low : recent.swing_high);
      datetime confirmed=(direction>0 ? recent.low_known : recent.high_known);
      if(swing>0 && confirmed>opened)
      {
         double price=swing-direction*recent.atr*s.trail_atr;
         candidate=(direction>0 ? MathMax(candidate,price) : MathMin(candidate,price));
      }
   }
   ImproveStop(ticket,direction,candidate);
   return true;
}
#endif
