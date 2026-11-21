"""Collect the current GBP run, then run remaining symbols sequentially; stop on audit failure."""
import time
import run_control as control
from audit_symbol import audit

for symbol in ["GBPUSD", "USDJPY", "BTCUSD", "ETHUSD", "SOLUSD"]:
    if symbol!="GBPUSD":control.start(symbol, keep=True)
    start=time.monotonic()
    last=0
    while "Test passed" not in control.logs(control.ROOT/symbol)["agent"]:
        if time.monotonic()-start>last+30:
            last=time.monotonic()-start
            print(symbol,"awaiting native tester completion",round(last),"seconds",flush=True)
        if time.monotonic()-start>7200:raise RuntimeError("Preserve incomplete run: timeout")
        time.sleep(2)
    time.sleep(1)
    control.capture(symbol)
    audit(symbol)
    print("AUDIT COMPLETE:",symbol,flush=True)
