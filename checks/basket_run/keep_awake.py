"""Prevent idle sleep during validation; no persistent power setting changes."""
from pathlib import Path
import ctypes
import time

root=Path(__file__).resolve().parent
try:
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
    print("Temporary sleep prevention active for basket validation",flush=True)
    while not (root/"validation_complete.json").exists():time.sleep(10)
finally:
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
