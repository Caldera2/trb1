"""Run a fixed test batch after explicit approval to pause all four MT5 clients."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import psutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLIENT_ROOT = Path(r'C:\Users\HP\OneDrive\Desktop\trading bot')
CLIENT_SCRIPTS = [CLIENT_ROOT / rel for rel in (
    'scripts/run_autonomous_demo_forward.py',
    'agents/mt5-execution/consumer.py',
    'agents/mt5-agent/agent.py',
    'scripts/run_natural_outcome_test.py',
)]
TERMINAL = HERE / 'atomic_terminal'
RESULTS = HERE / 'atomic_results'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def find_clients():
    found = []
    for proc in psutil.process_iter(['name', 'cmdline']):
        try:
            args = proc.info['cmdline'] or []
            if (proc.info['name'] or '').lower() != 'python.exe':
                continue
            matched = [str(script) for script in CLIENT_SCRIPTS
                       if any(str(arg).lower() == str(script).lower() for arg in args)]
            if matched:
                if proc.status() == psutil.STATUS_STOPPED:
                    raise RuntimeError('A client was already paused; leave it unchanged')
                found.append({'pid': proc.pid, 'created': proc.create_time(), 'script': matched[0]})
        except psutil.NoSuchProcess:
            continue
    if len(found) != 4 or len({item['script'] for item in found}) != 4:
        raise RuntimeError('The four client identities changed; re-inspect before testing')
    return found


def inspect_existing_main_terminal():
    import MetaTrader5 as mt5
    main_exe = Path(r'C:\Program Files\MetaTrader 5\terminal64.exe')
    # Refuse to launch a missing terminal: this operation connects read-only to
    # the already-running original terminal with no login or settings arguments.
    originals = [p for p in psutil.process_iter(['exe'])
                 if p.info['exe'] and Path(p.info['exe']).resolve() == main_exe.resolve()]
    if len(originals) != 1:
        raise RuntimeError('Original terminal identity is not unique')
    if not mt5.initialize(str(main_exe), timeout=10000):
        raise RuntimeError('Cannot connect read-only to the existing original terminal')
    try:
        terminal, account = mt5.terminal_info(), mt5.account_info()
        positions, orders = mt5.positions_get(), mt5.orders_get()
        if terminal is None or account is None or positions is None or orders is None:
            raise RuntimeError('Original terminal account/exposure snapshot unavailable')
        if Path(terminal.path).resolve() != main_exe.parent.resolve() or account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError('Original terminal is not the expected demo connection')
        return {'pid':originals[0].pid, 'created':originals[0].create_time(),
                'path':terminal.path, 'account':account.login, 'server':account.server,
                'positions':len(positions), 'orders':len(orders)}
    finally:
        mt5.shutdown()


def main():
    if '--pause-clients-authorized' not in sys.argv:
        raise RuntimeError('Additional client pause authorization is required before running this batch')
    if RESULTS.exists():
        raise RuntimeError('Preserve existing results; do not overwrite a completed or partial batch')
    if shutil.disk_usage(HERE).free < 2 * 1024**3:
        raise RuntimeError('Below the 2 GiB free-space floor')
    if any((p.info['name'] or '').lower() == 'metatester64.exe'
           for p in psutil.process_iter(['name'])):
        raise RuntimeError('Another native tester is already running')
    if not (TERMINAL / 'terminal64.exe').exists():
        raise RuntimeError('Dedicated atomic terminal has not been prepared')
    for p in psutil.process_iter(['exe']):
        if p.info['exe'] and Path(p.info['exe']).resolve() == (TERMINAL / 'terminal64.exe').resolve():
            raise RuntimeError('Atomic terminal is already in use; do not interrupt it')
    clients = find_clients()
    original = inspect_existing_main_terminal()
    if original['positions'] or original['orders']:
        raise RuntimeError('Original account is not flat; do not pause its clients')
    RESULTS.mkdir()
    identity_path = RESULTS / 'clients.json'
    identity_path.write_text(json.dumps(clients, indent=2)+'\n', encoding='utf-8')
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    summary = {'status': 'running', 'clients': clients, 'original_terminal_before':original,
               'cases': {}, 'resumed': []}
    sys.path.insert(0, str(ROOT / 'checks/ablation'))
    import run_ablation as native
    native.TERMINAL = TERMINAL
    native.EXE = TERMINAL / 'terminal64.exe'
    sys.path.insert(0, str(ROOT / 'checks/risk_study'))
    import analyze
    suspended = []
    try:
        # The watchdog is armed before any suspension; identity checks prevent
        # resuming a different process if Windows later reuses a PID.
        subprocess.Popen([sys.executable, str(HERE / 'resume_clients_watchdog.py'),
                          str(os.getpid()), str(identity_path)], startupinfo=startup,
                         creationflags=subprocess.CREATE_NO_WINDOW)
        for item in clients:
            proc = psutil.Process(item['pid'])
            if abs(proc.create_time()-item['created']) >= 0.01:
                raise RuntimeError('Client process identity changed')
            proc.suspend()
            suspended.append(item)
        print('Paused four identified MT5 clients', flush=True)
        cases = [
            ('snapshot_harness', HERE / 'HistorySnapshot_Queue_NoSend_Test.ex5', 'Atomic_Snapshot_NoSend', True),
            ('july25_candidate', HERE / 'ORB_EA_reconciliation_queue_draft.ex5', 'ORB_Atomic_July25', False),
        ]
        for label, source, alias, mocked in cases:
            if shutil.disk_usage(HERE).free < 2 * 1024**3:
                raise RuntimeError('Free disk fell below floor')
            folder = RESULTS / label
            folder.mkdir()
            expert = TERMINAL / 'MQL5/Experts' / (alias+'.ex5')
            if expert.exists():
                raise RuntimeError('Expert alias exists; do not overwrite')
            shutil.copy2(source, expert)
            preset = TERMINAL / 'MQL5/Profiles/Tester' / (alias+'.set')
            if preset.exists():
                raise RuntimeError('Preset exists; do not overwrite')
            if mocked:
                preset.write_text('', encoding='utf-16')
            else:
                raw = (ROOT / 'checks/demo_package/settings/ORB_EURUSD_DEMO.set').read_text(encoding='utf-16')
                preset.write_text(raw.rstrip()+'\r\nInpBreakEvenCostPoints=0.0\r\n', encoding='utf-16')
            config = native.config_text('EURUSD', alias, preset.name, folder/'report.htm')
            for key, value in {'FromDate':'2025.07.25', 'ToDate':'2025.07.26', 'Deposit':'993', 'ExecutionMode':'250'}.items():
                config, n = re.subn(rf'(?m)^{key}=.*$', f'{key}={value}', config)
                if n != 1:
                    raise RuntimeError('Native config field missing: '+key)
            config_path = (folder/'tester.ini').resolve()
            config_path.write_text(config, encoding='ascii')
            offsets = {str(p):p.stat().st_size for p in native.native_log_files()}
            print('Starting '+label, flush=True)
            proc = subprocess.Popen([str(native.EXE.resolve()), '/portable', '/skipupdate',
                                     '/config:'+str(config_path)], cwd=TERMINAL, startupinfo=startup)
            try:
                proc.wait(timeout=180)
            except subprocess.TimeoutExpired:
                # Only the exact child process started above may be terminated.
                proc.terminate()
                proc.wait(timeout=15)
                raise RuntimeError(label+' exceeded the fixed three-minute limit')
            logs = native.collect_case_logs(folder, offsets)
            if mocked:
                evidence = [line for line in logs.splitlines() if 'HISTORY_SNAPSHOT_' in line]
                (folder/'evidence.txt').write_text('\n'.join(evidence)+'\n', encoding='utf-8')
                if not any('HISTORY_SNAPSHOT_RESULT 16 checks; failures=0' in line for line in evidence):
                    raise RuntimeError('Actual-function snapshot harness failed; inspect evidence')
                summary['cases'][label] = {'status':'passed', 'checks':16, 'binary_sha256':digest(source)}
            else:
                if not (folder/'report.htm').exists():
                    raise RuntimeError('Native report missing')
                fields, orders, deals = analyze.parsed_report(folder/'report.htm')
                summary['cases'][label] = {'bars':fields.get('Bars'), 'ticks':fields.get('Ticks'),
                    'quality':fields.get('History Quality'), 'orders':orders, 'deals':deals,
                    'binary_sha256':digest(source)}
                evidence = [line for line in logs.splitlines() if any(token in line for token in
                    ('Recovered position','SAFETYCLOSE','SL improved',' OPEN ',' CLOSE ','History snapshot incomplete'))]
                (folder/'evidence.txt').write_text('\n'.join(evidence)+'\n', encoding='utf-8')
                if fields.get('Bars') != '288' or fields.get('Ticks') != '140575':
                    raise RuntimeError('Historical data counts differ from the saved comparison')
                if any('SAFETYCLOSE' in order.get('Comment','') for order in orders):
                    raise RuntimeError('Candidate still safety-closed the reproduced delayed-entry case')
                if not any('Recovered position' in line for line in evidence):
                    raise RuntimeError('Candidate did not record original-risk recovery')
            print('Finished '+label, flush=True)
        summary['status']='passed'
    except BaseException as error:
        summary['status']='failed'
        summary['error']=str(error)
        raise
    finally:
        try:
            # Reconnect explicitly to the original instance before allowing the
            # scanner to resume its own automatic terminal selection.
            restored = inspect_existing_main_terminal()
            summary['original_terminal_after'] = restored
            summary['original_identity_preserved'] = all(restored[k] == original[k]
                for k in ('pid','created','path','account','server'))
        except Exception as error:
            summary['terminal_restore_error'] = str(error)
        for item in reversed(suspended):
            try:
                proc=psutil.Process(item['pid'])
                if abs(proc.create_time()-item['created']) < 0.01:
                    proc.resume()
                    summary['resumed'].append(item['pid'])
            except (psutil.NoSuchProcess,psutil.AccessDenied) as error:
                summary.setdefault('resume_errors',[]).append({'pid':item['pid'],'error':str(error)})
        summary['all_clients_resumed'] = len(summary['resumed']) == len(suspended)
        (RESULTS/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
        print('Clients resumed: '+str(summary['all_clients_resumed']), flush=True)


if __name__=='__main__':
    main()
