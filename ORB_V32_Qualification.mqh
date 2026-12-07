#ifndef ORB_V32_QUALIFICATION_MQH
#define ORB_V32_QUALIFICATION_MQH

enum V32Case
{
   V32_REFERENCE=0, V32_TURTLE_ORIGINAL=1, V32_TURTLE_CONFIRMED=2, V32_TURTLE_SHADOW=3,
   V32_TURTLE_ONLY_ORIGINAL=4, V32_TURTLE_ONLY_CONFIRMED=5, V32_EXIT_FIRST=6,
   V32_EXIT_LAST=12, V32_MARKET_CONFIRMATION=13, V32_NEAR_LIMIT=14, V32_VOLATILITY_SPREAD=15,
   V32_RARE_FIRST=16, V32_RARE_LAST=22, V32_RESTRICT_TURTLE=23
};
const V3Model V32_RARE_MODELS[7]={V3_SILVER,V3_IFVG,V3_BREAKER,V3_MMBM,V3_MMSM,V3_BPR,V3_MITIGATION};
const string V32_MODE_NAMES[3]={"Active","Shadow","Restricted"};
const string V32_EXIT_NAMES[8]={"Adaptive","Fixed2R","Liquidity","DelayedBreakEven",
                                "StructuralTrail","NoPartial","FailedSetup","VolatilityTrail"};

string g_v32_cells[];
V32Exit g_v32_policies[V3_MODEL_COUNT];
long g_v32_scans[2][2],g_v32_context_gaps=0;
long g_v32_windows[V3_MODEL_COUNT][2][2];
long g_v32_turtle[3][2][2];

int V32ModelIndex(const string name)
{
   for(int i=0;i<V3_MODEL_COUNT;i++) if(V3_MODEL_NAMES[i]==name) return i;
   return -1;
}
int V32RegimeIndex(const string name)
{
   for(int i=0;i<ArraySize(V3_REGIME_NAMES);i++) if(V3_REGIME_NAMES[i]==name) return i;
   return -1;
}
int V32PolicyIndex(const string name)
{
   for(int i=0;i<ArraySize(V32_EXIT_NAMES);i++) if(V32_EXIT_NAMES[i]==name) return i;
   return -1;
}
string V32Trim(string value)
{
   StringTrimLeft(value);
   StringTrimRight(value);
   return value;
}
bool V32ParseSettings()
{
   string entries[];
   int count=StringSplit(InpV32ExitProfiles,',',entries);
   bool assigned[V3_MODEL_COUNT]={};
   for(int i=0;i<count;i++)
   {
      string pair[];
      if(StringSplit(entries[i],'=',pair)!=2) return false;
      int model=V32ModelIndex(V32Trim(pair[0])),policy=V32PolicyIndex(V32Trim(pair[1]));
      if(model<0 || policy<0 || assigned[model]) return false;
      assigned[model]=true;
      g_v32_policies[model]=(V32Exit)policy;
   }
   count=StringSplit(InpV32ValidatedCells,',',g_v32_cells);
   for(int i=0;i<count;i++)
   {
      g_v32_cells[i]=V32Trim(g_v32_cells[i]);
      string fields[];
      if(StringSplit(g_v32_cells[i],'/',fields)!=5 || V32ModelIndex(fields[0])<0 ||
         StringLen(fields[1])==0 || (fields[2]!="L" && fields[2]!="S") ||
         V32RegimeIndex(fields[3])<0 || (fields[4]!="A" && fields[4]!="B")) return false;
   }
   return true;
}
bool V32CellAllowed(const V3Signal &signal,const string symbol)
{
   string name=V3_MODEL_NAMES[signal.model]+"/"+symbol+"/"+(signal.direction>0 ? "L" : "S")+"/"+
               V3_REGIME_NAMES[signal.regime]+"/"+(signal.session_id==0 ? "A" : "B");
   for(int i=0;i<ArraySize(g_v32_cells);i++) if(g_v32_cells[i]==name) return true;
   return false;
}
V32Mode V32ModeFor(const V3Model model,const bool enabled)
{
   int treatment=InpV32ResearchCase;
   if(treatment==V32_TURTLE_ONLY_ORIGINAL || treatment==V32_TURTLE_ONLY_CONFIRMED)
      return model==V3_TURTLE && enabled ? V32_ACTIVE : V32_SHADOW;
   if(treatment>=V32_RARE_FIRST && treatment<=V32_RARE_LAST)
      return model==V32_RARE_MODELS[treatment-V32_RARE_FIRST] && enabled ? V32_ACTIVE : V32_SHADOW;
   if(!enabled) return V32_SHADOW;
   if(model==V3_TURTLE)
   {
      if(treatment==V32_TURTLE_ORIGINAL || treatment==V32_TURTLE_CONFIRMED) return V32_ACTIVE;
      if(treatment==V32_TURTLE_SHADOW) return V32_SHADOW;
      if(treatment==V32_RESTRICT_TURTLE) return V32_RESTRICTED;
   }
   uint bit=1<<((int)model);
   if((InpV32RestrictedMask&bit)!=0) return V32_RESTRICTED;
   if((InpV32ShadowMask&bit)!=0) return V32_SHADOW;
   return V32_ACTIVE;
}
V32Exit V32ExitFor(const V3Model model)
{
   if(InpV33ExitCase==1) return V32_LIQUIDITY;
   if(InpV33ExitCase==2) return V32_VOLATILITY_TRAIL;
   if(InpV32ResearchCase>=V32_EXIT_FIRST && InpV32ResearchCase<=V32_EXIT_LAST)
      return (V32Exit)(1+InpV32ResearchCase-V32_EXIT_FIRST);
   return g_v32_policies[model];
}
bool V32TurtleNeedsConfirmation()
{
   if(InpV32ResearchCase==V32_TURTLE_CONFIRMED || InpV32ResearchCase==V32_TURTLE_ONLY_CONFIRMED) return true;
   if(InpV32ResearchCase==V32_TURTLE_ORIGINAL || InpV32ResearchCase==V32_TURTLE_ONLY_ORIGINAL ||
      InpV32ResearchCase==V32_TURTLE_SHADOW) return false;
   return InpV32TurtleConfirmed;
}
bool V32MarketConfirmation()
{ return InpV32ResearchCase==V32_MARKET_CONFIRMATION; }

bool V32Metal(const string symbol)
{
   string base=SymbolInfoString(symbol,SYMBOL_CURRENCY_BASE);
   return base=="XAU" || base=="XAG" || base=="XPT" || base=="XPD";
}
bool V32DemoIdentity(const bool demo,const long login,const string server,
                    const long intended_login,const string intended_server)
{
   return demo && intended_login>0 && intended_server!="" &&
          login==intended_login && server==intended_server;
}
#endif
