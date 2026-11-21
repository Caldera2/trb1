from pywinauto import Application
from pathlib import Path
import pyautogui
app=Application(backend='win32').connect(process=32944)
w=app.top_window()
print('TOP',w.window_text(),w.rectangle())
lines=[]
for c in w.descendants():
    try:
        lines.append(f'{c.handle} | {c.class_name()} | id={c.control_id()} | {c.window_text()[:160]!r} | {c.rectangle()}')
    except Exception: pass
Path('checks/mt5_controls.txt').write_text('\n'.join(lines),encoding='utf-8')
print('\n'.join(lines[:160]))
pyautogui.screenshot().save('checks/screenshots/mt5_initial.png')
