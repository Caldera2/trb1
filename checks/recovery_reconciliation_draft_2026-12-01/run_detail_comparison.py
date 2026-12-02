from pathlib import Path
import sys,subprocess,shutil,re,json,time,os,psutil
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"checks/ablation")); import run_ablation as m
m.TERMINAL=HERE/"detail_terminal";m.EXE=m.TERMINAL/"terminal64.exe"
scanner_script=r"C:\Users\HP\OneDrive\Desktop\trading bot\scripts\run_autonomous_demo_forward.py"
procs=[]
for proc in psutil.process_iter(["pid","name","exe","cmdline","create_time"]):
 try:
  args=proc.info["cmdline"] or []
  if (proc.info["name"] or "").lower()=="python.exe" and any(a.lower()==scanner_script.lower() for a in args):procs.append(proc)
 except (psutil.NoSuchProcess,psutil.AccessDenied):pass
if len(procs)!=1:raise RuntimeError(f"Expected one scanner, found {len(procs)}")
scanner=procs[0];identity={"pid":scanner.pid,"create_time":scanner.create_time(),"path":scanner_script}
if scanner.status()==psutil.STATUS_STOPPED:raise RuntimeError("Scanner already paused; leave it unchanged")
if any((p.info["name"] or "").lower()=="metatester64.exe" for p in psutil.process_iter(["name"])):raise RuntimeError("A tester worker is active")
if m.is_research_process_running():raise RuntimeError("Dedicated terminal already running")
if shutil.disk_usage(HERE).free<2*1024**3:raise RuntimeError("Insufficient disk space")
case_root=HERE/"detail_results"
if case_root.exists():raise RuntimeError("Result folder already exists")
case_root.mkdir()
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
watchdog=subprocess.Popen([sys.executable,str(ROOT/"checks/signal_retry_draft_2026-11-30/resume_watchdog.py"),str(os.getpid()),str(scanner.pid),str(scanner.create_time())],startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW)
summary={"scanner":identity,"cases":{},"scanner_resumed":False,"status":"running"}
try:
 scanner.suspend();print("Scanner suspended",scanner.pid,flush=True)
 cases=[("ea_baseline",ROOT/"checks/signal_retry_draft_2026-11-30/ORB_EA_worktree_baseline.ex5","ORB_EA_Baseline_Detail",False),
        ("ea_detail",HERE/"ORB_EA_history_detail_audit.ex5","ORB_EA_History_Detail",False),
        ("ea_combined",HERE/"ORB_EA_combined_draft.ex5","ORB_EA_Combined_Detail",False)]
 for label,source,alias,mocked in cases:
  if shutil.disk_usage(HERE).free<2*1024**3:raise RuntimeError("Below 2 GiB disk floor before "+label)
  if m.is_research_process_running():raise RuntimeError("Dedicated tester busy")
  case=case_root/label;case.mkdir()
  dest=m.TERMINAL/"MQL5/Experts"/(alias+".ex5")
  if dest.exists():raise RuntimeError("Expert alias exists")
  shutil.copy2(source,dest)
  preset=m.TERMINAL/"MQL5/Profiles/Tester"/(alias+".set")
  if preset.exists():raise RuntimeError("Preset exists")
  if mocked:preset.write_text("",encoding="utf-16")
  else:
   source_preset=ROOT/"checks/demo_package/settings/ORB_EURUSD_DEMO.set"
   original=source_preset.read_bytes().decode("utf-16")
   preset.write_bytes((original.rstrip()+"\r\nInpBreakEvenCostPoints=0.0\r\n").encode("utf-16"))
  conf=m.config_text("EURUSD",alias,preset.name,case/"report.htm")
  for k,v in {"FromDate":"2025.07.25","ToDate":"2025.07.26","Deposit":"993","ExecutionMode":"250"}.items():
   conf,n=re.subn(rf"(?m)^{k}=.*$",f"{k}={v}",conf)
   if n!=1:raise RuntimeError(f"Config field {k} missing")
  cfg=(case/"tester.ini").resolve();cfg.write_text(conf,encoding="ascii")
  offsets={str(x):x.stat().st_size for x in m.native_log_files()}
  print("Starting",label,flush=True)
  proc=subprocess.Popen([str(m.EXE.resolve()),"/portable","/skipupdate",f"/config:{cfg}"],cwd=m.TERMINAL,startupinfo=startup)
  try:proc.wait(timeout=360)
  except subprocess.TimeoutExpired:
   proc.terminate();proc.wait(timeout=15);raise RuntimeError(f"{label} timed out")
  m.close_idle_research_terminal()
  logs=m.collect_case_logs(case,offsets)
  if mocked:
   lines=[l for l in logs.splitlines() if "LOGGER_PASS" in l or "LOGGER_FAIL" in l or "LOGGER_RESULT" in l]
   (case/"logger_results.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
   if not any("LOGGER_RESULT 13 checks; failures=0" in l for l in lines):raise RuntimeError("Logger mock did not pass; inspect logs")
   summary["cases"][label]={"checks":13,"failures":0,"report":str(case/"logger_results.txt")}
  else:
   report=case/"report.htm"
   if not report.exists():raise RuntimeError(f"No tester report for {label}")
   sys.path.insert(0,str(ROOT/"checks/risk_study")); import analyze
   fields,orders,deals=analyze.parsed_report(report)
   summary["cases"][label]={"report":str(report),"bars":fields.get("Bars"),"ticks":fields.get("Ticks"),"history_quality":fields.get("History Quality"),"orders":orders,"deals":deals}
  print("Completed",label,flush=True)
 baseline=summary["cases"]["ea_baseline"];draft=summary["cases"]["ea_detail"]
 orderkeys=("Open Time","Symbol","Type","Volume","S / L","T / P","State","Comment")
 dealkeys=("Time","Symbol","Type","Direction","Volume","Price","Commission","Swap","Profit","Comment")
 norm=lambda rows,keys:[tuple(row.get(k,"") for k in keys) for row in rows]
 check={"bars_ticks_equal":(baseline["bars"],baseline["ticks"])==(draft["bars"],draft["ticks"]),"history_quality":baseline["history_quality"]==draft["history_quality"]=="100% real ticks","orders_equal":norm(baseline["orders"],orderkeys)==norm(draft["orders"],orderkeys),"deals_equal":norm(baseline["deals"],dealkeys)==norm(draft["deals"],dealkeys),"trade_deals":sum(d.get("Direction")=="in" for d in baseline["deals"])}
 summary["parity"]=check
 if not all(check[k] for k in ("bars_ticks_equal","history_quality","orders_equal","deals_equal")) or check["trade_deals"]<1:raise RuntimeError("Uninstrumented versus logging-only parity was not demonstrated")
 summary["status"]="passed"
finally:
 try:
  if m.is_research_process_running():m.close_idle_research_terminal()
 finally:
  try:
   if abs(scanner.create_time()-identity["create_time"])<0.01:
    scanner.resume();time.sleep(1);summary["scanner_resumed"]=scanner.is_running() and scanner.status()!=psutil.STATUS_STOPPED
  except (psutil.NoSuchProcess,psutil.AccessDenied) as e:summary["resume_error"]=str(e)
  (case_root/"summary.json").write_text(json.dumps(summary,indent=2,default=str)+"\n",encoding="utf-8")
  print("Scanner resumed:",summary["scanner_resumed"],flush=True)
print("SUMMARY",json.dumps({"status":summary["status"],"parity":summary.get("parity"),"scanner_resumed":summary["scanner_resumed"]}),flush=True)
