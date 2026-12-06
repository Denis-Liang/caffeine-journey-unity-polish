"""Retain every final-release native Player.log and the exact diagnostic matches per launched PID."""
import argparse,hashlib,json,re,zipfile
from pathlib import Path
RULES={'exception':r'exception','fatal':r'\bfatal\b','error':r'\berror\b','warning':r'\bwarning\b',
       'failed':r'failed to','save':r'Journey save:','renderTargetRelease':r'Releasing render texture'}
def run(evidence,raw):
    sessions=json.loads((evidence/'launch-sources.json').read_text(encoding='utf8'))['sessions']
    ids={str(row.get('pid',row.get('processId'))):name for name,row in sessions.items()}
    found={};counts={k:0 for k in RULES};dest=evidence/'process-logs.zip'
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as out:
        for identity in raw.rglob('pid.json'):
            pid=str(json.loads(identity.read_text(encoding='utf8'))['pid'])
            if pid not in ids:continue
            path=identity.parent/'Player.log'
            content=path.read_bytes();source=content.decode('utf-8-sig',errors='replace').splitlines();matches={}
            for rule,pattern in RULES.items():
                hit=[dict(line=i+1,text=line) for i,line in enumerate(source) if re.search(pattern,line,flags=re.I)]
                counts[rule]+=len(hit)
                if hit:matches[rule]=hit
            member=ids[pid].rsplit('/',1)[0]+'/'+pid+'-Player.log'
            out.writestr(member,content)
            found[pid]=dict(launch=ids[pid],member=member,sha256=hashlib.sha256(content).hexdigest(),matches=matches)
    if set(found)!=set(ids):raise RuntimeError(('Unmatched ordinary logs',sorted(set(ids)-set(found))))
    with zipfile.ZipFile(dest) as z:
        if z.testzip():raise RuntimeError('Native logs archive integrity failed')
    (evidence/'log-scan.json').write_text(json.dumps(dict(processCount=len(found),patternCounts=counts,records=found),indent=2),encoding='utf8')
    print(len(found),counts)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('raw',type=Path)
    a=p.parse_args();run(a.evidence.resolve(),a.raw.resolve())

