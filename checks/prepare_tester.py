from pathlib import Path
import re,json
root=Path('.');mql=Path(r'C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5')
text=(root/'ORB_EA.mq5').read_text(encoding='utf-8')+'\n'+(root/'ORB_Common.mqh').read_text(encoding='utf-8')
enums={'PERIOD_M5':'5','PERIOD_H1':'16385'}
for body in re.findall(r'enum\s+\w+\s*\{([^}]+)\}',text):
 for name,value in re.findall(r'(\w+)\s*=\s*(-?\d+)',body):enums[name]=value
lines=[]
for kind,name,value in re.findall(r'^input\s+(\w+)\s+(Inp\w+)\s*=\s*([^;]+);',text,re.M):
 value=value.strip()
 if value.startswith('"'):value=value[1:-1]
 else:value=enums.get(value,value)
 lines.append(name+'='+value)
assert len(lines)==76,len(lines)
setname='ORB_Defaults_Check_20261021.set';preset='\n'.join(lines)+'\n'
(root/'checks'/setname).write_text(preset,encoding='utf-8')
(mql/'Profiles'/'Tester').mkdir(parents=True,exist_ok=True)
(mql/'Profiles'/'Tester'/setname).write_text(preset,encoding='utf-16')
for name,start,end,visual in [('visual_smoke','2026.10.19','2026.10.21',1),('full_three_months','2026.07.21','2026.10.21',0)]:
 report=str((root/'checks'/f'{name}.htm').resolve())
 config=f'''[Tester]
Expert=ORB_EA.ex5
ExpertParameters={setname}
Symbol=XAUUSD
Period=M5
Model=4
ExecutionMode=0
Optimization=0
FromDate={start}
ToDate={end}
ForwardMode=0
Deposit=994.04
Currency=USD
Leverage=1:1000
UseLocal=1
UseRemote=0
UseCloud=0
Visual={visual}
Report={report}
ReplaceReport=1
ShutdownTerminal=0
'''
 (root/'checks'/f'{name}.ini').write_text(config,encoding='utf-16')
print('Created explicit 76-input default preset, visual smoke and 3-month real-tick tester configurations.')
