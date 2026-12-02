"""Resume only the exact test-paused client identities if their runner exits."""
import json
import sys
import time
from pathlib import Path
import psutil

runner_pid = int(sys.argv[1])
identities = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
while psutil.pid_exists(runner_pid):
    time.sleep(1)
summary_path = Path(sys.argv[2]).parent / 'summary.json'
if summary_path.exists():
    try:
        if json.loads(summary_path.read_text(encoding='utf-8')).get('all_clients_resumed'):
            raise SystemExit(0)
    except (ValueError, OSError):
        pass
for identity in identities:
    try:
        proc = psutil.Process(identity['pid'])
        if abs(proc.create_time() - identity['created']) < 0.01:
            proc.resume()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
