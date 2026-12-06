"""Open editable actor and service source files, enumerate packed images and catch missing files."""
import bpy,json,sys
from pathlib import Path

work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sources=[work/'Production/Characters/KyotoHost.blend',work/'Production/TeaService/KyotoPour.blend',work/'Production/TeaService/KyotoTeaVessels.blend']
sources.extend(sorted((work/'Production/Characters/Stations').glob('*.blend')))
checks=[];missing=[]
for file in sources:
    bpy.ops.wm.open_mainfile(filepath=str(file))
    images=[im for im in bpy.data.images if im.source=='FILE' and im.filepath and im.users>0]
    packed=[im for im in images if im.packed_file or im.packed_files]
    unresolved=[]
    for image in images:
        path=Path(bpy.path.abspath(image.filepath,library=image.library))
        if image not in packed and not path.exists():unresolved.append(image.name)
    for lib in bpy.data.libraries:
        if not Path(bpy.path.abspath(lib.filepath)).exists():unresolved.append(lib.name)
    missing.extend((file.name,name) for name in unresolved)
    rigs=[{'name':o.name,'bones':len(o.data.bones)} for o in bpy.context.scene.objects if o.type=='ARMATURE']
    checks.append({'source':str(file.relative_to(work)).replace('\\','/'),'activeFileImages':len(images),'packedFileImages':len(packed),'missingFileReferences':unresolved,'armatures':rigs})
report={'verification':'Opened each source with Blender '+bpy.app.version_string+' and resolved referenced images and external libraries.','sources':checks,'missingReferences':missing}
out=work/'Verification/Art/Native-source-dependencies.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('NATIVE_DEPS',len(checks),missing,flush=True)
if missing:sys.exit(3)

