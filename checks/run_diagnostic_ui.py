import argparse,time,subprocess
from pathlib import Path
from pywinauto import Application
import pyautogui
p=argparse.ArgumentParser();p.add_argument('dates',nargs='+');p.add_argument('--zone',default='ORB_SERVER');p.add_argument('--start',default='08:00');a=p.parse_args()
app=Application(backend='win32').connect(path=r'C:\Program Files\MetaTrader 5\terminal64.exe')
main=app.window(class_name='MetaQuotes::MetaTrader::5.00');main.set_focus();main.maximize()
nav=app.window(title='Navigator')
if not nav.is_visible(): main.type_keys('^n')
tree=nav.child_window(class_name='SysTreeView32').wrapper_object()
for date in a.dates:
 tree.get_item(['MetaTrader 5','Scripts','ORB_Range_Check']).click_input(double=True)
 d=app.window(title_re=r'ORB_Range_Check 1\.00.*',class_name='#32770');d.wait('visible',timeout=5)
 d.child_window(class_name='SysTabControl32').select('Inputs')
 l=d.child_window(control_id=10316,class_name='SysListView32').wrapper_object()
 l.get_item(1,1).click_input(double=True)
 y,m,day=map(int,date.split('-'))
 d.child_window(control_id=104,class_name='SysDateTimePick32').set_time(year=y,month=m,day=day,hour=0,minute=0,second=0)
 l.get_item(2,1).click_input(double=True)
 combos=[c for c in d.descendants(class_name='ComboBox') if c.is_visible()]
 assert len(combos)==1,[(c.control_id(),c.texts()) for c in combos]
 combos[0].select(a.zone)
 l.get_item(3,1).click_input(double=True)
 edits=[c for c in d.descendants(class_name='Edit') if c.is_visible()]
 assert len(edits)==1
 edits[0].set_edit_text(a.start)
 l.get_item(4,1).click_input()
 pyautogui.screenshot().save(f'checks/screenshots/diagnostic_{date}_{a.zone}_inputs.png')
 d.child_window(control_id=1,class_name='Button').click()
 time.sleep(.5)
 print('RUN',date,a.zone,a.start,flush=True)
main.set_focus()
for tabs in main.descendants(class_name='SysTabControl32'):
 try:
  if 'Experts' in tabs.texts(): tabs.select('Experts')
 except Exception: pass
pyautogui.screenshot().save('checks/screenshots/diagnostic_experts.png')
