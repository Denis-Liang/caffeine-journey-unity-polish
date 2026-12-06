"""Reopen every delivered Blender source outside its checkout and inspect required file dependencies."""
import bpy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path, PureWindowsPath

args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
archive_file=Path(args[args.index('--archive')+1]).resolve() if '--archive' in args else None
archive=zipfile.ZipFile(archive_file) if archive_file else None
if archive:
    members={n.split('/',1)[1]:n for n in archive.namelist() if '/' in n and not n.endswith('/')}
    def materialize(rel,dest):
        dest.parent.mkdir(parents=True,exist_ok=True)
        with archive.open(members[rel]) as source, dest.open('wb') as sink:shutil.copyfileobj(source,sink)
else:
    gitnames=subprocess.check_output(['git','-C',str(root),'ls-files','-z','--','Production','UnityRemake/Assets','Tools']).decode().split('\0')
    members={k:k for k in gitnames if k}
    def materialize(rel,dest):
        dest.parent.mkdir(parents=True,exist_ok=True)
        # Reopening and image decoding are read-only. A second directory entry lets a
        # low-space build machine move the entire checkout without duplicating its bytes.
        if '--read-only-hardlinks' in args:
            try:
                os.link(root/rel,dest)
                return
            except OSError:
                pass
        shutil.copy2(root/rel,dest)
files=sorted(k for k in members if k.startswith('Production/') and k.lower().endswith('.blend'))
if not files:raise ValueError('No Blender sources were found')

def key(path):return str(path).replace('\\','/')
def absolute(path):return PureWindowsPath(path).is_absolute() and not path.startswith('//')
def safe_name(path):
    q=Path(path)
    if q.is_absolute() and q.is_relative_to(root):return q.relative_to(root).as_posix()
    if absolute(path):return q.name
    return key(path)

rows=[];issues=[];packed_total=0;image_total=0;relative_needed=[];weak_absolute_files=[]
with tempfile.TemporaryDirectory(prefix='cj-relocated-native-') as temp:
    moved=Path(temp).resolve()
    if moved.parent!=Path(tempfile.gettempdir()).resolve():raise RuntimeError('Unexpected staging root')
    for rel in files:materialize(rel,moved/rel)
    for rel in files:
        scene_file=moved/rel
        bpy.ops.wm.open_mainfile(filepath=str(scene_file),load_ui=False,use_scripts=False)
        soft=Counter();soft_display={};strong={};packed_paths=set();images=[]
        for item in bpy.data.all_ids:
            ref=getattr(item,'library_weak_reference',None)
            if ref and ref.filepath:
                k=key(ref.filepath);soft[k]+=1;soft_display[k]=safe_name(ref.filepath)
        def needed(label,path):
            if path:strong.setdefault(key(path),set()).add(label)
        for lib in bpy.data.libraries:needed('linked blend library',lib.filepath)
        for im in bpy.data.images:
            if im.source not in {'FILE','SEQUENCE','TILED','MOVIE'} or not im.filepath:continue
            image_total+=1
            packs=list(im.packed_files)
            blobs=[f.packed_file for f in packs] or ([im.packed_file] if im.packed_file else [])
            if blobs:
                packed_total+=1;packed_paths.add(key(im.filepath))
                try:
                    size=[int(v) for v in im.size[:]]
                    if min(size)<=0 or not all(b.size>0 for b in blobs):raise ValueError('Empty embedded image')
                    # Force Blender to decode the packed payload; no external image files
                    # were staged unless separately detected as required relative inputs.
                    _=im.pixels[0]
                    images.append({'name':im.name,'pixels':size,'packedBytes':sum(b.size for b in blobs)})
                except Exception as exc:issues.append({'source':rel,'asset':im.name,'reason':'Embedded image failed to decode: '+str(exc)})
            else:needed('unpacked image '+im.name,im.filepath)
        for collection in ('sounds','movieclips','fonts','volumes','cache_files'):
            for item in getattr(bpy.data,collection):
                p=getattr(item,'filepath','')
                if not p or p=='<builtin>':continue
                if getattr(item,'packed_file',None) is not None:packed_paths.add(key(p))
                else:needed(collection+' '+item.name,p)
        outputs={key(s.render.filepath) for s in bpy.data.scenes}
        for p in bpy.utils.blend_paths(absolute=False,packed=False,local=False):
            k=key(p)
            if k not in soft and k not in packed_paths and k not in outputs:needed('Blender external input',p)
        external=[]
        for p,kinds in strong.items():
            if absolute(p):
                issues.append({'source':rel,'asset':safe_name(p),'reason':'Absolute required input','kinds':sorted(kinds)});continue
            resolved=Path(bpy.path.abspath(p)).resolve()
            if not resolved.is_relative_to(moved):
                issues.append({'source':rel,'asset':safe_name(p),'reason':'Required input escapes staged source'});continue
            req=resolved.relative_to(moved).as_posix()
            if req not in members:
                issues.append({'source':rel,'asset':req,'reason':'Required relative input absent from source package'});continue
            if not resolved.is_file():materialize(req,resolved)
            external.append(req);relative_needed.append(req)
        wa=[{'sourceMember':soft_display[k],'localDatablocks':count} for k,count in soft.items() if absolute(k)]
        if wa:weak_absolute_files.append(rel)
        with scene_file.open('rb') as opened:sha=hashlib.file_digest(opened,'sha256').hexdigest()
        rows.append({'source':rel,'sha256':sha,'meshObjects':sum(o.type=='MESH' for o in bpy.data.objects),'strongLibraryCount':len(bpy.data.libraries),'embeddedImages':images,'requiredPackageFiles':sorted(set(external)),'absoluteAppendProvenance':wa})
        print('PORTABLE_SOURCE',len(rows),rel,len(images),len(external),len(wa),flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
if archive:archive.close()
result={'method':'Each Blender file is staged under a different temporary root and reopened with Blender 5.2.5 LTS, with Python execution disabled. Packed image payloads are decoded. Required inputs, output paths and weak append provenance are classified separately.','scope':'Source ZIP '+archive_file.name if archive_file else 'Hydrated tracked Production blend files selected by the source packager; validate the final ZIP manifest against these SHA-256 values.','blendFiles':len(rows),'fileImages':image_total,'decodedPackedImages':packed_total,'strongLibraries':sum(v['strongLibraryCount'] for v in rows),'relativeRequiredMembers':sorted(set(relative_needed)),'filesWithAbsoluteAppendProvenance':weak_absolute_files,'issues':issues,'sources':rows}
out=(archive_file.with_name(archive_file.stem+'-Blender-source-audit.json') if archive_file else root/'Verification/Art/Portable-Blender-source-audit.json')
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('PORTABLE_SUMMARY',len(rows),image_total,packed_total,len(relative_needed),len(weak_absolute_files),issues,flush=True)
if issues:sys.exit(3)

