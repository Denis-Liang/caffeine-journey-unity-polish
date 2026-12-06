from pathlib import Path
import numpy as np,gzip
def load_mesh(path,target=None):
    pts=[];uv=[];faces=[];groups={};group=None
    for l in Path(path).read_text().splitlines():
        if l.startswith('v '):pts.append(tuple(map(float,l.split()[1:4])))
        elif l.startswith('vt '):uv.append(tuple(map(float,l.split()[1:3])))
        elif l.startswith('g '):group=l[2:].strip()
        elif l.startswith('f '):
            v=[tuple(int(s)-1 for s in a.split('/')[:2]) for a in l.split()[1:]]
            faces.append((group,v));groups.setdefault(group,set()).update(k[0] for k in v)
    xyz=np.array(pts)
    if target:
        for l in gzip.open(target,'rt'):
            if l.startswith('#') or not l.strip():continue
            j,x,y,z=l.split();xyz[int(j)]+=np.array([float(x),float(y),float(z)])
    return xyz,np.array(uv),faces,groups

