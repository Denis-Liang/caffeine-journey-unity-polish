"""Inspect blinks and working expressions while the native input replay performs physical actions."""
import argparse,csv,json,shutil,subprocess
from pathlib import Path
from player_faces import ROOT,SAVES,sha,read_tsv,package_identity
CASES=(('AHe','gardenArrival','watchThumb'),('JiangnanMaker','roastScorch','removePinch'),
       ('TeaInnHost','returnTea','returnLiquor'),('HuishanPainter','salonCompose','salonSpring'),
       ('KyoSeller','kyotoReady','divideSencha'),('LondonKeeper','londonCoffeePrep','grindBeans'),
       ('MilanBarista','milanDosed','lockPortafilter'),('SeattleBarista','seattlePickup','carryToSeat'))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('work',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    exe=a.exe.resolve();work=a.work.resolve();data=json.loads((ROOT/'Evidence/Content/player-replay.json').read_text(encoding='utf8'))
    steps=[s for visit in data['cases'] for s in visit['steps']];observations=[]
    for actor,node,action in CASES:
        ss=next(s for s in steps if s['node']==node and s['action']==action);dest=work/actor;dest.mkdir(exist_ok=True,parents=True)
        profile=dest/'Profile';profile.mkdir(exist_ok=True)
        options=sorted(SAVES.glob('Personal/NaturalSaves/*-'+node+'.json'))+sorted(SAVES.glob('Branches/*/NaturalSaves/*-'+node+'.json'))
        if action=='carryToSeat':
            options=[q for q in options if any(m['key']=='cityUse' and m['value']=='meet' for m in json.loads(q.read_text(encoding='utf-8-sig')).get('marks',[]))]
        source=options[0];shutil.copy2(source,profile/'personal.json')
        schedule={'source':'Native input and actual performing facial rig','probe':True,'cases':[{'name':actor,'mode':'personal','steps':[ss]}]}
        plan=dest/'plan.json';plan.write_text(json.dumps(schedule),encoding='utf8')
        command=[str(exe),'-batchmode','-nographics','-journey-qa-profile',str(profile),'-journey-replay',str(plan),'-journey-facial-report',str(dest/'weights'),'-journey-evidence',str(dest),'-logFile',str(dest/'Player.log')]
        result=subprocess.run(command,cwd=exe.parent,timeout=80,creationflags=subprocess.CREATE_NO_WINDOW)
        proof=json.loads((dest/'native-result.json').read_text(encoding='utf-8-sig'))
        if result.returncode or proof['status']!='pass':raise ValueError((node,action,proof))
        rows=[r for file in (dest/'weights').glob(actor+'-*.tsv') for r in read_tsv(file) if r['acting']=='concentrate' and r['node']==node]
        if len(rows)<2:raise RuntimeError(('No face during native action',actor,node))
        observations.append({'actor':actor,'node':node,'action':action,'samplesDuringAction':len(rows),'focusRange':[min(float(r['focus']) for r in rows),max(float(r['focus']) for r in rows)],
                             'jawAtSettledAction':float(rows[-1]['jaw']),'saveSHA256':sha(source),'completedSteps':proof['completedSteps']})
        print(actor,action,len(rows),flush=True)
    a.out.parent.mkdir(exist_ok=True,parents=True)
    a.out.write_text(json.dumps({'assemblySHA256':sha(exe.parent/(exe.stem+'_Data/Managed/Assembly-CSharp.dll')),'package':package_identity(exe),'cases':observations},indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
