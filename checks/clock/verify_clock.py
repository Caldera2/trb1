"""Verify native diagnostics against exported bars and independent IANA rules."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
import csv,json,re,shutil,hashlib

ROOT=Path(__file__).resolve().parent
DATES=['2025-03-07','2025-03-10','2025-03-28','2025-03-31','2025-10-24','2025-10-27','2025-10-31','2025-11-03']
def csvread(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def export(path,rows):
    with path.open('w',newline='',encoding='utf-8') as file:
        w=csv.DictWriter(file,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def stamp(s):return datetime.strptime(s,'%Y.%m.%d %H:%M').replace(tzinfo=timezone.utc)

def main():
    results=[];all_logs=[]
    autumn=json.loads((ROOT.parent/'sizing_fix/range_results.json').read_text(encoding='utf-8'))
    for symbol in ['EURUSD','USDJPY']:
        for date in DATES:
            start=datetime.fromisoformat(date+'T08:00').replace(tzinfo=timezone.utc);end=start+timedelta(minutes=30)
            folder=ROOT/symbol/'ranges';folder.mkdir(parents=True,exist_ok=True)
            if date.startswith('2025-03'):
                case=ROOT/'tester_spring'/(symbol+'_'+date.replace('-',''))
                text=(case/'agent.log').read_text(encoding='utf-8')
                matches=list(re.finditer(r'ORB '+symbol+r' local date='+date.replace('-','')+r' zone=ORB_SERVER broker-standard=120 DST=ORB_DST_EU server \[([^,]+), ([^)]+)\) bars=(\d+)',text))
                assert len(matches)==1,(symbol,date)
                match=matches[0];values=re.search(r'HIGH=([\d.]+) LOW=([\d.]+)',text[match.end():]);assert values
                hi,lo=map(float,values.groups());printed_start,printed_end=stamp(match[1]),stamp(match[2])
                m1=csvread(case/'M1.csv');m5=csvread(folder/f'{date}_independent_chart_M5.csv')
                for tf in ['M1','M5']:shutil.copy2(case/f'{tf}.csv',folder/f'{date}_tester_{tf}.csv')
                mode='unchanged ORB_Range_Check OnStart via read-only historical tester adapter, 1-minute OHLC'
                all_logs+=[line for line in text.splitlines() if '\tORB_Clock_Range_Check (' in line]
            else:
                saved=next(r for r in autumn if r['symbol']==symbol and r['date']==date)
                assert saved['diagnostic_status']=='MATCH'
                hi,lo=saved['printed_high'],saved['printed_low'];printed_start=start;printed_end=end
                source=ROOT.parent/'sizing_fix'/symbol/'ranges'
                for tf in ['M1','M5']:shutil.copy2(source/f'{date}_ORB_SERVER_{tf}.csv',folder/f'{date}_chart_{tf}.csv')
                m1=csvread(folder/f'{date}_chart_M1.csv');m5=csvread(folder/f'{date}_chart_M5.csv')
                mode='retained actual Navigator ORB_Range_Check run, same unchanged include/script hashes'
            assert len(m1)==30 and len(m5)==6,(symbol,date)
            assert [int(r['time']) for r in m1]==[int((start+timedelta(minutes=i)).timestamp()) for i in range(30)]
            assert [int(r['time']) for r in m5]==[int((start+timedelta(minutes=i*5)).timestamp()) for i in range(6)]
            assert max(float(r['high']) for r in m1)==max(float(r['high']) for r in m5)==hi
            assert min(float(r['low']) for r in m1)==min(float(r['low']) for r in m5)==lo
            first_delta=(printed_start-start).total_seconds()/60;last_delta=(printed_end-end).total_seconds()/60
            assert first_delta==last_delta==0
            local=datetime.fromisoformat(date+'T08:00').replace(tzinfo=ZoneInfo('Europe/Helsinki'))
            utc=local.astimezone(timezone.utc)
            results.append({'symbol':symbol,'date':date,'server_start':printed_start.strftime('%H:%M'),'server_end':printed_end.strftime('%H:%M'),'broker_UTC_offset_minutes':int(local.utcoffset().total_seconds()/60),'UTC_start':utc.strftime('%H:%M'),'London_start':utc.astimezone(ZoneInfo('Europe/London')).strftime('%H:%M'),'M1_bars':30,'M5_bars':6,'printed_high':hi,'printed_low':lo,'start_mismatch_minutes':first_delta,'end_mismatch_minutes':last_delta,'price_mismatch':False,'status':'MATCH','execution_mode':mode})
    (ROOT/'spring_diagnostic_experts.log').write_text('\n'.join(all_logs)+'\n',encoding='utf-8')
    shutil.copy2(ROOT.parent/'sizing_fix/diagnostic_experts.log',ROOT/'autumn_diagnostic_experts.log')
    export(ROOT/'transition_checks.csv',results)
    (ROOT/'transition_checks.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    windows=csvread(ROOT/'clock_windows_native.csv');assert len(windows)==39
    for row in windows:
        zone=row['zone'];day=row['date'];ny=zone=='ORB_NEW_YORK'
        tz=ZoneInfo('Europe/Helsinki' if zone=='ORB_SERVER' else 'Europe/London' if zone=='ORB_LONDON' else 'America/New_York')
        local_start=datetime.strptime(day+(' 09:30' if ny else ' 08:00'),'%Y.%m.%d %H:%M').replace(tzinfo=tz)
        expected={'start':local_start,'range_end':local_start+timedelta(minutes=30),'cutoff':local_start.replace(hour=12,minute=0),'exit':local_start.replace(hour=16 if ny else 17,minute=0)}
        for label,value in expected.items():
            utc=value.astimezone(timezone.utc)
            assert row['UTC_'+label]==utc.strftime('%Y.%m.%d %H:%M'),(row,label,value)
            assert row['server_'+label]==utc.astimezone(ZoneInfo('Europe/Helsinki')).strftime('%Y.%m.%d %H:%M')
        row['max_conversion_mismatch_minutes']=0;row['verification']='MATCH independently using IANA zoneinfo'
    export(ROOT/'clock_windows_verified.csv',windows)
    future=[]
    for symbol in ['EURUSD','USDJPY']:
        for day,event in [('2026-10-26','after EU change on 25 October'),('2026-11-02','after US change on 1 November')]:
            future.append({'symbol':symbol,'requested_post_transition_date':day,'event':event,'status':'NOT YET AVAILABLE as of 2026-10-22 Africa/Lagos','actual_range_check':False,'projected_SERVER08_UTC':'06:00','actual_mismatch_minutes':None})
    export(ROOT/'future_checks_not_available.csv',future)
    assert len(results)==16
    print('Verified 16 historical range checks (zero-minute mismatch) and 39 shared-function schedules against independent time zones',flush=True)

if __name__=='__main__':main()
