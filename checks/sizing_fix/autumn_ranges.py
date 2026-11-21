"""Run unchanged Navigator diagnostic; compare real broker M1 and M5 bars."""
from pathlib import Path
from datetime import datetime
import sys,json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'basket_run'))
import range_checks as r
r.ROOT=ROOT
r.LOG=Path(r'C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Logs')/(datetime.now().strftime('%Y%m%d')+'.log')
DATES=['2025-10-24','2025-10-27','2025-10-31','2025-11-03']
r.CASES=[(d,'ORB_SERVER','08:00','08:00') for d in DATES]
if __name__=='__main__':
    if sys.argv[1]=='reference':
        for symbol in ['EURUSD','USDJPY']:(ROOT/symbol/'ranges').mkdir(exist_ok=True)
        r.reference(['EURUSD','USDJPY'])
    elif sys.argv[1]=='run':r.run(['EURUSD','USDJPY'])
    elif sys.argv[1]=='verify':r.verify(['EURUSD','USDJPY'])
