"""Apply the supplied config/preset in the existing native tester without restarting MT5."""
from pathlib import Path
from datetime import datetime,timezone
import configparser
import hashlib
import json
import sys
import time
import run_control as c

symbol=sys.argv[1]
folder=c.ROOT/symbol
assert symbol in ("EURUSD","GBPUSD","USDJPY","XAUUSD")
app,main=c.connect()
import pyautogui
assert "5636781 - Headway-Demo: Demo Account" in main.window_text()
main.restore();main.maximize();main.set_focus();time.sleep(1)
button=main.child_window(control_id=16790,class_name="Button")
assert button.window_text()=="Start"
if (folder/"run_offsets.json").exists():assert list(folder.glob("attempt_1_*/attempt_failure.json")),"Archive the previous failed attempt before retrying"
config=folder/f"tester_{symbol}_used.ini"
config.write_text((folder/f"tester_{symbol}.ini").read_text(encoding="utf-16").replace("ShutdownTerminal=1","ShutdownTerminal=0"),encoding="utf-16")
settings=configparser.ConfigParser(interpolation=None)
settings.read(config,encoding="utf-16")
p=settings["Tester"]
tab=next(t for t in main.descendants(class_name="SysTabControl32") if t.is_visible() and "Settings" in t.texts())
tab.select("Settings");time.sleep(.3)
assert main.child_window(control_id=10485,class_name="ComboBox").window_text()=="ORB_Restart_Check.ex5"
sym=main.child_window(control_id=10486,class_name="ComboBox")
sym.child_window(class_name="Edit").set_edit_text(p["Symbol"])
time.sleep(.2)
sym.select(p["Symbol"])
sym.type_keys("{ENTER}")
time.sleep(.2)
assert sym.window_text()==symbol, "Native symbol selection did not commit"
main.child_window(control_id=10487,class_name="ComboBox").select("M5")
for ident,key in [(10550,"FromDate"),(10551,"ToDate")]:
    y,m,d=map(int,p[key].split("."))
    main.child_window(control_id=ident,class_name="SysDateTimePick32").set_time(year=y,month=m,day=d,hour=0,minute=0,second=0)
for ident,value in [(10489,p["Deposit"]),(10473,p["Leverage"])]:
    box=main.child_window(control_id=ident,class_name="ComboBox")
    box.child_window(class_name="Edit").set_edit_text(value);box.type_keys("{TAB}")
main.child_window(control_id=10559,class_name="ComboBox").select("USD")
main.child_window(control_id=10488,class_name="ComboBox").select("Zero latency, ideal execution")
main.child_window(control_id=10515,class_name="ComboBox").select("Every tick based on real ticks")
main.child_window(control_id=10491,class_name="ComboBox").select("Disabled")
main.child_window(control_id=10492,class_name="ComboBox").select("No")
visual=main.child_window(control_id=10490,class_name="Button")
if visual.rectangle().bottom>tab.rectangle().top:
    top=main.child_window(control_id=10485,class_name="ComboBox").rectangle().top
    pyautogui.moveTo(950,top-13);pyautogui.dragTo(950,180,duration=.5);time.sleep(.3)
visual.uncheck_by_click();assert visual.get_check_state()==0
tab.select("Inputs");time.sleep(.4)
input_list=main.child_window(control_id=10494,class_name="SysListView32")
rect=input_list.rectangle()
x,y=rect.left+720,rect.top+75
input_list.click_input(button="right",coords=(720,75));time.sleep(1)
pyautogui.click(x+55,y+18)
dialog=app.window(title="Open",class_name="#32770");dialog.wait("visible",timeout=5)
dialog.child_window(control_id=1148,class_name="Edit").set_edit_text(str(folder/p["ExpertParameters"]))
dialog.child_window(control_id=1,class_name="Button").click_input();time.sleep(.3)
tab.select("Settings");time.sleep(.2)
assert sym.window_text()==symbol and button.window_text()=="Start"
pyautogui.screenshot().save(str(folder/"settings_used.png"))
offsets={key:{"path":str(path),"offset":path.stat().st_size if path.exists() else 0} for key,path in c.paths().items()}
(folder/"run_offsets.json").write_text(json.dumps(offsets,indent=2))
(folder/"launch.json").write_text(json.dumps({"method":"Native Strategy Tester UI", "settings_reference_ini":str(config),"preset":str(folder/p['ExpertParameters']),"started_UTC":datetime.now(timezone.utc).isoformat(),
    "reason":"Keep the existing terminal open after native IPC startup timeout. Config values applied to native controls; actual inputs checked from the completed native report/log.","no_terminal_restart":True},indent=2))
button.click_input();time.sleep(.5)
print("Started native UI",symbol,"button now",button.window_text(),flush=True)
