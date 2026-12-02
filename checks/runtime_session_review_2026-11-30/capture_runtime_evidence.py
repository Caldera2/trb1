"""Preserve relevant read-only log lines without modifying the MT5 data folder."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
DATA=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075'
records=[]
for rel in ('logs/20261123.log','MQL5/Logs/20261123.log','logs/20261130.log','MQL5/Logs/20261130.log','MQL5/Logs/20261201.log'):
    p=DATA/rel
    if not p.exists():continue
    raw=p.read_bytes();text=raw.decode('utf-16',errors='replace')
    selected=[]
    for n,line in enumerate(text.splitlines(),1):
        if ('Equity_Logger' in line or 'Broker day' in line or 'Initialized:' in line
            or any(x in line.lower() for x in ('account has been changed','invalid account','authorized','synchronized','disconnected'))):
            selected.append({'line':n,'text':line})
    records.append({'path':str(p),'sha256_at_capture':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'excerpt':selected})
(HERE/'runtime/log_evidence.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
print('Saved relevant log excerpts with original line numbers and source hashes')
