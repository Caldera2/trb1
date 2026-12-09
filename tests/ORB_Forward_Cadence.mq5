// Tester-only execution fixture: two distinct, protected setups are submitted
// sequentially on one symbol in one session using the frozen V3 submission path.
// It is not an EA strategy test and never runs on a connected broker account.
#define OnInit EA_OnInit
#define OnTick EA_OnTick
#define OnDeinit EA_OnDeinit
#define OnTradeTransaction EA_OnTradeTransaction
#include "../ORB_EA.mq5"
#undef OnInit
#undef OnTick
#undef OnDeinit
#undef OnTradeTransaction

int checks=0,failures=0;
bool completed=false;
bool sequential_done=false;
string first_result_global="",second_result_global="";

void Check(const bool passed,const string label)
{
   checks++;
   if(!passed) failures++;
   Print(passed ? "PASS " : "FAIL ",label);
}

V3Signal FixtureSignal(const V3Model model,const datetime now,const int ordinal)
{
   V3Signal s={};
   MqlTick tick={};
   SymbolInfoTick(_Symbol,tick);
   double distance=MathMax(35*_Point,MinStopDistance()+10*_Point);
   s.model=model;
   s.method=V3_MARKET;
   s.regime=V3_TREND;
   s.direction=1;
   s.session=0;
   s.session_id=0;
   s.mode=V32_ACTIVE;
   s.policy=V32_ADAPTIVE;
   s.score=90;
   s.origin=now-(ordinal+1)*300;
   s.id=V3SignalID(s.origin,model,s.direction);
   s.expiry=now+1800;
   s.end=now+1800;
   s.entry=tick.ask;
   s.reference=tick.ask;
   s.stop=NormalizeDouble(tick.bid-distance,_Digits);
   s.invalidation=s.stop;
   s.liquidity=NormalizeDouble(tick.ask+2*distance,_Digits);
   s.target=s.liquidity;
   s.first_r=1.0;
   s.second_r=2.0;
   s.trail_r=2.5;
   s.trail_atr=1.0;
   s.scale_pct=0.0;
   s.progress_r=0.35;
   s.stagnation=8;
   return s;
}

bool CloseFixturePosition()
{
   if(!PositionSelect(_Symbol)) return false;
   ulong ticket=(ulong)PositionGetInteger(POSITION_TICKET);
   return g_trade.PositionClose(ticket) && TradeDone();
}

bool PlaceProtectedDayLimit(const string symbol)
{
   MqlTick tick={};
   if(!SymbolInfoTick(symbol,tick) || tick.bid<=0 || tick.ask<tick.bid) return false;
   if((SymbolInfoInteger(symbol,SYMBOL_EXPIRATION_MODE)&SYMBOL_EXPIRATION_DAY)==0 ||
      (SymbolInfoInteger(symbol,SYMBOL_ORDER_MODE)&SYMBOL_ORDER_LIMIT)==0 ||
      !g_trade.SetTypeFillingBySymbol(symbol)) return false;
   int digits=(int)SymbolInfoInteger(symbol,SYMBOL_DIGITS);
   double point=SymbolInfoDouble(symbol,SYMBOL_POINT);
   double volume=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN);
   double distance=MathMax(60*point,(SymbolInfoInteger(symbol,SYMBOL_TRADE_STOPS_LEVEL)+10)*point);
   double entry=NormalizeDouble(tick.ask-250*point,digits);
   double stop=NormalizeDouble(entry-distance,digits);
   double target=NormalizeDouble(entry+2*distance,digits);
   double loss=0,margin=0;
   if(!OrderCalcProfit(ORDER_TYPE_BUY,symbol,volume,entry,stop,loss) || loss>=0 ||
      -loss>AccountInfoDouble(ACCOUNT_EQUITY)*0.001 ||
      !OrderCalcMargin(ORDER_TYPE_BUY,symbol,volume,entry,margin) || margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE))
      return false;
   bool sent=g_trade.BuyLimit(volume,entry,symbol,stop,target,ORDER_TIME_DAY,0,
                              "TRB1 cadence fixture|V"+(string)(GetTickCount64()%1000000000));
   return sent && (TradeDone() || g_trade.ResultRetcode()==TRADE_RETCODE_PLACED) && g_trade.ResultOrder()>0;
}

bool FixtureOrderExists(const string symbol)
{
   for(int i=OrdersTotal()-1;i>=0;i--)
      if(OrderGetTicket(i)>0 && OrderGetString(ORDER_SYMBOL)==symbol &&
         (ulong)OrderGetInteger(ORDER_MAGIC)==InpMagic) return true;
   return false;
}

void CleanupFixtureOrders()
{
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong order=OrderGetTicket(i);
      if(order>0 && (ulong)OrderGetInteger(ORDER_MAGIC)==InpMagic) g_trade.OrderDelete(order);
   }
}

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || _Symbol!="EURUSD" || InpEntryModel!=ENTRY_V3 ||
      InpMaxTrades!=0 || InpV3PortfolioPositions!=3 || InpSizing!=SIZE_EQUITY ||
      MathAbs(InpRiskPercent-0.10)>0.000001) return INIT_FAILED;
   if(EA_OnInit()!=INIT_SUCCEEDED) return INIT_FAILED;
   return INIT_SUCCEEDED;
}

void OnTick()
{
   if(completed) return;
   MqlTick tick={};
   if(!SymbolInfoTick(_Symbol,tick) || tick.bid<=0 || tick.ask<tick.bid) return;
   datetime now=TimeTradeServer();
   if(!sequential_done)
   {
   g_sessions[0].id=9001;
   g_sessions[0].tag="ORB|CADENCE|";
   g_sessions[0].valid=true;
   g_sessions[0].ready=true;
   g_sessions[0].trades=0;
   g_sessions[0].w.cutoff=now+3600;
   g_sessions[0].w.exit_time=now+3600;
   g_sessions[0].w.end=now+3600;
   g_history_ok=true;
   g_halt=false;
   g_dirty=false;

   V3Signal first=FixtureSignal(V3_ORB,now,0);
   bool locked=V3TryLock();
   Check(locked,"fixture acquires the shared portfolio lock");
   string first_result=locked ? V3SubmitLocked(first,now) : "portfolio_lock";
   first_result_global=first_result;
   if(locked) V3Unlock();
   Check(first_result=="filled","first qualified ORB setup fills with the frozen risk and execution guards");
   bool protected_first=PositionSelect(_Symbol) && PositionGetDouble(POSITION_SL)>0 && PositionGetDouble(POSITION_TP)>0;
   Check(protected_first,"first simulated position has broker-side SL and TP");
   bool closed_first=CloseFixturePosition();
   Check(closed_first && !PositionSelect(_Symbol),"first position closes before the next same-symbol setup");

   locked=V3TryLock();
   string duplicate=locked ? V3SubmitLocked(first,now+1) : "portfolio_lock";
   if(locked) V3Unlock();
   Check(duplicate=="duplicate_setup","a consumed setup cannot submit again after its position closes");

   V3Signal second=FixtureSignal(V3_FVG,now+2,1);
   locked=V3TryLock();
   string second_result=locked ? V3SubmitLocked(second,now+2) : "portfolio_lock";
   second_result_global=second_result;
   if(locked) V3Unlock();
   Check(second_result=="filled","a fresh FVG setup fills in the same session after ORB closes");
   Check(PositionSelect(_Symbol) && PositionGetDouble(POSITION_SL)>0 && PositionGetDouble(POSITION_TP)>0,
         "second strategy remains protected while later scans continue");
   Check(!V3PortfolioAllowed(1,tick.ask,tick.bid-10000*_Point,0.01),
         "oversized proposed portfolio risk is rejected");
   Check(CloseFixturePosition() && !PositionSelect(_Symbol),"fixture leaves no open simulated exposure");
   Check(first.id!=second.id && V3PlanKey(first.id,"z")!=V3PlanKey(second.id,"z"),
         "new strategy uses a distinct durable setup identity");
      sequential_done=true;
   }

   // The tester can report a different instrument's session as closed on an
   // early tick. Retry on subsequent host ticks without creating duplicates.
   if(!FixtureOrderExists("EURUSD") && !PlaceProtectedDayLimit("EURUSD")) return;
   if(!FixtureOrderExists("GBPUSD") && !PlaceProtectedDayLimit("GBPUSD")) return;
   if(!FixtureOrderExists("USDJPY") && !PlaceProtectedDayLimit("USDJPY")) return;
   Check(FixtureOrderExists("EURUSD"),"first instrument accepts a minimum-volume protected DAY order");
   Check(FixtureOrderExists("GBPUSD"),"second instrument remains eligible while first order is open");
   Check(FixtureOrderExists("USDJPY"),"third instrument remains eligible at the portfolio cap");
   Check(OrdersTotal()==3,"three independent protected opportunities coexist across instruments");
   Check(!V3PortfolioAllowed(1,tick.ask,tick.bid-60*_Point,0.01),
         "fourth simultaneous position or pending order is blocked portfolio-wide");
   Check(SymbolBusy(),"same-symbol occupied guard blocks a duplicate setup on the host instrument");
   CleanupFixtureOrders();
   Check(OrdersTotal()==0,"all fixture-owned multi-symbol pending orders are canceled");
   completed=true;
   PrintFormat("TRB1_FORWARD_CADENCE checks=%d failures=%d first=%s second=%s",
               checks,failures,first_result_global,second_result_global);
}

void OnDeinit(const int reason)
{
   if(PositionSelect(_Symbol) && (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagic)
      g_trade.PositionClose((ulong)PositionGetInteger(POSITION_TICKET));
   CleanupFixtureOrders();
   EA_OnDeinit(reason);
}
