from pathlib import Path
import sys,subprocess,shutil,re,json,time,os,psutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"checks/ablation"));import run_ablation as m
m.TERMINAL=HERE/"isolated_terminal";m.EXE=m.TERMINAL/"terminal64.exe"
scanner_script=r"C:\Users\HP\OneDrive\Desktop\trading bot\scripts\run_autonomous_demo_forward.py"
procs=[]
for p in psutil.process_iter(["pid","name","cmdline"]):
 try:
  if (p.info["name"] or "").lower()=="python.exe" and any(a.lower()==scanner_script.lower() for a in (p.info["cmdline"] or [])):procs.append(p)
 except (psutil.NoSuchProcess,psutil.AccessDenied):pass
if len(procs)!=1:raise RuntimeError("Scanner identity not unique")
scanner=procs[0];created=scanner.create_time()
if scanner.status()==psutil.STATUS_STOPPED:raise RuntimeError("Scanner already paused")
if any((p.info["name"] or "").lower()=="metatester64.exe" for p in psutil.process_iter(["name"])):raise RuntimeError("Other tester active")
if m.is_research_process_running():raise RuntimeError("Dedicated terminal is already active")
if shutil.disk_usage(HERE).free<2*1024**3:raise RuntimeError("Below 2 GiB disk floor")
case_root=HERE/"isolated_results"
if case_root.exists():raise RuntimeError("Results exist; preserve them")
case_root.mkdir()
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
watchdog=ROOT/"checks/signal_retry_draft_2026-11-30/resume_watchdog.py"
subprocess.Popen([sys.executable,str(watchdog),str(os.getpid()),str(scanner.pid),str(created)],startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW)
summary={"scanner_pid":scanner.pid,"scanner_created":created,"cases":{},"scanner_resumed":False,"status":"running"}
try:
 scanner.suspend();print("Scanner suspended",scanner.pid,flush=True)
 cases=[("baseline_fault", "History_Reconcile_baseline_NoSend_Test.ex5", "History_Reconcile_Baseline", True, "RECONCILE_RESULT 5 checks; failures=2"),
        ("draft_fault", "History_Reconcile_draft_NoSend_Test.ex5", "History_Reconcile_Draft", True, "RECONCILE_RESULT 5 checks; failures=0"),
        ("native_audit", "ORB_EA_history_audit_only.ex5", "ORB_History_Audit", False, None)]
 for label,src,alias,mocked,expected in cases:
  if shutil.disk_usage(HERE).free<2*1024**3:raise RuntimeError("Below 2 GiB disk floor before "+label)
  if m.is_research_process_running():raise RuntimeError("Dedicated tester busy")
  folder=case_root/label;folder.mkdir()
  dest=m.TERMINAL/"MQL5/Experts"/(alias+".ex5")
  if dest.exists():raise RuntimeError("Expert alias exists")
  shutil.copyfile(HERE/src,dest)
  preset=m.TERMINAL/"MQL5/Profiles/Tester"/(alias+".set")
  if preset.exists():raise RuntimeError("Preset exists")
  if mocked:preset.write_text("",encoding="utf-16")
  else:
   raw=(ROOT/"checks/demo_package/settings/ORB_EURUSD_DEMO.set").read_bytes().decode("utf-16")
   preset.write_bytes((raw.rstrip()+"\r\nInpBreakEvenCostPoints=0.0\r\n").encode("utf-16"))
  cfg=m.config_text("EURUSD",alias,preset.name,folder/"report.htm")
  for k,v in {"FromDate":"2025.07.25","ToDate":"2025.07.26","Deposit":"993","ExecutionMode":"250"}.items():
   cfg,n=re.subn(rf"(?m)^{k}=.*$",f"{k}={v}",cfg)
   if n!=1:raise RuntimeError("Missing config "+k)
  cfgpath=(folder/"tester.ini").resolve();cfgpath.write_text(cfg,encoding="ascii")
  offsets={str(x):x.stat().st_size for x in m.native_log_files()}
  print("START",label,flush=True)
  proc=subprocess.Popen([str(m.EXE.resolve()),"/portable","/skipupdate",f"/config:{cfgpath}"],cwd=m.TERMINAL,startupinfo=startup)
  try:proc.wait(timeout=360)
  except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=15);raise RuntimeError("Tester timed out")
  m.close_idle_research_terminal()
  text=m.collect_case_logs(folder,offsets)
  lines=[x for x in text.splitlines() if ("RECONCILE_" if mocked else "HISTORY_AUDIT") in x or (not mocked and "original risk/session cannot be recovered safely" in x)]
  (folder/"evidence.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
  if mocked and not any(expected in line for line in lines):raise RuntimeError("Unexpected mock result: "+label)
  if not mocked and (not (folder/"report.htm").exists() or not lines):raise RuntimeError("Native audit evidence missing")
  summary["cases"][label]={"evidence":str(folder/"evidence.txt"),"lines":len(lines),"report_exists":(folder/"report.htm").exists()}
  print("DONE",label,flush=True)
 summary["status"]="complete"
finally:
 try:
  if m.is_research_process_running():m.close_idle_research_terminal()
 finally:
  try:
   if abs(scanner.create_time()-created)<0.01:scanner.resume();time.sleep(1);summary["scanner_resumed"]=scanner.is_running() and scanner.status()!=psutil.STATUS_STOPPED
  except (psutil.NoSuchProcess,psutil.AccessDenied) as e:summary["resume_error"]=str(e)
  (case_root/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
  print("Scanner resumed:",summary["scanner_resumed"],flush=True)
print("SUMMARY",json.dumps(summary),flush=True)
