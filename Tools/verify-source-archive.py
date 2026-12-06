"""Cross-check an unpackable source release against the isolated Blender audit and Unity checkout."""
import argparse,hashlib,json,re,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('report',type=Path)
a=p.parse_args();root=Path(__file__).resolve().parents[1]
dcc=json.loads((root/'Verification/Art/Portable-Blender-source-audit.json').read_text(encoding='utf-8-sig'))
if dcc['issues']:raise RuntimeError(dcc['issues'])
def digest(f):return hashlib.file_digest(f,'sha256').hexdigest()
prefix='Caffeine Journey - Source/'
with zipfile.ZipFile(a.archive) as archive:
    files={n[len(prefix):] for n in archive.namelist() if n.startswith(prefix) and not n.endswith('/')}
    models={n for n in files if n.lower().endswith('.blend')}
    expected={x['source'].replace('\\','/'):x['sha256'].lower() for x in dcc['sources']}
    if models!=set(expected):raise ValueError((models^set(expected)))
    for key,h in expected.items():
        with archive.open(prefix+key) as member:
            if digest(member)!=h:raise ValueError(key)
    unity=set()
    for area in ('Assets','Packages','ProjectSettings'):
        for file in (root/'UnityRemake'/area).rglob('*'):
            if not file.is_file():continue
            key=file.relative_to(root).as_posix();unity.add(key)
            with archive.open(prefix+key) as packed,file.open('rb') as original:
                if digest(packed)!=digest(original):raise ValueError(key)
    if {n for n in files if n.startswith('UnityRemake/')}!=unity:raise ValueError('Project membership differs')
    if not {'UnityRemake/Assets/Scenes/Journey.unity','UnityRemake/Assets/Resources/JourneyGraph.json','Tools/QA/inspect-london-hold.py'}<=files:raise ValueError('Scene, data or validation sources missing')
    if any('/Library/' in n or '/.git/' in n for n in files):raise ValueError('Unexpected cache or repository internals')
    asset_files={name for name in unity if name.startswith('UnityRemake/Assets/')}
    guids={}
    for name in sorted(asset_files):
        if not name.endswith('.meta'):
            if name+'.meta' not in asset_files:raise ValueError('Missing asset metadata: '+name)
            continue
        match=re.search(rb'^guid: ([0-9a-f]{32})\s*$',archive.read(prefix+name),re.MULTILINE)
        if not match:raise ValueError('Invalid asset GUID: '+name)
        guid=match[1].decode('ascii')
        if guid in guids:raise ValueError('Duplicate asset GUID: '+name+' and '+guids[guid])
        guids[guid]=name
    source_index=json.loads(archive.read(prefix+'Documentation/ContentLock/source-index.json'))
    frozen_prefix=prefix+'Reference/'+source_index['sourceCommit'][:7]+'/'
    for item in source_index['keyFiles']:
        with archive.open(frozen_prefix+item['file']) as member:
            if digest(member)!=item['sha256']:raise ValueError('Original content checksum differs: '+item['file'])
with a.archive.open('rb') as f:zipsha=digest(f)
report={'archive':a.archive.name,'bytes':a.archive.stat().st_size,'sha256':zipsha,'editable_models_matched_to_separate_dcc_audit':len(models),
        'embedded_images_in_those_models':dcc['decodedPackedImages'],'unity_project_files_matched':len(unity),'archive_files':len(files),
        'unique_asset_guids':len(guids),'locked_historical_file_hashes':len(source_index['keyFiles']),'status':'pass'}
a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(report)

