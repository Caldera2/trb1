#ifndef ORB_V31_MANAGEMENT_MQH
#define ORB_V31_MANAGEMENT_MQH

enum V31ExitPhase { V31_IDLE, V31_PREPARED, V31_SUBMITTING, V31_FINISHED };
enum V31BrokerProof { V31_NO_PROOF, V31_EXECUTED, V31_REFUSED };
enum V31ExitAction { V31_PARTIAL_ONE=1, V31_PARTIAL_TWO=2, V31_FULL=3 };

struct V31ExitIntent
{
   V31ExitPhase phase;
   double before,amount;
   datetime sent_at;
   int sequence;
};
struct V31Excursion
{
   V3Signal signal;
   ulong position;
   datetime closed,until;
   double exit_price,risk,mfe,mae;
   int samples;
};
V31Excursion g_v31_excursions[];

string V31ExitKey(const ulong id,const V31ExitAction action,const string field)
{ return Key(PositionKey(id,"Y"+IntegerToString(action)+field)); }

double V31ExitValue(const ulong id,const V31ExitAction action,const string field)
{
   double value=0;
   GlobalVariableGet(V31ExitKey(id,action,field),value);
   return value;
}
bool V31ExitWrite(const ulong id,const V31ExitAction action,const string field,const double value)
{ return V3Save(V31ExitKey(id,action,field),value); }

V31ExitIntent V31ReadIntent(const ulong id,const V31ExitAction action)
{
   V31ExitIntent draft;
   draft.phase=(V31ExitPhase)(int)V31ExitValue(id,action,"S");
   draft.before=V31ExitValue(id,action,"B");
   draft.amount=V31ExitValue(id,action,"A");
   draft.sent_at=(datetime)V31ExitValue(id,action,"T");
   draft.sequence=(int)V31ExitValue(id,action,"Q");
   return draft;
}
bool V31WritePhase(const ulong id,const V31ExitAction action,const V31ExitPhase phase)
{
   bool written=V31ExitWrite(id,action,"S",phase);
   GlobalVariablesFlush();
   return written;
}
bool V31Prepare(const ulong id,const V31ExitAction action,const double before,const double amount)
{
   int sequence=(int)V31ExitValue(id,action,"Q")+1;
   return V31ExitWrite(id,action,"B",before) && V31ExitWrite(id,action,"A",amount) &&
          V31ExitWrite(id,action,"Q",sequence) && V31WritePhase(id,action,V31_PREPARED);
}
V31ExitPhase V31RecoveryPhase(const V31ExitPhase phase,const V31BrokerProof proof,
                              const bool volume_fell,const bool full)
{
   if(phase!=V31_SUBMITTING) return phase;
   if(proof==V31_EXECUTED || volume_fell) return full ? V31_IDLE : V31_FINISHED;
   if(proof==V31_REFUSED) return V31_IDLE;
   return V31_SUBMITTING;
}
string V31ExitToken(const V31ExitAction action,const V31ExitIntent &request)
{ return "|"+IntegerToString(action)+"."+IntegerToString(request.sequence); }

V31BrokerProof V31ExitProof(const ulong id,const V31ExitAction action,const V31ExitIntent &request)
{
   if(!HistorySelectByPosition(id)) return V31_NO_PROOF;
   string token=V31ExitToken(action,request);
   V31BrokerProof proof=V31_NO_PROOF;
   for(int i=HistoryDealsTotal()-1;i>=0 && proof==V31_NO_PROOF;i--)
   {
      ulong deal=HistoryDealGetTicket(i);
      ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal,DEAL_ENTRY);
      if((entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY) &&
         HistoryDealGetInteger(deal,DEAL_TIME)>=request.sent_at &&
         StringFind(HistoryDealGetString(deal,DEAL_COMMENT),token)>=0)
         proof=V31_EXECUTED;
   }
   for(int i=HistoryOrdersTotal()-1;i>=0 && proof==V31_NO_PROOF;i--)
   {
      ulong order=HistoryOrderGetTicket(i);
      if(HistoryOrderGetInteger(order,ORDER_TIME_SETUP)<request.sent_at ||
         StringFind(HistoryOrderGetString(order,ORDER_COMMENT),token)<0) continue;
      ENUM_ORDER_STATE state=(ENUM_ORDER_STATE)HistoryOrderGetInteger(order,ORDER_STATE);
      if(state==ORDER_STATE_FILLED || state==ORDER_STATE_PARTIAL) proof=V31_EXECUTED;
      if(state==ORDER_STATE_REJECTED || state==ORDER_STATE_CANCELED || state==ORDER_STATE_EXPIRED)
         proof=V31_REFUSED;
   }
   if(!HistorySelect(0,TimeCurrent()+60)) g_dirty=true;
   return proof;
}
V31ExitPhase V31Resolve(const ulong id,const V31ExitAction action,const double volume,const datetime now)
{
   V31ExitIntent pending=V31ReadIntent(id,action);
   if(pending.phase!=V31_SUBMITTING) return pending.phase;
   const double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   bool reduced=volume<pending.before-step*0.5;
   if(!reduced && now-pending.sent_at<2) return pending.phase;
   if(!reduced && (datetime)V31ExitValue(id,action,"C")==now) return pending.phase;
   if(!reduced) V31ExitWrite(id,action,"C",(double)now);
   V31BrokerProof proof=reduced ? V31_EXECUTED : V31ExitProof(id,action,pending);
   // A filled order can appear before the position volume is synchronized.
   // For full closes wait for volume reconciliation before sending the remainder.
   if(action==V31_FULL && proof==V31_EXECUTED && !reduced) return pending.phase;
   V31ExitPhase next=V31RecoveryPhase(pending.phase,proof,reduced,action==V31_FULL);
   if(next!=pending.phase)
   {
      if(!GlobalVariableSetOnCondition(V31ExitKey(id,action,"S"),next,pending.phase))
         return V31ReadIntent(id,action).phase;
      GlobalVariablesFlush();
   }
   return next;
}
bool V31Fault(const int requested,const V31ExitAction action)
{
   static bool injected=false;
   int specific=requested+(action==V31_FULL ? 2 : 4);
   if(injected || !MQLInfoInteger(MQL_TESTER) ||
      (InpV31Fault!=requested && InpV31Fault!=specific)) return false;
   injected=true;
   Print("V31_FAULT ",InpV31Fault," action=",EnumToString(action),
         requested==1 ? " before submission" : " accepted response withheld");
   return true;
}
void V31SubmitExitLocked(const ulong ticket,const ulong id,const V31ExitAction action,const double amount,
                    const string reason,const datetime now)
{
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return;
   double volume=PositionGetDouble(POSITION_VOLUME);
   V31ExitPhase phase=V31Resolve(id,action,volume,now);
   if(phase==V31_SUBMITTING || phase==V31_FINISHED ||
      now-(datetime)V31ExitValue(id,action,"T")<5) return;
   if(phase==V31_IDLE && !V31Prepare(id,action,volume,amount)) return;
   if(V31Fault(1,action)) return;
   V31ExitIntent prepared=V31ReadIntent(id,action);
   if(MathAbs(prepared.before-volume)>SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP)*0.5)
   {
      V31WritePhase(id,action,action==V31_FULL ? V31_IDLE : V31_FINISHED);
      return;
   }
   if(!V31ExitWrite(id,action,"T",(double)now) || !V31WritePhase(id,action,V31_SUBMITTING)) return;
   string comment="TRB1|"+reason+V31ExitToken(action,prepared);
   bool sent=(action==V31_FULL ? g_trade.CloseTagged(ticket,InpDeviationPoints,comment) :
                               g_trade.Reduce(ticket,prepared.amount,comment));
   uint code=g_trade.ResultRetcode();
   if(sent && TradeDone())
   {
      g_dirty=true;
      if(V31Fault(2,action)) return;
      if(action!=V31_FULL) V31WritePhase(id,action,V31_FINISHED);
      return;
   }
   // An ambiguous request stays blocked until an order, deal or volume change
   // provides proof. A crash between PREPARED and SUBMITTING is replayable.
   if(!g_trade.ExitAttempted() ||
      (!Uncertain() && code!=0 && code!=TRADE_RETCODE_PLACED && !TradeDone()))
      V31WritePhase(id,action,V31_IDLE);
}

void V31SubmitExit(const ulong ticket,const ulong id,const V31ExitAction action,const double amount,
                    const string reason,const datetime now)
{
   if(!V3TryLock()) return;
   V31SubmitExitLocked(ticket,id,action,amount,reason,now);
   V3Unlock();
}

void V3ScaleOut(const ulong ticket,const ulong id,const V31ExitAction action,
                const double initial,const double percent,const bool reached,const datetime now)
{
   if(percent==0 || !PositionSelectByTicket(ticket) || !ManagedSelected()) return;
   double volume=PositionGetDouble(POSITION_VOLUME);
   V31ExitPhase phase=V31Resolve(id,action,volume,now);
   if(!reached || phase==V31_SUBMITTING || phase==V31_FINISHED) return;
   // A V3.0 flag cannot distinguish sent from unsent. Consume the legacy stage
   // instead of risking a duplicate partial during an upgrade.
   string old=PositionKey(id,action==V31_PARTIAL_ONE ? "V1" : "V2");
   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double amount=VolumeFloor(initial*percent/100);
   if(Saved(old)!=0 || amount<minimum || volume-amount<minimum-1e-8)
   { V31WritePhase(id,action,V31_FINISHED); return; }
   V31SubmitExit(ticket,id,action,amount,action==V31_PARTIAL_ONE ? "P1" : "P2",now);
}
void V3Close(const ulong ticket,const ulong id,const string reason,const datetime now)
{
   if(!PositionSelectByTicket(ticket) || !ManagedSelected()) return;
   double volume=PositionGetDouble(POSITION_VOLUME);
   if(V31Resolve(id,V31_PARTIAL_ONE,volume,now)==V31_SUBMITTING ||
      V31Resolve(id,V31_PARTIAL_TWO,volume,now)==V31_SUBMITTING) return;
   double old=Saved(PositionKey(id,"VX"));
   if(old>0 && volume>=old-SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP)*0.5) return;
   V31SubmitExit(ticket,id,V31_FULL,volume,reason,now);
}
void V31Milestones(const V3Signal &s,const double reward_r,double &first,double &second,double &trail)
{
   double factor=1.0;
   if(InpV31ResearchCase!=V31_FIXED_MILESTONES && reward_r<=s.trail_r)
      factor=MathMax(0,0.90*reward_r/s.trail_r);
   first=s.first_r*factor;
   second=s.second_r*factor;
   trail=s.trail_r*factor;
}
void V31StartExcursion(const TradeRecord &r,const V3Signal &s)
{
   if(!InpV31Excursions || StringFind(r.exit_reason,"TRB1|STAGNATION")!=0 || r.exit_price<=0) return;
   double risk=s.direction*(r.entry_price-s.stop);
   if(risk<=0) return;
   int n=ArraySize(g_v31_excursions);
   ArrayResize(g_v31_excursions,n+1);
   g_v31_excursions[n].signal=s;
   g_v31_excursions[n].position=r.id;
   g_v31_excursions[n].closed=r.closed;
   g_v31_excursions[n].until=r.closed+3600;
   g_v31_excursions[n].exit_price=r.exit_price;
   g_v31_excursions[n].risk=risk;
}
void V31ObserveExcursions(const datetime now,const bool finishing=false)
{
   if(ArraySize(g_v31_excursions)==0) return;
   MqlTick tick={};
   bool quoted=V3Quote(now,tick);
   for(int i=ArraySize(g_v31_excursions)-1;i>=0;i--)
   {
      if(finishing || now>=g_v31_excursions[i].until)
      {
         V31Excursion sample=g_v31_excursions[i];
         V3Audit("excursion",sample.closed,sample.signal,finishing || sample.samples==0 ? "truncated" : "60_min",
                 sample.position,0,0,0,0,"stagnation",sample.exit_price,sample.mfe,sample.mae);
         ArrayRemove(g_v31_excursions,i,1);
         continue;
      }
      if(!quoted || tick.time<=g_v31_excursions[i].closed) continue;
      int side=g_v31_excursions[i].signal.direction;
      double price=side>0 ? tick.bid : tick.ask;
      double move=side*(price-g_v31_excursions[i].exit_price)/g_v31_excursions[i].risk;
      g_v31_excursions[i].mfe=MathMax(g_v31_excursions[i].mfe,move);
      g_v31_excursions[i].mae=MathMin(g_v31_excursions[i].mae,move);
      g_v31_excursions[i].samples++;
   }
}
#endif
