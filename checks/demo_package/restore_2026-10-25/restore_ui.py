"""Restore approved frozen settings using native dialogs; no execution API calls."""
from pathlib import Path
import sys,time
from pywinauto import Desktop

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"activation_2026-10-24"))
import attach_ui as original
original.HERE=HERE

def invoke(dialog,identifier):
    Desktop(backend="uia").window(handle=dialog.handle).child_window(auto_id=str(identifier),control_type="Button").invoke()

def restore(symbol):
    app,main,dialog,row=original.show_program(symbol,"ORB_EA")
    dialog=app.window(handle=dialog.handle)
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    invoke(dialog,10322)
    opened=app.window(title="Open",class_name="#32770")
    opened.wait("visible",timeout=5)
    preset=(HERE.parent/"settings"/f"ORB_{symbol}_DEMO.set").resolve()
    opened.child_window(control_id=1148,class_name="Edit").set_edit_text(str(preset))
    invoke(opened,1)
    opened.wait_not("visible",timeout=5)
    invoke(dialog,10324)
    save=app.window(title="Save As",class_name="#32770")
    save.wait("visible",timeout=5)
    output=HERE/f"{symbol}_loaded_before_OK.set"
    assert not output.exists(),"Preserve native evidence; do not overwrite"
    save.child_window(control_id=1001,class_name="Edit").set_edit_text(str(output))
    invoke(save,1)
    save.wait_not("visible",timeout=5)
    deadline=time.monotonic()+5
    while not output.exists() and time.monotonic()<deadline:time.sleep(.1)
    assert output.exists()
    dialog=original.verify_export(symbol)
    invoke(dialog,1)
    print(symbol+" restored",flush=True)

if __name__=="__main__":
    for symbol in sys.argv[1:]:restore(symbol)
