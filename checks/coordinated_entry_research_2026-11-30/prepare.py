"""Seed an owned portable tester and compile the two preregistered entry gates."""
import hashlib,json,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
SRC=PROJECT/'checks/risk_study/research_terminal'
DEST=HERE/'terminal'
PLAN=json.loads((HERE/'plan.json').read_text())

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

GATE=r'''
// Diagnostic data are read only after the original entry filters passed.
bool ResearchEntryAllowed(const Session &session,const int direction,const MqlRates &closed)
{
   double span=closed.high-closed.low;
   bool candle_data=(span>0 && MathIsValidNumber(span) && closed.open>0 && closed.close>0);
   double body=(candle_data ? MathAbs(closed.close-closed.open)/span : 0);
   double location=(candle_data ? (closed.close-closed.low)/span : 0);
   bool candle_ok=(candle_data && direction*(closed.close-closed.open)>0 && body+1e-10>=0.50 &&
                  (direction>0 ? location+1e-10>=0.75 : location-1e-10<=0.25));
   double recent=0,older=0;
   bool ema_data=(BufferValue(g_ema_handle,1,recent) && BufferValue(g_ema_handle,4,older));
   bool slope_ok=(ema_data && direction*(recent-older)>0);
   Log(2,StringFormat("RESEARCH_FEATURE direction=%d signal_bar=%s body_fraction=%.10f close_location=%.10f candle_data=%s candle_pass=%s EMA_shift1=%.10f EMA_shift4=%.10f ema_data=%s slope_pass=%s range_width=%.10f closed_D1_ATR=%.10f",
       direction,TimeToString(closed.time,TIME_DATE|TIME_SECONDS),body,location,(string)candle_data,(string)candle_ok,
       recent,older,(string)ema_data,(string)slope_ok,session.high-session.low,g_daily_atr));
   if(InpResearchCandleQuality)
   {
      if(!candle_data) return Filter(false,"RESEARCH CANDLE DATA zero or invalid signal range");
      if(!candle_ok) return Filter(false,"RESEARCH CANDLE quality");
   }
   if(InpResearchEMASlope)
   {
      if(!ema_data) return Filter(false,"RESEARCH SLOPE DATA missing closed H1 EMA");
      if(!slope_ok) return Filter(false,"RESEARCH SLOPE direction");
   }
   return true;
}

'''

def main():
    if (HERE/'build_manifest.json').exists(): print('Existing preparation preserved');return
    if DEST.exists():raise RuntimeError('Partial research folder already exists; preserve it')
    if shutil.disk_usage(HERE).free<4*1024**3:raise RuntimeError('Need 4 GiB free before seeding; no cleanup authorized')
    src=SRC/'MQL5/Experts/ORB_EA.mq5'
    assert digest(src)==PLAN['reference_source_sha256']
    assert digest(SRC/'MQL5/Experts/ORB_EA.ex5')==PLAN['reference_build_sha256']
    DEST.mkdir(parents=True)
    for n in ['terminal64.exe','metatester64.exe','MetaEditor64.exe']:shutil.copy2(SRC/n,DEST/n)
    (DEST/'Config').mkdir()
    for n in ['accounts.dat','servers.dat','common.ini']:shutil.copy2(SRC/'Config'/n,DEST/'Config'/n)
    shutil.copytree(SRC/'MQL5/Include',DEST/'MQL5/Include')
    for n in ['MQL5/Experts','MQL5/Profiles/Tester','MQL5/Profiles/Charts/Research_Empty']:(DEST/n).mkdir(parents=True,exist_ok=True)
    broker=Path('bases/Headway-Demo')
    shutil.copytree(SRC/broker/'symbols',DEST/broker/'symbols')
    for s in PLAN['symbols']:
        for category,patterns in [('history',['*.hcc']),('ticks',['2025*.tkc','*.dat'])]:
            d=DEST/broker/category/s;d.mkdir(parents=True)
            for pattern in patterns:
                for f in (SRC/broker/category/s).glob(pattern):shutil.copy2(f,d/f.name)
    text=src.read_text(encoding='utf-8-sig')
    anchor='input group "01 Identity and signal"'
    assert text.count(anchor)==1
    text=text.replace(anchor,'input bool InpResearchCandleQuality=false; // TESTER ONLY\ninput bool InpResearchEMASlope=false; // TESTER ONLY\n'+anchor)
    anchor='void Evaluate(const datetime now,const bool touch)'
    assert text.count(anchor)==1
    text=text.replace(anchor,GATE+anchor)
    anchor='      if(!EntryFilters(g_sessions[i],direction,price,now)) continue;'
    assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n      if(!touch && !ResearchEntryAllowed(g_sessions[i],direction,bars[1])) continue;')
    anchor='int OnInit()\n{'
    assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n   if(!MQLInfoInteger(MQL_TESTER)) { Print("Research only: account chart rejected"); return INIT_FAILED; }\n   if((InpResearchCandleQuality || InpResearchEMASlope) && InpTouchEntry) return INIT_PARAMETERS_INCORRECT;\n   if(InpResearchEMASlope && (!InpEMAFilter || InpTrendTF!=PERIOD_H1 || InpEMAPeriod!=200)) return INIT_PARAMETERS_INCORRECT;')
    buildsrc=DEST/'MQL5/Experts/ORB_EA.mq5';buildsrc.write_text(text,encoding='utf-8')
    (HERE/'build').mkdir();shutil.copy2(buildsrc,HERE/'build/ORB_EntryQualityResearch.mq5')
    log=HERE/'compile.log'
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    subprocess.run([str(DEST/'MetaEditor64.exe'),'/portable',f'/compile:{buildsrc}',f'/log:{log}'],cwd=DEST,startupinfo=startup,timeout=90)
    if '0 errors, 0 warnings' not in log.read_bytes().decode('utf-16-le',errors='replace'):raise RuntimeError('Compile warnings/errors; inspect compile.log')
    manifest={'reference_source_sha256':digest(src),'reference_build_sha256':PLAN['reference_build_sha256'],
              'research_source_sha256':digest(buildsrc),'build_sha256':digest(buildsrc.with_suffix('.ex5')),
              'compile_result':'0 errors, 0 warnings','plan_sha256':digest(HERE/'plan.json'),
              'preregistration_sha256':digest(HERE/'PREREGISTRATION.md')}
    (HERE/'build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8');print(json.dumps(manifest,indent=2))

if __name__=='__main__':main()
