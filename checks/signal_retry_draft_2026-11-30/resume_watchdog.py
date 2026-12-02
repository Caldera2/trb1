import sys,time,psutil
parent=int(sys.argv[1]);pid=int(sys.argv[2]);created=float(sys.argv[3])
while psutil.pid_exists(parent):time.sleep(1)
try:
 p=psutil.Process(pid)
 if abs(p.create_time()-created)<0.01 and any(a.endswith("run_autonomous_demo_forward.py") for a in p.cmdline()):p.resume()
except (psutil.NoSuchProcess,psutil.AccessDenied):pass
