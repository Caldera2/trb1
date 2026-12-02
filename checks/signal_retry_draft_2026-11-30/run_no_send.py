from pathlib import Path
import sys,subprocess,shutil,re,json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"checks/ablation"))
import run_ablation as m
m.TERMINAL=ROOT/"checks/coordinated_entry_research_2026-11-30/terminal"
m.EXE=m.TERMINAL/"terminal64.exe"
if m.is_research_process_running(): raise RuntimeError("Isolated terminal is busy")
if shutil.disk_usage(HERE).free<2*1024**3: raise RuntimeError("Insufficient free disk")
source=HERE/"ORB_Retry_NoSend_Test.ex5"
dest=m.TERMINAL/"MQL5/Experts/ORB_Retry_NoSend_Test.ex5"
if dest.exists() and m.digest(dest)!=m.digest(source): raise RuntimeError("Distinct test name already exists with different contents")
if not dest.exists(): shutil.copyfile(source,dest)
preset=m.TERMINAL/"MQL5/Profiles/Tester/ORB_Retry_NoSend_Test.set"
if preset.exists(): raise RuntimeError("Test preset exists; avoid overwrite")
preset.write_text("",encoding="utf-16")
case=HERE/"test_run_1"
if case.exists(): raise RuntimeError("Test run exists; preserve it")
case.mkdir()
conf=m.config_text("EURUSD","ORB_Retry_NoSend_Test",preset.name,case/"report.htm")
conf=re.sub(r"(?m)^FromDate=.*$","FromDate=2025.07.01",conf)
conf=re.sub(r"(?m)^ToDate=.*$","ToDate=2025.07.02",conf)
config=(case/"tester.ini").resolve();config.write_text(conf,encoding="ascii")
offsets={str(x):x.stat().st_size for x in m.native_log_files()}
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
print("Starting isolated no-send tester",flush=True)
proc=subprocess.Popen([str(m.EXE.resolve()),"/portable","/skipupdate",f"/config:{config}"],cwd=m.TERMINAL,startupinfo=startup)
try: proc.wait(timeout=300)
except subprocess.TimeoutExpired:
 proc.terminate();proc.wait(timeout=15);raise RuntimeError("Isolated tester timed out")
closed=m.close_idle_research_terminal()
text=m.collect_case_logs(case,offsets)
lines=[l for l in text.splitlines() if "RETRY_PASS" in l or "RETRY_FAIL" in l or "RETRY_RESULT" in l]
(case/"retry_results.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
print("\n".join(lines),flush=True)
print("Research terminal closed",not m.is_research_process_running(),flush=True)
if not any("RETRY_RESULT 8 checks; failures=0" in l for l in lines): raise RuntimeError("Harness not verified; inspect captured logs")
