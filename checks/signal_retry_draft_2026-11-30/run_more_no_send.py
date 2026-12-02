from pathlib import Path
import sys,subprocess,shutil,re
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"checks/ablation")); import run_ablation as m
m.TERMINAL=ROOT/"checks/coordinated_entry_research_2026-11-30/terminal";m.EXE=m.TERMINAL/"terminal64.exe"
cases=[("extended", "ORB_Retry_NoSend_Test.ex5", "ORB_Retry_Extended_NoSend_Test", "RETRY_RESULT 12 checks; failures=0"), ("baseline", "ORB_Retry_Baseline_NoSend_Test.ex5", "ORB_Retry_Baseline_Control", "BASELINE_RESULT 8 checks; failures=3")]
for label,src,alias,expected in cases:
 if m.is_research_process_running():raise RuntimeError("Isolated terminal is busy")
 if shutil.disk_usage(HERE).free<2*1024**3:raise RuntimeError("Insufficient free disk")
 folder=HERE/("test_run_"+label)
 if folder.exists():raise RuntimeError("Case exists; refusing overwrite")
 folder.mkdir()
 dest=m.TERMINAL/"MQL5/Experts"/(alias+".ex5")
 if dest.exists():raise RuntimeError("Distinct expert alias already exists")
 shutil.copyfile(HERE/src,dest)
 preset=m.TERMINAL/"MQL5/Profiles/Tester"/(alias+".set")
 if preset.exists():raise RuntimeError("Distinct preset exists")
 preset.write_text("",encoding="utf-16")
 conf=m.config_text("EURUSD",alias,preset.name,folder/"report.htm")
 conf=re.sub(r"(?m)^FromDate=.*$","FromDate=2025.07.01",conf);conf=re.sub(r"(?m)^ToDate=.*$","ToDate=2025.07.02",conf)
 config=(folder/"tester.ini").resolve();config.write_text(conf,encoding="ascii")
 offsets={str(x):x.stat().st_size for x in m.native_log_files()}
 startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
 print("START",label,flush=True)
 proc=subprocess.Popen([str(m.EXE.resolve()),"/portable","/skipupdate",f"/config:{config}"],cwd=m.TERMINAL,startupinfo=startup)
 try:proc.wait(timeout=300)
 except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=15);raise RuntimeError("Tester timed out")
 m.close_idle_research_terminal()
 logs=m.collect_case_logs(folder,offsets)
 lines=[l for l in logs.splitlines() if any(x in l for x in ("RETRY_PASS","RETRY_FAIL","RETRY_RESULT","BASELINE_PASS","BASELINE_FAIL","BASELINE_RESULT"))]
 (folder/"results.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
 print("\n".join(lines),flush=True)
 if not any(expected in line for line in lines):raise RuntimeError("Unexpected test result; inspect native logs")
 print("DONE",label,flush=True)
