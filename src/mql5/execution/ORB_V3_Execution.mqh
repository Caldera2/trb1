#ifndef ORB_V3_EXECUTION_MQH
#define ORB_V3_EXECUTION_MQH
#include "../strategies/ORB_V3_Signals.mqh"

string g_v3_account,g_v3_file;
V3Context g_v3_context;
V3Level g_v3_levels[];
int g_v3_journal=INVALID_HANDLE;

bool V3Save(const string name,const double value)
{ return GlobalVariableSet(name,value)>0; }

string V3PlanKey(const ulong id,const string field)
{ return Key("V3"+(string)id+"."+field); }

bool V3Store(const V3Signal &s,const double lots)
{
   // Readable only after every field reaches durable terminal storage.
   bool ok=V3Save(V3PlanKey(s.id,"m"),(double)s.model+1) &&
           V3Save(V3PlanKey(s.id,"d"),s.direction) &&
           V3Save(V3PlanKey(s.id,"g"),(double)s.regime) &&
           V3Save(V3PlanKey(s.id,"s"),s.stop) &&
           V3Save(V3PlanKey(s.id,"i"),s.invalidation) &&
           V3Save(V3PlanKey(s.id,"l"),s.liquidity) &&
           V3Save(V3PlanKey(s.id,"t"),s.target) &&
           V3Save(V3PlanKey(s.id,"e"),(double)s.end) &&
           V3Save(V3PlanKey(s.id,"x"),(double)s.expiry) &&
           V3Save(V3PlanKey(s.id,"a"),s.first_r) &&
           V3Save(V3PlanKey(s.id,"b"),s.second_r) &&
           V3Save(V3PlanKey(s.id,"c"),s.trail_r) &&
           V3Save(V3PlanKey(s.id,"n"),s.stagnation) &&
           V3Save(V3PlanKey(s.id,"p"),InpBreakEvenCostPoints) &&
           V3Save(V3PlanKey(s.id,"v"),lots) &&
           V3Save(V3PlanKey(s.id,"f"),(double)s.method) &&
           V3Save(V3PlanKey(s.id,"q"),s.score) &&
           V3Save(V3PlanKey(s.id,"k"),s.session) &&
           V3Save(V3PlanKey(s.id,"h"),s.trail_atr) &&
           V3Save(V3PlanKey(s.id,"j"),s.scale_pct) &&
           V3Save(V3PlanKey(s.id,"r"),s.progress_r) &&
           V3Save(V3PlanKey(s.id,"MP"),s.policy) &&
           V3Save(V3PlanKey(s.id,"MO"),s.mode) &&
           V3Save(V3PlanKey(s.id,"SI"),s.session_id) &&
           V3Save(V3PlanKey(s.id,"PE"),s.entry) &&
           V3Save(V3PlanKey(s.id,"ET"),s.eligible_target) &&
           V3Save(V3PlanKey(s.id,"SR"),s.spread_r) &&
           V3Save(V3PlanKey(s.id,"SW"),s.spread_reward) &&
           V3Save(V3PlanKey(s.id,"RL"),s.raid_price) &&
           V3Save(V3PlanKey(s.id,"RK"),s.raid_kind) &&
           V3Save(V3PlanKey(s.id,"RD"),s.raid_depth_r) &&
           V3Save(V3PlanKey(s.id,"z"),1);
   GlobalVariablesFlush();
   return ok;
}
bool V3Load(const ulong id,V3Signal &s)
{
   if(id==0 || GlobalVariableGet(V3PlanKey(id,"z"))!=1) return false;
   ZeroMemory(s); s.id=id;
   s.model=(V3Model)((int)GlobalVariableGet(V3PlanKey(id,"m"))-1);
   s.direction=(int)GlobalVariableGet(V3PlanKey(id,"d"));
   s.regime=(V3Regime)(int)GlobalVariableGet(V3PlanKey(id,"g"));
   s.stop=GlobalVariableGet(V3PlanKey(id,"s"));
   s.invalidation=GlobalVariableGet(V3PlanKey(id,"i"));
   s.liquidity=GlobalVariableGet(V3PlanKey(id,"l"));
   s.target=GlobalVariableGet(V3PlanKey(id,"t"));
   s.end=(datetime)GlobalVariableGet(V3PlanKey(id,"e"));
   s.expiry=(datetime)GlobalVariableGet(V3PlanKey(id,"x"));
   s.first_r=GlobalVariableGet(V3PlanKey(id,"a"));
   s.second_r=GlobalVariableGet(V3PlanKey(id,"b"));
   s.trail_r=GlobalVariableGet(V3PlanKey(id,"c"));
   s.stagnation=(int)GlobalVariableGet(V3PlanKey(id,"n"));
   s.method=(V3Method)(int)GlobalVariableGet(V3PlanKey(id,"f"));
   s.score=(int)GlobalVariableGet(V3PlanKey(id,"q"));
   s.session=(int)GlobalVariableGet(V3PlanKey(id,"k"));
   s.trail_atr=GlobalVariableGet(V3PlanKey(id,"h"));
   s.scale_pct=GlobalVariableGet(V3PlanKey(id,"j"));
   s.progress_r=GlobalVariableGet(V3PlanKey(id,"r"));
   if(s.progress_r<=0) s.progress_r=0.35;
   s.policy=(V32Exit)(int)GlobalVariableGet(V3PlanKey(id,"MP"));
   s.mode=(V32Mode)(int)GlobalVariableGet(V3PlanKey(id,"MO"));
   if(GlobalVariableCheck(V3PlanKey(id,"SI")))
      s.session_id=(int)GlobalVariableGet(V3PlanKey(id,"SI"));
   else s.session_id=s.session%2;
   s.planned_entry=GlobalVariableGet(V3PlanKey(id,"PE"));
   s.eligible_target=GlobalVariableGet(V3PlanKey(id,"ET"));
   if(s.eligible_target<=0) s.eligible_target=s.target;
   s.spread_r=GlobalVariableGet(V3PlanKey(id,"SR"));
   s.spread_reward=GlobalVariableGet(V3PlanKey(id,"SW"));
   s.raid_price=GlobalVariableGet(V3PlanKey(id,"RL"));
   s.raid_kind=(int)GlobalVariableGet(V3PlanKey(id,"RK"));
   s.raid_depth_r=GlobalVariableGet(V3PlanKey(id,"RD"));
   s.occupant_score=-1;
   return s.model>=0 && s.model<V3_MODEL_COUNT && s.regime>=V3_TREND && s.regime<=V3_NEWS &&
          s.policy>=V32_ADAPTIVE && s.policy<=V32_VOLATILITY_TRAIL && s.mode>=V32_ACTIVE &&
          s.mode<=V32_RESTRICTED && MathAbs(s.direction)==1 && s.stop>0 && s.invalidation>0 && s.target>0 && s.end>0 &&
          s.first_r>0 && s.second_r>s.first_r && s.trail_r>=s.second_r && s.stagnation>=0;
}
ulong V3CommentID(const string comment)
{
   int start=StringFind(comment,"|V");
   if(StringFind(comment,"ORB|")!=0 || start<0) return 0;
   return (ulong)StringToInteger(StringSubstr(comment,start+2));
}
ulong V3OrderID(const ulong order,const string comment)
{
   ulong id=V3CommentID(comment);
   return id>0 ? id : (ulong)Saved("VO"+(string)order);
}
ulong V3RecordID(const int index)
{
   if(index<0) return 0;
   return V3OrderID(g_records[index].order,g_records[index].tag);
}
bool V3TryLock()
{
   string name=g_v3_account+"Lock";
   if(!GlobalVariableCheck(name)) GlobalVariableTemp(name);
   return GlobalVariableSetOnCondition(name,1,0);
}
void V3Unlock() { GlobalVariableSetOnCondition(g_v3_account+"Lock",0,1); }

bool V3JournalOpen()
{
   if(g_v3_journal!=INVALID_HANDLE) return true;
   g_v3_journal=FileOpen(g_v3_file,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,';');
   if(g_v3_journal==INVALID_HANDLE) return false;
   if(FileSize(g_v3_journal)==0)
      FileWrite(g_v3_journal,"event","time","symbol","magic","setup","strategy","direction","regime",
                "session","method","score","status","entry","stop","target","expiry","position",
                "gross","net","initial_risk","net_r","volume","exit_reason","order","first_r","second_r","trail_r",
                "exit_price","mfe_r","mae_r","study_case","v32_case","qualification","exit_policy","session_id",
                "planned_entry","eligibility_target","spread_to_risk","spread_to_reward","slippage_points",
                "occupant_score","raid_price","raid_kind","raid_depth_atr","observations","cost",
                "decision_msc","decision_bid","decision_ask","decision_atr","min_stop_distance","origin",
                "session_end","reference","trigger","structural_stop","opened_msc","closed_msc","v33_exit_case");
   return FileSeek(g_v3_journal,0,SEEK_END);
}
void V3Audit(const string event,const datetime now,const V3Signal &s,const string status,
             const ulong position=0,const double gross=0,const double net=0,const double risk=0,
             const double volume=0,const string exit_reason="",const double exit_price=0,
             const double mfe=0,const double mae=0,const long observations=0,const long opened_msc=0,
             const long closed_msc=0)
{
   if(!V3JournalOpen()) return;
   FileWrite(g_v3_journal,event,TimeToString(now,TIME_DATE|TIME_SECONDS),_Symbol,(string)InpMagic,
             (string)s.id,V3_MODEL_NAMES[s.model],s.direction,V3_REGIME_NAMES[s.regime],
             s.session,EnumToString(s.method),s.score,status,DoubleToString(s.entry,_Digits),
             DoubleToString(s.stop,_Digits),DoubleToString(s.target,_Digits),
             TimeToString(s.expiry,TIME_DATE|TIME_SECONDS),(string)position,
             gross,net,risk,risk>0 ? net/risk : 0,volume,exit_reason,(string)s.order,
             s.first_r,s.second_r,s.trail_r,exit_price,mfe,mae,InpV31ResearchCase,InpV32ResearchCase,
             V32_MODE_NAMES[s.mode],V32_EXIT_NAMES[s.policy],s.session_id==0 ? "A" : "B",
             DoubleToString(s.planned_entry,_Digits),DoubleToString(s.eligible_target,_Digits),s.spread_r,
             s.spread_reward,event=="closed" && s.planned_entry>0 ? s.direction*(s.entry-s.planned_entry)/_Point : 0,
             s.occupant_score,DoubleToString(s.raid_price,_Digits),s.raid_kind,s.raid_depth_r,observations,gross-net,
             s.decision_msc,s.decision_bid,s.decision_ask,s.decision_atr,s.decision_min_distance,
             (long)s.origin,(long)s.end,s.reference,s.trigger,s.invalidation,opened_msc,closed_msc,InpV33ExitCase);
}
void V31StartExcursion(const TradeRecord &r,const V3Signal &s);
void V32ClosedExcursion(const TradeRecord &r,const V3Signal &s,double &mfe,double &mae,long &samples);
void V32StartPendingWatch(const datetime done,const V3Signal &s,const MqlTick &tick);

void V3Outcomes()
{
   for(int i=0;i<ArraySize(g_records);i++)
   {
      TradeRecord r=g_records[i];
      if(r.closed<=0 || r.vin<=0 || r.vout<r.vin-1e-8 || PositionAlive(r.id) ||
         Saved(PositionKey(r.id,"V3Logged"))>0) continue;
      V3Signal s;
      if(!V3Load(V3RecordID(i),s) || !V3JournalOpen()) continue;
      s.entry=r.entry_price;
      s.order=r.order;
      double risk=Saved(PositionKey(r.id,"VR"));
      if(risk<=0)
      {
         double money=0;
         if(OrderCalcProfit(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,_Symbol,r.vin,
                            r.entry_price,s.stop,money)) risk=MathMax(0,-money);
      }
      double mfe=0,mae=0;
      long samples=0;
      V32ClosedExcursion(r,s,mfe,mae,samples);
      V3Audit("closed",r.closed,s,"realized",r.id,r.gross,r.net,risk,r.vin,r.exit_reason,r.exit_price,
              mfe,mae,samples,r.opened_msc,r.closed_msc);
      V31StartExcursion(r,s);
      FileFlush(g_v3_journal);
      Save(PositionKey(r.id,"V3Logged"),1);
   }
}

double V3AccountValue(const string field)
{
   double value=0;
   GlobalVariableGet(g_v3_account+field,value);
   return value;
}
bool V3DailyAllowed(const datetime now)
{
   string field="D"+ORB_DateKey(ORB_Midnight(now));
   double equity=AccountInfoDouble(ACCOUNT_EQUITY),baseline=V3AccountValue(field);
   if(equity<=0 || V3AccountValue(field+"H")>0) return false;
   if(baseline<=0)
   {
      if(!V3Save(g_v3_account+field,equity)) return false;
      GlobalVariablesFlush();
      return true;
   }
   if(equity>baseline*(1-InpV3PortfolioDailyLoss/100.0)) return true;
   V3Save(g_v3_account+field+"H",1);
   GlobalVariablesFlush();
   return false;
}
bool V3SharedCurrency(const string symbol)
{
   if(symbol==_Symbol) return true;
   string first=SymbolInfoString(symbol,SYMBOL_CURRENCY_BASE);
   string second=SymbolInfoString(symbol,SYMBOL_CURRENCY_PROFIT);
   string base=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE);
   string quote=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT);
   return (base!="" && (base==first || base==second)) || (quote!="" && (quote==first || quote==second));
}
bool V32Exposure(const string symbol,const ENUM_ORDER_TYPE side,const double volume,const double open,
                 const double stop,double &total,double &shared,double &metals)
{
   if(stop<=0 || open<=0 || volume<=0) return false;
   double loss=0;
   if(!OrderCalcProfit(side,symbol,volume,open,stop,loss)) return false;
   total+=MathMax(0,-loss);
   if(V3SharedCurrency(symbol)) shared+=MathMax(0,-loss);
   if(V32Metal(symbol)) metals+=MathMax(0,-loss);
   return true;
}
bool V3Exposure(const string symbol,const ENUM_ORDER_TYPE side,const double volume,const double open,
                const double stop,double &total,double &shared)
{
   double metals=0;
   return V32Exposure(symbol,side,volume,open,stop,total,shared,metals);
}
bool V3PortfolioAllowed(const int direction,const double entry,const double stop,const double lots)
{
   double total=0,shared=0,metals=0;
   if(PositionsTotal()+OrdersTotal()>=InpV3PortfolioPositions ||
      !V32Exposure(_Symbol,direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,lots,entry,stop,total,shared,metals))
      return false;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      if(PositionGetTicket(i)==0 ||
         !V32Exposure(PositionGetString(POSITION_SYMBOL),
                     PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,
                     PositionGetDouble(POSITION_VOLUME),PositionGetDouble(POSITION_PRICE_OPEN),
                     PositionGetDouble(POSITION_SL),total,shared,metals)) return false;
   }
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      if(OrderGetTicket(i)==0) return false;
      ENUM_ORDER_TYPE type=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);
      if(type<ORDER_TYPE_BUY_LIMIT || type>ORDER_TYPE_SELL_STOP_LIMIT) return false;
      double price=OrderGetDouble(ORDER_PRICE_OPEN);
      if(type==ORDER_TYPE_BUY_STOP_LIMIT || type==ORDER_TYPE_SELL_STOP_LIMIT)
         price=OrderGetDouble(ORDER_PRICE_STOPLIMIT);
      ENUM_ORDER_TYPE side=(type==ORDER_TYPE_BUY_LIMIT || type==ORDER_TYPE_BUY_STOP ||
                            type==ORDER_TYPE_BUY_STOP_LIMIT) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      if(!V32Exposure(OrderGetString(ORDER_SYMBOL),side,OrderGetDouble(ORDER_VOLUME_CURRENT),price,
                     OrderGetDouble(ORDER_SL),total,shared,metals)) return false;
   }
   double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   return equity>0 && total<=equity*InpV3PortfolioRisk/100.0 && shared<=equity*InpV3CurrencyRisk/100.0 &&
          (!V32Metal(_Symbol) || metals<=equity*InpV32MetalRisk/100.0);
}

bool V3TradeAllowed()
{
   return MQLInfoInteger(MQL_TESTER) ||
          (InpV3AllowDemo && V32DemoIdentity(AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO,
                                             AccountInfoInteger(ACCOUNT_LOGIN),AccountInfoString(ACCOUNT_SERVER),
                                             InpV32DemoLogin,InpV32DemoServer));
}
bool V3Quote(const datetime now,MqlTick &tick)
{
   return SymbolInfoTick(_Symbol,tick) && tick.bid>0 && tick.ask>=tick.bid &&
          tick.time>0 && now>=tick.time && now-tick.time<60;
}
bool V3M1Aligned(const V3Signal &s,const V3Context &c)
{
   if(!InpV3M1Confirm || s.method==V3_LIMIT) return true;
   return s.direction*c.m1.bos>0 || (c.m1.atr>0 && s.direction*c.m1.bias>0);
}
bool V3Protect(V3Signal &s,const V3Context &c,const V3Level &levels[])
{
   int direction=s.direction;
   // Targets use the first active opposing level. A closer internal level
   // can block a trade with an external objective if it leaves too little R.
   int kinds=V3_EXTERNAL|V3_ORB_LEVEL;
   if(s.model==V3_MOMENTUM || s.model==V3_CONTINUATION || s.model==V3_BREAKER ||
      s.model==V3_FVG || s.model==V3_IFVG || s.model==V3_OB || s.model==V3_BPR)
      kinds|=V3_INTERNAL;
   if(s.model==V3_SILVER || s.model==V3_JUDAS || s.model==V3_PO3)
      kinds=V3_ASIA|V3_ORB_LEVEL|V3_DAY;
   s.stop=(direction>0 ? PriceFloor(s.stop) : PriceCeil(s.stop));
   double risk=direction*(s.entry-s.stop);
   if(risk<=0) return false;
   // OTE uses a 1.272 impulse expansion projected from its origin/CE pair.
   if(s.model==V3_OTE)
   {
      double center=s.zone_center>0 ? s.zone_center : s.entry;
      s.liquidity=s.invalidation+direction*MathAbs(center-s.invalidation)*1.272/(1.0-(0.62+0.79)/2);
   }
   else s.liquidity=V3Nearest(levels,direction,s.entry,kinds);
   if(s.liquidity==0)
      s.liquidity=s.entry+direction*risk*MathMax(InpICTMinTargetR+1.0,s.trail_r+0.25);
   double obstacle=V3Nearest(levels,direction,s.entry,
                             V3_INTERNAL|V3_EXTERNAL|V3_ORB_LEVEL);
   s.target=s.liquidity;
   if(obstacle>0 && direction*(obstacle-s.target)<0) s.target=obstacle;
   s.target=(direction>0 ? PriceFloor(s.target) : PriceCeil(s.target));
   double cost=InpBreakEvenCostPoints*_Point;
   double reward=direction*(s.target-s.entry);
   s.eligible_target=s.target;
   s.score=V3Score(s,c,reward/risk);
   return reward-cost>=(risk+cost)*InpICTMinTargetR;
}

string V32SpreadFailure(const double spread,const double risk,const double reward)
{
   if(spread>InpMaxSpreadPoints*_Point) return "spread_points";
   if(risk<=0 || spread>risk*InpV3SpreadRisk) return "spread_to_stop";
   if(reward<=0 || spread>reward*InpV32SpreadReward) return "spread_to_reward";
   return "";
}

string V3Quality(V3Signal &s,const V3Context &c,const V3Level &levels[],const MqlTick &tick)
{
   bool limit=s.method==V3_LIMIT;
   int direction=s.direction;
   double quote=(direction>0 ? tick.ask : tick.bid);
   double reference=s.reference;
   s.entry=(limit ? (direction>0 ? PriceFloor(reference) : PriceCeil(reference)) : quote);
   bool reward=V3Protect(s,c,levels);
   double stop_distance=direction*(s.entry-s.stop),target_distance=direction*(s.target-s.entry);
   double spread=tick.ask-tick.bid;
   s.planned_entry=s.entry;
   s.spread_r=stop_distance>0 ? spread/stop_distance : 0;
   s.spread_reward=target_distance>0 ? spread/target_distance : 0;
   if(s.regime==V3_NEWS) return "news";
   if(V31LegacyEntry())
   {
      double lots=0;
      if(!CalculateOrder(g_sessions[s.session],direction,s.entry,s.stop,s.target,lots,MathAbs(s.trigger-
            (direction>0 ? g_sessions[s.session].high : g_sessions[s.session].low))) || s.target<=0)
         return "legacy_order";
      s.invalidation=s.stop;
      s.liquidity=s.target;
      s.planned_entry=s.entry;
      s.eligible_target=s.target;
      return V32SpreadFailure(spread,direction*(s.entry-s.stop),direction*(s.target-s.entry));
   }
   if(!reward) return "liquidity_or_stop";
   if(s.regime==V3_QUIET) return "low_volatility";
   if(InpV31ResearchCase>=V31_TREND_ONLY && InpV31ResearchCase<=V31_OPEN_ONLY &&
      (int)s.regime!=InpV31ResearchCase-V31_TREND_ONLY) return "regime_treatment";
   if(InpV31ResearchCase!=V31_OBSERVE_SCORE &&
      s.score<InpV3Score+V3_PROFILES[s.model].score_offset) return "quality";
   if(InpICTRequireKillzone && !ICTNYWindow(tick.time,false)) return "killzone";
   if(InpICTRequireHTFBias && direction*c.h1.bias<=0) return "H1_bias";
   if(!V3M1Aligned(s,c)) return "M1_confirmation";
   double gap=MinStopDistance(),risk=direction*(s.entry-s.stop);
   string spread_failure=V32SpreadFailure(spread,risk,target_distance);
   if(spread_failure!="") return spread_failure;
   if(limit)
   {
      if(direction*(quote-s.entry)<gap || risk<gap || direction*(s.target-s.entry)<gap)
         return "limit_distance";
      if(direction*(quote-s.entry)>InpV3LimitDistanceATR*c.atr) return "limit_distance_atr";
   }
   else
   {
      double chart_quote=tick.bid;
      if(s.trigger>0 && direction*(chart_quote-s.trigger)<=0) return "trigger_invalidated";
      if(direction*(quote-reference)>InpV3MaxChaseATR*c.atr ||
         (s.method==V3_BREAKOUT && direction*(quote-s.trigger)>InpV3MaxChaseATR*c.atr))
         return "late_quote";
      if(!StopsValid(direction,s.stop,s.target,tick)) return "broker_stops";
   }
   return "";
}

bool V3Size(const V3Signal &s,double &lots)
{
   ENUM_ORDER_TYPE type=(s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
   lots=VolumeFloor(MathMin(InpFixedLots,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX)));
   if(InpSizing==SIZE_EQUITY)
   {
      double raw=0,minimum_loss=0,loss=0;
      double budget=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;
      // Include configured per-lot-equivalent cost in the sizing distance.
      double effective_stop=s.stop-s.direction*InpBreakEvenCostPoints*_Point;
      if(ORB_RiskVolume(_Symbol,type,s.entry,effective_stop,budget,raw,lots,minimum_loss,loss)!=ORB_SIZE_OK)
         return false;
   }
   double volume_limit=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_LIMIT);
   if(volume_limit>0 && lots>volume_limit) lots=VolumeFloor(volume_limit);
   double margin=0;
   return lots>=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN) &&
          OrderCalcMargin(type,_Symbol,lots,s.entry,margin) && margin<=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
}
void V3ClearIntent()
{
   if(V3AccountValue("Intent")==Saved("V3Intent") && V3Save(g_v3_account+"Intent",0))
   {
      GlobalVariableDel(Key("V3Intent"));
      GlobalVariableDel(Key("V3Setup"));
      GlobalVariablesFlush();
   }
}
bool V3BeginIntent(const ulong setup)
{
   double token=V3AccountValue("Sequence")+1;
   bool ok=V3Save(g_v3_account+"Sequence",token) && V3Save(Key("V3Setup"),(double)setup) &&
           V3Save(Key("V3Intent"),token) && V3Save(g_v3_account+"Intent",token);
   GlobalVariablesFlush();
   return ok;
}
void V3ReconcileIntent()
{
   double token=Saved("V3Intent");
   if(token<=0 || token!=V3AccountValue("Intent") || !g_history_ok) return;
   ulong id=(ulong)Saved("V3Setup");
   bool found=false;
   for(int i=0;i<OrdersTotal() && !found;i++)
   {
      ulong ticket=OrderGetTicket(i);
      found=ticket>0 && OrderGetString(ORDER_SYMBOL)==_Symbol &&
            (ulong)OrderGetInteger(ORDER_MAGIC)==InpMagic && id==V3OrderID(ticket,OrderGetString(ORDER_COMMENT));
   }
   for(int i=0;i<HistoryOrdersTotal() && !found;i++)
   {
      ulong ticket=HistoryOrderGetTicket(i);
      found=ticket>0 && HistoryOrderGetString(ticket,ORDER_SYMBOL)==_Symbol &&
            (ulong)HistoryOrderGetInteger(ticket,ORDER_MAGIC)==InpMagic &&
            id==V3OrderID(ticket,HistoryOrderGetString(ticket,ORDER_COMMENT));
   }
   if(found && V3TryLock()) { V3ClearIntent(); V3Unlock(); }
}
bool V32ApplyOrderTarget(V3Signal &s,const MqlTick &tick)
{
   if(s.policy!=V32_FIXED_2R) return true;
   double target=s.entry+s.direction*2*MathAbs(s.entry-s.stop);
   s.target=s.direction>0 ? PriceCeil(target) : PriceFloor(target);
   if(s.method==V3_LIMIT) return s.direction*(s.target-s.entry)>=MinStopDistance();
   return StopsValid(s.direction,s.stop,s.target,tick);
}

string V3SubmitLocked(V3Signal &s,const datetime now)
{
   if(g_halt || !g_history_ok || SymbolBusy()) return "exposure_or_halt";
   if(V3AccountValue("Intent")>0) return "unreconciled_request";
   if(!V3DailyAllowed(now)) return "portfolio_daily_loss";
   if(now>=s.expiry || now>=EntryDeadline(g_sessions[s.session])) return "expired";
   if(GlobalVariableCheck(V3PlanKey(s.id,"z"))) return "duplicate_setup";
   if(SessionEntryBlocked(g_sessions[s.session])) return "session_cap_or_reservation";
   if(!V3TradeAllowed() || !MQLInfoInteger(MQL_TRADE_ALLOWED) ||
      !TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) ||
      !AccountInfoInteger(ACCOUNT_TRADE_EXPERT)) return "trading_disabled";
   bool limit=s.method==V3_LIMIT;
   if(limit && ((SymbolInfoInteger(_Symbol,SYMBOL_EXPIRATION_MODE)&SYMBOL_EXPIRATION_SPECIFIED)==0 ||
                (SymbolInfoInteger(_Symbol,SYMBOL_ORDER_MODE)&SYMBOL_ORDER_LIMIT)==0))
      return "broker_limit_or_expiration_unsupported";
   double lots=0;
   if(!V3Size(s,lots)) return "size_or_margin";
   if(!V3PortfolioAllowed(s.direction,s.entry,s.stop,lots)) return "portfolio_exposure";
   if(!V3Store(s,lots) || !V3BeginIntent(s.id)) return "durable_state_unavailable";
   string comment=g_sessions[s.session].tag+"|V"+(string)s.id;
   bool sent=false;
   if(limit)
   {
      sent=s.direction>0 ? g_trade.BuyLimit(lots,s.entry,_Symbol,s.stop,s.target,ORDER_TIME_SPECIFIED,s.expiry,comment) :
                           g_trade.SellLimit(lots,s.entry,_Symbol,s.stop,s.target,ORDER_TIME_SPECIFIED,s.expiry,comment);
   }
   else
      sent=g_trade.PositionOpen(_Symbol,s.direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,lots,
                                s.entry,s.stop,s.target,comment);
   uint code=g_trade.ResultRetcode();
   ulong order=g_trade.ResultOrder();
   if(sent && (TradeDone() || (limit && code==TRADE_RETCODE_PLACED)) && order>0)
   {
      s.order=order;
      if(V3Save(Key("VO"+(string)order),(double)s.id)) V3ClearIntent();
      g_dirty=true;
      Log(1,StringFormat("V3 %s %s order=%I64u strategy=%s score=%d",limit ? "pending" : "filled",
                         comment,order,V3_MODEL_NAMES[s.model],s.score));
      return limit ? "pending" : "filled";
   }
   Log(0,StringFormat("V3 request strategy=%s setup=%I64u retcode=%u %s",
                      V3_MODEL_NAMES[s.model],s.id,code,g_trade.ResultRetcodeDescription()));
   if(Uncertain() || code==0 || code==TRADE_RETCODE_PLACED || TradeDone()) return "uncertain";
   V3ClearIntent();
   // A definitively rejected request consumes this setup. A fresh formation
   // may still qualify independently.
   return "rejected";
}
string V3Submit(V3Signal &s,const datetime now,const V3Level &levels[])
{
   if(!V3TryLock()) return "portfolio_lock";
   string outcome="quote_unavailable";
   MqlTick tick={};
   if(V3Quote(now,tick))
   {
      // Keep the original trigger/reference. The executable market price was
      // set while scoring, and a fresh quote may now have changed.
      outcome=V3Quality(s,g_v3_context,levels,tick);
      if(outcome=="")
         outcome=V32ApplyOrderTarget(s,tick) ? V3SubmitLocked(s,now) : "exit_target_broker_distance";
   }
   V3Unlock();
   return outcome;
}

const string V31_CANCEL_REASONS[]={"broker","missing_plan","local_halt","portfolio_halt",
                                      "invalidation","spread_to_stop","deadline","news",
                                      "spread_points","spread_to_reward","sustained_volatility_spread"};
void V31PendingOutcome(const ulong ticket)
{
   if(Saved("VPO"+(string)ticket)>0 || !HistoryOrderSelect(ticket)) return;
   ENUM_ORDER_TYPE type=(ENUM_ORDER_TYPE)HistoryOrderGetInteger(ticket,ORDER_TYPE);
   if((type!=ORDER_TYPE_BUY_LIMIT && type!=ORDER_TYPE_SELL_LIMIT) ||
      HistoryOrderGetString(ticket,ORDER_SYMBOL)!=_Symbol ||
      (ulong)HistoryOrderGetInteger(ticket,ORDER_MAGIC)!=InpMagic) return;
   ulong id=V3OrderID(ticket,HistoryOrderGetString(ticket,ORDER_COMMENT));
   V3Signal s;
   if(!V3Load(id,s)) return;
   s.order=ticket;
   s.entry=HistoryOrderGetDouble(ticket,ORDER_PRICE_OPEN);
   datetime done=(datetime)HistoryOrderGetInteger(ticket,ORDER_TIME_DONE);
   ENUM_ORDER_STATE state=(ENUM_ORDER_STATE)HistoryOrderGetInteger(ticket,ORDER_STATE);
   int reason=(int)Saved("VPQ"+(string)ticket);
   string detail=(state==ORDER_STATE_CANCELED && reason>=0 && reason<ArraySize(V31_CANCEL_REASONS)) ?
                 V31_CANCEL_REASONS[reason] : "";
   V3Audit("pending_result",done,s,EnumToString(state),0,0,0,0,0,detail);
   FileFlush(g_v3_journal);
   Save("VPO"+(string)ticket,1);
   if(state==ORDER_STATE_CANCELED)
   {
      MqlTick tick={};
      if(SymbolInfoTick(_Symbol,tick)) V32StartPendingWatch(done,s,tick);
   }
   GlobalVariableDel(Key("VPS"+(string)ticket));
}

int V32PendingSpread(const ulong ticket,const V3Signal &s,const double price,
                     const MqlTick &tick,const datetime now)
{
   double risk=MathAbs(price-s.stop),reward=s.direction*(s.eligible_target-price);
   double spread=tick.ask-tick.bid;
   string failure=V32SpreadFailure(spread,risk,reward);
   if(failure=="spread_points") return 8;
   if(failure=="spread_to_reward") return 9;
   if(failure=="spread_to_stop") return 5;
   if(InpV32ResearchCase!=V32_VOLATILITY_SPREAD || g_atr<=0) return 0;
   string key="VPS"+(string)ticket;
   double soft=MathMin(0.90*risk*InpV3SpreadRisk,0.18*g_atr);
   if(spread<=soft)
   {
      if(Saved(key)>0) GlobalVariableDel(Key(key));
      return 0;
   }
   datetime started=(datetime)Saved(key);
   if(started<=0) { Save(key,(double)now); return 0; }
   return now-started>=5 ? 10 : 0;
}

void V3Pending(const datetime now)
{
   if(g_v3_account=="") return;
   V3ReconcileIntent();
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong ticket=OrderGetTicket(i);
      if(ticket==0 || OrderGetString(ORDER_SYMBOL)!=_Symbol || (ulong)OrderGetInteger(ORDER_MAGIC)!=InpMagic)
         continue;
      string comment=OrderGetString(ORDER_COMMENT);
      ulong id=V3OrderID(ticket,comment);
      if(id==0) continue;
      V3Signal s;
      bool valid=V3Load(id,s);
      MqlTick tick={};
      bool quoted=V3Quote(now,tick);
      double price=OrderGetDouble(ORDER_PRICE_OPEN);
      double close=iClose(_Symbol,PERIOD_M5,1);
      bool invalid=valid && close>0 && s.direction*(close-s.invalidation)<0;
      int spread=valid && quoted ? V32PendingSpread(ticket,s,price,tick,now) : 0;
      bool halt=V3AccountValue("D"+ORB_DateKey(ORB_Midnight(now))+"H")>0;
      int reason=0;
      if(!valid) reason=1;
      else if(g_halt) reason=2;
      else if(halt) reason=3;
      else if(invalid) reason=4;
      else if(spread>0) reason=spread;
      else if(now>=s.expiry) reason=6;
      else if(!NewsAllowed(now)) reason=7;
      if(reason==0) continue;
      if(!V3TradeAllowed() || (datetime)Saved("VC"+(string)ticket)==now) continue;
      Save("VC"+(string)ticket,(double)now);
      Save("VPQ"+(string)ticket,reason);
      if(InpV32JournalTrace && valid)
      {
         s.order=ticket;
         s.entry=price;
         double distance=MathAbs(price-s.stop),target_distance=s.direction*(s.eligible_target-price);
         s.spread_r=quoted && distance>0 ? (tick.ask-tick.bid)/distance : 0;
         s.spread_reward=quoted && target_distance>0 ? (tick.ask-tick.bid)/target_distance : 0;
         V3Audit("pending_cancel_request",now,s,V31_CANCEL_REASONS[reason]);
      }
      if(g_trade.OrderDelete(ticket) && TradeDone()) Log(1,"V3 pending cancelled order="+(string)ticket);
   }
}
#endif
