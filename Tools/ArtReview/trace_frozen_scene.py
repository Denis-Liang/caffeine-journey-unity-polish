"""Resolve shipping scene and prefab dependencies against GUIDs from the frozen Git tree."""
import argparse,json,re,subprocess
from pathlib import Path
ROOT='UnityRemake/Assets/'
class GitTree:
    def __init__(self,rev):
        raw=subprocess.check_output(['git','ls-tree','-r','-z',rev,'--','UnityRemake'])
        self.ids={}
        for row in raw.split(b'\0'):
            if not row:continue
            meta,p=row.split(b'\t',1);self.ids[p.decode('utf8')]=meta.split()[2].decode()
        self.reader=subprocess.Popen(['git','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def text(self,path):
        oid=self.ids[path];self.reader.stdin.write((oid+'\n').encode());self.reader.stdin.flush()
        header=self.reader.stdout.readline().split()
        if header[1]!=b'blob':raise ValueError(str(header))
        raw=self.reader.stdout.read(int(header[2]));self.reader.stdout.read(1);return raw.decode('utf8',errors='replace')
    def close(self):self.reader.stdin.close();self.reader.wait()
def audit(rev,output):
    tree=GitTree(rev);guids={};models={};by_file={}
    try:
        for path,oid in tree.ids.items():
            if not path.startswith(ROOT) or not path.endswith('.meta'):continue
            data=tree.text(path);found=re.search(r'^guid:\s*([0-9a-f]{32})',data,re.M)
            if found:guids[found[1]]=path[:-5]
            if not path.lower().endswith('.fbx.meta'):continue
            models[path[:-5]]={m.group(1):m.group(2) for m in re.finditer(r'^\s*(meshCompression|animationCompression|skinWeightsMode|globalScale|useFileScale):\s*([^\r\n]+)',data,re.M)}
        prefabs=[p for p in tree.ids if p.startswith(ROOT) and (p.startswith(ROOT+'Resources/World/') and p.endswith('.prefab') or p.endswith('/KyotoTeaService.prefab') or p.endswith('/Journey.unity'))]
        lod=0
        for path in prefabs:
            txt=tree.text(path);refs={guids[x] for x in set(re.findall(r'guid:\s*([a-f0-9]{32})',txt)) if x in guids}
            count=len(re.findall(r'^--- !u!205 ',txt,re.M));lod+=count
            by_file[path]={'sha':tree.ids[path],'unityLODGroupComponents':count,'models':sorted(x for x in refs if x.endswith('.fbx')),'nestedPrefabs':sorted(x for x in refs if x.endswith('.prefab')),'materials':sorted(x for x in refs if x.endswith('.mat')),'scripts':sorted(x for x in refs if x.endswith('.cs'))}
        quality=tree.text('UnityRemake/ProjectSettings/QualitySettings.asset')
        pc=quality.split('name: PC',1)[1]
        value=lambda name:re.search(r'^\s*'+name+r':\s*(\S+)',pc,re.M).group(1)
        data={'rev':subprocess.check_output(['git','rev-parse',rev],text=True).strip(),'resolution':'GUIDs and imported data from Git at the frozen revision, independent of the live rework scene','pcQuality':{k:value(k) for k in ('lodBias','maximumLODLevel','globalTextureMipmapLimit')},'lodGroupComponentCountInListedUnityScenesAndPrefabs':lod,'listedScenesAndPrefabs':by_file,'importedModels':models}
        output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    finally:tree.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('frozen');p.add_argument('output',type=Path);a=p.parse_args();audit(a.frozen,a.output)
