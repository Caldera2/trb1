from datetime import datetime,timedelta,timezone
from pathlib import Path
import MetaTrader5 as m,json,csv
assert m.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe',timeout=10000),m.last_error()
results=[]
for date in ['2026-03-06','2026-03-09','2026-07-22','2026-10-20']:
 start=datetime.fromisoformat(date+'T08:00:00+00:00'); end=start+timedelta(minutes=30)
 row={'date':date,'server_start':start.strftime('%Y.%m.%d %H:%M'),'server_end':end.strftime('%Y.%m.%d %H:%M')}
 for tf,label,step in [(m.TIMEFRAME_M1,'M1',60),(m.TIMEFRAME_M5,'M5',300)]:
  bars=m.copy_rates_range('XAUUSD',tf,start,end-timedelta(seconds=1))
  assert bars is not None and len(bars)==1800//step,(date,label,m.last_error(),None if bars is None else len(bars))
  assert all(int(b['time'])==int(start.timestamp())+i*step for i,b in enumerate(bars)),(date,label,'coverage')
  row[label]={'bars':len(bars),'high':float(bars['high'].max()),'low':float(bars['low'].min())}
  with Path(f'checks/{date}_{label}_range.csv').open('w',newline='') as f:
   w=csv.writer(f);w.writerow(['server_time','open','high','low','close','tick_volume','spread'])
   for b in bars:w.writerow([datetime.fromtimestamp(int(b['time']),timezone.utc).strftime('%Y.%m.%d %H:%M')]+[b[k] for k in ['open','high','low','close','tick_volume','spread']])
 row['M1_M5_match']=row['M1']['high']==row['M5']['high'] and row['M1']['low']==row['M5']['low'];results.append(row)
 print(json.dumps(row),flush=True)
Path('checks/range_reference.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
start=datetime(2026,7,21,tzinfo=timezone.utc);end=datetime(2026,10,21,tzinfo=timezone.utc)
daily=m.copy_rates_range('XAUUSD',m.TIMEFRAME_D1,start,end-timedelta(seconds=1))
days=[datetime.fromtimestamp(int(b['time']),timezone.utc).strftime('%Y-%m-%d') for b in daily]
info={'from':'2026-07-21','to_exclusive':'2026-10-21','deposit':m.account_info().balance,'currency':m.account_info().currency,'leverage':m.account_info().leverage,'broker_days':days,'trading_days':len(days),'weekdays':sum((start+timedelta(days=i)).weekday()<5 for i in range((end-start).days))}
Path('checks/test_period.json').write_text(json.dumps(info,indent=2),encoding='utf-8');print('TEST PERIOD',json.dumps(info),flush=True)
for date in ['2026-07-21','2026-08-03','2026-09-01','2026-10-20']:
 dt=datetime.fromisoformat(date+'T08:00:00+00:00')
 ticks=m.copy_ticks_range('XAUUSD',dt,dt+timedelta(minutes=1),m.COPY_TICKS_ALL)
 print('TICK PROBE',date,'count',None if ticks is None else len(ticks),'error',m.last_error(),flush=True)
m.shutdown()
