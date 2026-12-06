"""Classify a Play Mode export using Blender's triangle BVH (independent of Unity IK)."""
import json,struct,sys
from pathlib import Path
import numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1]/'OverlapReview')]
from mesh_survey import Surface
from jar_shell import measure
folder=Path(sys.argv[sys.argv.index('--')+1])
with (folder/'jar-skin-and-fixtures.bin').open('rb') as f:
    def count():return struct.unpack('<i',f.read(4))[0]
    def data(n,dtype):return np.frombuffer(f.read(n*4),dtype)
    def geometry():
        v=data(count()*3,'<f4').reshape(-1,3);tri=data(count(),'<i4').reshape(-1,3)
        return Surface((None,None,tri,None,None,None),v)
    def string():
        length=0;shift=0
        while True:
            b=f.read(1)[0];length|=(b&127)<<shift
            if b<128:break
            shift+=7
        return f.read(length).decode('utf8')
    body=geometry();names=[];joints=[]
    for _ in range(count()):names.append(string());joints.append(data(3,'<f4'))
    dominant=data(len(body.vertices),'<i4');jar=geometry()
    if f.read(1):raise ValueError("unconsumed geometry")
details=measure(jar,body.vertices,dominant,names,joints[names.index('Hand.L')])
pairs=body.hierarchy().overlap(jar.hierarchy())
report={'bodyVertices':len(body.vertices),'jarTriangles':len(jar.tri),'bodyJarTrianglePairs':len(pairs),'hollowShell':details}
(folder/'complete-hand-shell.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('crossings',len(pairs),'wrist',details['wristWithin50mm.L'],'thumb',details['Thumb1.L'],flush=True)

