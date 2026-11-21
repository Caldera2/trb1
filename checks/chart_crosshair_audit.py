from pywinauto import Application
from pathlib import Path
import pyautogui,time,csv,json
from datetime import datetime,timedelta
app=Application(backend='win32').connect(path=r'C:\Program Files\MetaTrader 5\terminal64.exe')
main=app.window(class_name='MetaQuotes::MetaTrader::5.00');main.set_focus()
status=next(c for c in main.descendants(class_name='msctls_statusbar32') if c.is_visible())
results=[]
for date in ['2026-03-06','2026-03-09','2026-07-22','2026-10-20']:
 pyautogui.click(1370,400);pyautogui.press('enter');time.sleep(.1)
 edit=main.child_window(control_id=10021,class_name='Edit');edit.set_edit_text(date.replace('-','.')+' 08:00');edit.type_keys('{ENTER}');time.sleep(.2)
 pyautogui.click(168,400,button='middle')
 bars=[]
 for i in range(6):
  pyautogui.moveTo(168+16*i,400);time.sleep(.1)
  fields=status.texts();expected=(datetime.fromisoformat(date+'T08:00:00')+timedelta(minutes=5*i)).strftime('%Y.%m.%d %H:%M')
  assert fields[3]==expected,(date,i,fields)
  values={f.split(':',1)[0]:float(f.split(':',1)[1]) for f in fields[4:9]}
  bars.append({'server_time':fields[3],**values})
 hi=max(b['H'] for b in bars);lo=min(b['L'] for b in bars)
 results.append({'date':date,'high':hi,'low':lo,'bars':bars})
 print('CHART CROSSHAIR',date,'high',hi,'low',lo,flush=True)
 pyautogui.screenshot().save(f'checks/screenshots/{date}_M5_crosshair.png');pyautogui.press('escape')
Path('checks/chart_crosshair_reference.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
