"""Collect the running USDJPY test with the refined conversion audit, then continue."""
import time
import run_control as control
from audit_symbol import audit

for symbol in ["USDJPY","BTCUSD","ETHUSD","SOLUSD"]:
    if symbol!="USDJPY":control.start(symbol,keep=True)
    started=time.monotonic()
    notice=0
    while "Test passed" not in control.logs(control.ROOT/symbol)["agent"]:
        elapsed=time.monotonic()-started
        if elapsed>notice+45:
            notice=elapsed
            print(symbol,"native test pending",round(elapsed),"seconds",flush=True)
        if elapsed>7200:raise RuntimeError("Native test timeout; preserve logs and inspect")
        time.sleep(2)
    time.sleep(1)
    control.capture(symbol)
    audit(symbol)
    print("AUDIT COMPLETE:",symbol,flush=True)
