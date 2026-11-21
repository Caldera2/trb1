# Verified source excerpts

Source SHA-256: 
1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837


```text
85: input group "08 Spread, news, weekday and gap filters"
86: input bool InpSpreadFilter=true;
87: input double InpMaxSpreadPoints=40;            // Broker points; configure for actual symbol
88: input bool InpNewsFilter=false;                // Enable only with working calendar/manual fallback
89: input int InpNewsBeforeMinutes=30;
90: input int InpNewsAfterMinutes=30;
91: input string InpNewsCurrencies="";             // Empty=symbol base/profit; else e.g. USD,EUR
92: input string InpManualBlackouts="";            // Server times: HH:MM-HH:MM;YYYY.MM.DD HH:MM/YYYY.MM.DD HH:MM
```

```text
110: // ---------------- Logger ----------------
111: void Log(const int level,const string message)
112: { if(level<=InpVerbosity) Print("ORB [",_Symbol," / ",InpMagic,"] ",message); }
113: 
114: bool Filter(const bool pass,const string name)
115: { Log(pass ? 2 : 1,(pass ? "PASS " : "BLOCK ")+name); return pass; }
```

```text
391: bool ParseBlackouts()
392: {
393:    ArrayResize(g_blackouts,0);
394:    if(InpManualBlackouts=="") return true;
395:    string items[]; int n=StringSplit(InpManualBlackouts,';',items);
396:    for(int i=0;i<n;i++)
397:    {
398:       string item=items[i]; StringTrimLeft(item); StringTrimRight(item);
399:       Blackout b; ZeroMemory(b);
400:       int split=StringFind(item,"/");
401:       if(split>=0)
402:       {
403:          string a=StringSubstr(item,0,split),z=StringSubstr(item,split+1);
404:          StringTrimRight(a); StringTrimLeft(z);
405:          b.from=StringToTime(a); b.to=StringToTime(z); b.daily=false;
406:          if(StringLen(a)!=16 || StringLen(z)!=16 || b.from<=0 || b.to<=b.from ||
407:             TimeToString(b.from,TIME_DATE|TIME_MINUTES)!=a || TimeToString(b.to,TIME_DATE|TIME_MINUTES)!=z) return false;
408:       }
409:       else
410:       {
411:          if(StringLen(item)!=11 || StringSubstr(item,5,1)!="-" ||
412:             !ORB_HHMM(StringSubstr(item,0,5),b.first) || !ORB_HHMM(StringSubstr(item,6,5),b.last) || b.first==b.last) return false;
413:          b.daily=true;
414:       }
415:       int k=ArraySize(g_blackouts); ArrayResize(g_blackouts,k+1); g_blackouts[k]=b;
416:    }
417:    return true;
418: }
419: 
420: bool ManualBlocked(const datetime now)
421: {
422:    MqlDateTime d; TimeToStruct(now,d); int m=d.hour*60+d.min;
423:    for(int i=0;i<ArraySize(g_blackouts);i++)
424:    {
425:       if(!g_blackouts[i].daily && now>=g_blackouts[i].from && now<g_blackouts[i].to) return true;
426:       if(g_blackouts[i].daily)
427:       {
428:          int a=g_blackouts[i].first,b=g_blackouts[i].last;
429:          if(a<b ? (m>=a && m<b) : (m>=a || m<b)) return true;
430:       }
431:    }
432:    return false;
433: }
434: 
435: bool NewsAllowed(const datetime now)
436: {
437:    if(!InpNewsFilter) return true;
438:    if(ManualBlocked(now)) return Filter(false,"manual news blackout");
439:    if(now<g_news_expiry) return Filter(g_news_ok,g_news_reason);
440:    g_news_expiry=now+60;
441:    string currencies=InpNewsCurrencies;
442:    if(currencies=="") currencies=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE)+","+SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT);
443:    string codes[]; int count=StringSplit(currencies,',',codes);
444:    bool available=!MQLInfoInteger(MQL_TESTER),blocked=false;
445:    for(int i=0;i<count && available;i++)
446:    {
447:       StringTrimLeft(codes[i]); StringTrimRight(codes[i]);
448:       MqlCalendarValue values[];
449:       ResetLastError();
450:       int n=CalendarValueHistory(values,now-InpNewsAfterMinutes*60,now+InpNewsBeforeMinutes*60+60,NULL,codes[i]);
451:       if(n<0) { available=false; break; }
452:       for(int j=0;j<n;j++)
453:       {
454:          MqlCalendarEvent event;
455:          if(!CalendarEventById(values[j].event_id,event)) { available=false; break; }
456:          if(event.importance==CALENDAR_IMPORTANCE_HIGH &&
457:             now>=values[j].time-InpNewsBeforeMinutes*60 && now<=values[j].time+InpNewsAfterMinutes*60+60) blocked=true;
458:       }
459:    }
460:    g_news_ok=available ? !blocked : ArraySize(g_blackouts)>0;
461:    g_news_reason=available ? "high-impact calendar window" :
462:                   (g_news_ok ? "calendar unavailable: manual blackout fallback" : "calendar unavailable and no manual fallback");
463:    return Filter(g_news_ok,g_news_reason);
```

```text
484: bool EntryFilters(const Session &s,const int direction,const double reference,const datetime now)
485: {
486:    if(InpWeekdayFilter && !Filter(WeekdayAllowed(s.w.day),"session weekday")) return false;
487:    MqlTick tick; if(!SymbolInfoTick(_Symbol,tick)) return Filter(false,"quotes unavailable");
488:    double spread=(tick.ask-tick.bid)/_Point;
489:    if(InpSpreadFilter && !Filter(spread<=InpMaxSpreadPoints,
490:       StringFormat("spread points actual=%.2f max=%.2f",spread,InpMaxSpreadPoints))) return false;
491:    if(!NewsAllowed(now)) return false;
492:    if(InpEMAFilter)
493:    {
494:       double ema=0;
495:       if(!BufferValue(g_ema_handle,1,ema)) return Filter(false,"EMA history unavailable");
496:       if(!Filter(direction*(reference-ema)>0,"closed higher-timeframe EMA")) return false;
497:    }
```

```text
790:          direction=ClosedDirection(g_sessions[i],bars[1],bars[2],bars[0].time,now,buffer);
791:       }
792:       // Keep touch baselines current while a position is open; never replay a
793:       // crossing that occurred before the position finished closing.
794:       if(busy || direction==0 || g_sessions[i].attempt_bar==current_bar) continue;
795:       g_sessions[i].attempt_bar=current_bar; Save("A"+g_sessions[i].tag,(double)current_bar);
796:       if(!EntryFilters(g_sessions[i],direction,price,now)) continue;
797:       Log(1,g_sessions[i].tag+(touch ? " touch crossing " : " confirmed close crossing ")+(direction>0 ? "LONG" : "SHORT"));
798:       OpenTrade(g_sessions[i],direction,now);
```

```text
956: void ManagePositions(const datetime now)
957: {
958:    if(g_baseline>0 && AccountInfoDouble(ACCOUNT_EQUITY)<=g_baseline*(1.0-InpMaxDailyLoss/100.0) && !g_halt)
959:    {
960:       g_halt=true; g_halt_cause=HALT_DAILY_LOSS;
961:       Save("H"+ORB_DateKey(g_day),1); Save("HC"+ORB_DateKey(g_day),g_halt_cause); GlobalVariablesFlush();
962:       Log(0,StringFormat("DAILY EQUITY LOSS LIMIT: equity=%.2f baseline=%.2f threshold=%.2f loss_limit_pct=%.2f; close owned exposure and halt until next broker day",
963:           AccountInfoDouble(ACCOUNT_EQUITY),g_baseline,g_baseline*(1.0-InpMaxDailyLoss/100.0),InpMaxDailyLoss));
964:    }
965:    for(int i=PositionsTotal()-1;i>=0;i--)
966:    {
967:       ulong ticket=PositionGetTicket(i);
968:       if(ticket==0 || !ManagedSelected()) continue;
969:       if(g_halt)
970:       {
971:          CloseManaged(ticket,g_halt_cause==HALT_DAILY_LOSS ? "daily halt" :
972:                       (g_halt_cause==HALT_CONSECUTIVE ? "consecutive-loss halt" : "persisted risk halt"));
973:          continue;
974:       }
975:       if(PositionGetDouble(POSITION_SL)<=0) { CloseManaged(ticket,"missing mandatory hard SL"); continue; }
976:       if(!RecoverPosition(ticket)) { CloseManaged(ticket,"original risk/session cannot be recovered safely"); continue; }
977:       if(!PositionSelectByTicket(ticket)) continue;
978:       ulong id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
979:       datetime end=(datetime)Saved(PositionKey(id,"E"));
980:       if((InpHardExit || InpTargetMode==TARGET_SESSION) && now>=end)
981:       { CloseManaged(ticket,"session hard time exit"); continue; }
982:       int direction=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
983:       double entry=PositionGetDouble(POSITION_PRICE_OPEN),sl=PositionGetDouble(POSITION_SL);
984:       MqlTick tick; if(!SymbolInfoTick(_Symbol,tick)) continue;
985:       double market=(direction>0 ? tick.bid : tick.ask),risk=Saved(PositionKey(id,"R"));
986:       double tick_size=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
987:       if(InpPartial && RiskMultipleReached(direction,market,entry,risk,InpPartialR,tick_size) &&
988:          Saved(PositionKey(id,"P"))==0) PartialClose(ticket,id);
989:       double candidate=sl;
990:       bool reached=(Saved(PositionKey(id,"B"))>0);
991:       if(!reached && RiskMultipleReached(direction,market,entry,risk,InpBreakEvenR,tick_size))
992:       { Save(PositionKey(id,"B"),1); GlobalVariablesFlush(); reached=true; }
993:       if(InpBreakEven && reached) candidate=(direction>0 ? MathMax(candidate,entry) : MathMin(candidate,entry));
994:       // Trailing begins only once break-even is actually installed at the broker.
995:       if(InpTrailing!=TRAIL_OFF && reached && direction*(sl-entry)>=-SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)*0.1)
996:       {
997:          double distance=(InpTrailing==TRAIL_ATR ? g_atr*InpTrailATR : Saved(PositionKey(id,"W"))*InpTrailRange);
998:          if(distance>0)
999:          {
1000:             double trail=market-direction*distance;
1001:             candidate=(direction>0 ? MathMax(candidate,trail) : MathMin(candidate,trail));
1002:          }
1003:       }
1004:       ImproveStop(ticket,direction,candidate);
1005:    }
```

```text
1073:       InpVolatilityLow>=InpVolatilityHigh || InpMaxSpreadPoints<=0 || InpNewsBeforeMinutes<0 ||
1074:       InpNewsAfterMinutes<0 || InpNewsBeforeMinutes>1440 || InpNewsAfterMinutes>1440 || InpGapMaxATR<=0 ||
1075:       InpVerbosity<0 || InpVerbosity>2) return false;
```

```text
1088:    if(!ParseBlackouts()) { Log(0,"Malformed manual blackout input"); return false; }
1089:    if(InpNewsCurrencies!="")
1090:    {
1091:       string codes[]; int n=StringSplit(InpNewsCurrencies,',',codes);
1092:       for(int i=0;i<n;i++)
1093:       {
1094:          StringTrimLeft(codes[i]); StringTrimRight(codes[i]);
1095:          if(StringLen(codes[i])!=3) return false;
1096:          for(int j=0;j<3;j++) if(StringGetCharacter(codes[i],j)<'A' || StringGetCharacter(codes[i],j)>'Z') return false;
1097:       }
1098:    }
1099:    return true;
```

```text
1127:    datetime now=TimeCurrent();
1128:    MqlDateTime date; TimeToStruct(now,date);
1129:    if(date.year<2007) { Log(0,"Only dates from 2007 onward are supported by DST rules"); return INIT_FAILED; }
1130:    DailyReset(now); RefreshHistory(now); UpdateIndicators(); UpdateSessions(now);
1131:    g_bar=iTime(_Symbol,InpSignalTF,0); // Never act on a confirmation that pre-dates attachment.
1132:    g_minute=now/60; DrawPanel();
1133:    Log(1,"Initialized: explicit broker offset "+IntegerToString(InpBrokerUTCMinutes)+" minutes, "+EnumToString(InpBrokerDST));
1134:    if(!InpNewsFilter) Log(1,"News filter disabled by input");
1135:    return INIT_SUCCEEDED;
```

```text
1138: void OnTick()
1139: {
1140:    datetime now=TimeCurrent(); DailyReset(now);
1141:    if(g_dirty) RefreshHistory(now);
1142:    bool minute=(now/60!=g_minute);
1143:    datetime bar=iTime(_Symbol,InpSignalTF,0);
1144:    bool new_bar=(bar>0 && bar!=g_bar);
1145:    if(minute || new_bar)
1146:    {
1147:       g_minute=now/60; UpdateIndicators(); UpdateSessions(now);
1148:    }
1149:    ManagePositions(now);
1150:    if(g_dirty) { RefreshHistory(now); UpdateSessions(now); }
1151:    if(new_bar)
1152:    {
1153:       g_bar=bar;
1154:       if(!InpTouchEntry) Evaluate(now,false);
1155:    }
1156:    if(InpTouchEntry) Evaluate(now,true);
1157:    if(minute || new_bar) DrawPanel();
```
