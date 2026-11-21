from datetime import datetime,timezone
from pathlib import Path
from collections import defaultdict
import MetaTrader5 as m,csv,json
assert m.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe',timeout=10000),m.last_error()
bars=m.copy_rates_range('XAUUSD',m.TIMEFRAME_M5,datetime(2026,7,21,tzinfo=timezone.utc),datetime(2026,10,20,23,59,59,tzinfo=timezone.utc))
assert bars is not None,m.last_error()
groups=defaultdict(list)
for b in bars:
 t=datetime.fromtimestamp(int(b['time']),timezone.utc)
 if t.hour==8 and t.minute<30:groups[t.strftime('%Y-%m-%d')].append(b)
rows=[]
for day,values in sorted(groups.items()):
 assert len(values)==6,(day,len(values))
 hi=max(float(b['high']) for b in values);lo=min(float(b['low']) for b in values)
 rows.append([day,round(hi,2),round(lo,2),round(hi-lo,2),round((hi-lo)*m.symbol_info('XAUUSD').trade_contract_size*.01,2)])
with Path('checks/period_opening_ranges.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['server_date','range_high','range_low','range_width','range_width_value_at_min_lot_USD']);w.writerows(rows)
print('Complete opening ranges',len(rows))
print('Range width value at min lot exceeds initial risk budget on',sum(r[4]>994*.005 for r in rows),'days')
print('Smallest ranges',sorted(rows,key=lambda r:r[3])[:8])
m.shutdown()
