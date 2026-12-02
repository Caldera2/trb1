"""Create a new isolated tester copy without interacting with open MT5 processes."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
SOURCE = PROJECT / 'checks/risk_study/research_terminal'
DEST = HERE / 'terminal'
PLAN = json.loads((HERE / 'plan.json').read_text())

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    if (HERE / 'build_manifest.json').exists():
        print('Preparation already recorded; preserving files.')
        return
    if DEST.exists():
        raise RuntimeError('Partial destination already exists; preserve and inspect it.')
    if shutil.disk_usage(HERE).free < 4 * 1024**3:
        raise RuntimeError('Need at least 4 GiB free before isolated tester seed.')
    src = SOURCE / 'MQL5/Experts/ORB_EA.mq5'
    if digest(src) != PLAN['reference_source_sha256']:
        raise RuntimeError('Frozen source mismatch')
    if digest(SOURCE / 'MQL5/Experts/ORB_EA.ex5') != PLAN['reference_build_sha256']:
        raise RuntimeError('Frozen binary mismatch')
    DEST.mkdir(parents=True)
    for name in ['terminal64.exe', 'metatester64.exe', 'MetaEditor64.exe']:
        shutil.copy2(SOURCE / name, DEST / name)
    (DEST / 'Config').mkdir()
    for name in ['accounts.dat', 'servers.dat', 'common.ini']:
        shutil.copy2(SOURCE / 'Config' / name, DEST / 'Config' / name)
    shutil.copytree(SOURCE / 'MQL5/Include', DEST / 'MQL5/Include')
    for folder in ['MQL5/Experts', 'MQL5/Profiles/Tester', 'MQL5/Profiles/Charts/Research_Empty']:
        (DEST / folder).mkdir(parents=True, exist_ok=True)
    broker = Path('bases/Headway-Demo')
    shutil.copytree(SOURCE / broker / 'symbols', DEST / broker / 'symbols')
    for symbol in PLAN['symbols']:
        dst = DEST / broker / 'history' / symbol
        dst.mkdir(parents=True)
        for p in (SOURCE / broker / 'history' / symbol).glob('*.hcc'):
            shutil.copy2(p, dst / p.name)
        dst = DEST / broker / 'ticks' / symbol
        dst.mkdir(parents=True)
        for p in (SOURCE / broker / 'ticks' / symbol).glob('2025*.tkc'):
            shutil.copy2(p, dst / p.name)
        for p in (SOURCE / broker / 'ticks' / symbol).glob('*.dat'):
            shutil.copy2(p, dst / p.name)
    text = src.read_text(encoding='utf-8-sig')
    needle = 'input group "01 Identity and signal"'
    if text.count(needle) != 1:
        raise RuntimeError('Source input anchor mismatch')
    text = text.replace(needle, 'input bool InpResearchSpreadStop=false; // TESTER ONLY: spread/initial-stop <= 15%\n' + needle)
    needle = '   if(!StopsValid(direction,sl,tp,tick)) return Filter(false,"SL/TP violates broker stops/freeze distance; order skipped");'
    if text.count(needle) != 1:
        raise RuntimeError('Source stop anchor mismatch')
    extra = '''
   if(InpResearchSpreadStop && (tick.ask-tick.bid)/risk>0.15)
      return Filter(false,StringFormat("RESEARCH spread/stop ratio actual=%.8f max=0.15000000 bid=%s ask=%s entry=%s SL=%s",
             (tick.ask-tick.bid)/risk,DoubleToString(tick.bid,_Digits),DoubleToString(tick.ask,_Digits),
             DoubleToString(entry,_Digits),DoubleToString(sl,_Digits)));
'''
    text = text.replace(needle, needle + extra)
    needle = 'int OnInit()\n{'
    if text.count(needle) != 1:
        raise RuntimeError('Source init anchor mismatch')
    text = text.replace(needle, needle + '\n   if(!MQLInfoInteger(MQL_TESTER)) { Print("Research build: tester only; account chart rejected"); return INIT_FAILED; }')
    buildsrc = DEST / 'MQL5/Experts/ORB_EA.mq5'
    buildsrc.write_text(text, encoding='utf-8')
    shutil.copy2(src, HERE / 'frozen_source_reference.mq5')
    log = HERE / 'compile.log'
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    proc = subprocess.run([str(DEST/'MetaEditor64.exe'), '/portable', f'/compile:{buildsrc}', f'/log:{log}'],
                          cwd=DEST, startupinfo=startup, timeout=90)
    decoded = log.read_bytes().decode('utf-16-le', errors='replace')
    if '0 errors, 0 warnings' not in decoded:
        raise RuntimeError('Compile failed or warned; inspect compile.log')
    manifest = {'reference_source_sha256': digest(src), 'reference_build_sha256': PLAN['reference_build_sha256'],
                'research_source_sha256': digest(buildsrc), 'build_sha256': digest(buildsrc.with_suffix('.ex5')),
                'compile_result': '0 errors, 0 warnings',
                'preregistration_sha256': digest(HERE/'PREREGISTRATION.md'),
                'plan_sha256': digest(HERE/'plan.json'),
                'terminal_copy': str(DEST), 'production_worktree_unmodified': True}
    (HERE / 'build_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in manifest.items() if k not in ['terminal_copy']}, indent=2))

if __name__ == '__main__':
    main()
