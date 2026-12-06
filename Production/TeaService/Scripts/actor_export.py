"""Render batching for Unity while preserving separate editable garment layers in Blender.
Each batch retains vertex groups and UVs. The facial sculpt is evaluated once at bind pose.
"""
import bpy
from mathutils import Matrix
from repair_uv import ensure_primary_uv

def export_actor(path,animated=True,source_objects=None):
    bpy.ops.object.mode_set(mode='OBJECT') if bpy.context.mode!='OBJECT' else None
    scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
    scene.frame_set(1);opt=rig.data.pose_position;rig.data.pose_position='REST';bpy.context.view_layer.update()
    stage=bpy.data.collections.new('FBX export stage');scene.collection.children.link(stage)
    current=list(scene.objects) if source_objects is None else list(source_objects);made=[];muted={};batches={};names={}
    protected=('HostEye','Iris','UpperLid','LowerLid','LowerLash','Pupil')
    def add(ob):stage.objects.link(ob);made.append(ob);return ob
    try:
        for obj in current:
            if obj.type!='MESH' or obj.parent!=rig or obj.name.startswith(protected):continue
            if any(md.type!='ARMATURE' for md in obj.modifiers):
                # Capture masked, sculpted face/hands once. Frame sampling can then
                # operate on the small armature without retessellating a complete body.
                deps=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(deps)
                data=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=deps)
                ensure_primary_uv(data)
                proxy=obj.copy();proxy.data=data;proxy.modifiers.clear();add(proxy)
                if len(proxy.vertex_groups)!=len(obj.vertex_groups):
                    raise RuntimeError('Baked skin lost vertex group names')
                if obj.vertex_groups and not any(v.groups for v in data.vertices):
                    raise RuntimeError('Baked skin lost deform weights')
                mod=proxy.modifiers.new('Skeletal skin','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
                oldname=obj.name;obj.name=oldname+'__Editable';proxy.name=oldname;names[obj]=oldname
                muted[obj]=obj.hide_viewport;obj.hide_viewport=True
                print('EXPORT_SKIN',len(data.vertices),'vertices',len(proxy.vertex_groups),'weights',flush=True)
                continue
            ensure_primary_uv(obj.data)
            if len(obj.data.materials)!=1 or any(md.type!='ARMATURE' for md in obj.modifiers):continue
            mat=obj.data.materials[0]
            if mat:batches.setdefault(mat.name,[]).append(obj)
        for key,obs in batches.items():
            if len(obs)<3:continue
            vv=[];ff=[];layer=[];smooth=[];weights={}
            for ob in obs:
                offset=len(vv);M=rig.matrix_world.inverted()@ob.matrix_world
                vv.extend(tuple(M@v.co) for v in ob.data.vertices)
                uv=ob.data.uv_layers.active
                for p in ob.data.polygons:
                    ff.append(tuple(i+offset for i in p.vertices));smooth.append(p.use_smooth)
                    layer.append([uv.data[k].uv[:] for k in p.loop_indices] if uv else [(0,0)]*len(p.vertices))
                nm=[g.name for g in ob.vertex_groups]
                for v in ob.data.vertices:
                    for g in v.groups:
                        if g.group<len(nm):weights.setdefault(nm[g.group],[]).append((v.index+offset,g.weight))
                muted[ob]=ob.hide_viewport;ob.hide_viewport=True
            data=bpy.data.meshes.new('Tailoring '+key);data.from_pydata(vv,[],ff);data.update()
            ob=add(bpy.data.objects.new('Tailoring_'+key,data));ob.parent=rig;data.materials.append(bpy.data.materials[key]);uv=data.uv_layers.new(name='UVMap')
            for p,sm,attr in zip(data.polygons,smooth,layer):
                p.use_smooth=sm
                for i,coord in zip(p.loop_indices,attr):uv.data[i].uv=coord
            ensure_primary_uv(data)
            for n,values in weights.items():
                g=ob.vertex_groups.new(name=n)
                for j,w in values:g.add([j],w,'REPLACE')
            mod=ob.modifiers.new('Sewn to rig','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
        rig.data.pose_position=opt;bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT')
        for o in current+made:
            if o not in muted and o.type in {'MESH','ARMATURE','EMPTY'}:o.select_set(True)
        bpy.context.view_layer.objects.active=rig
        print('EXPORT_BUNDLED',len(muted),'editable items compiled into',len(made),'render items',flush=True)
        bpy.ops.export_scene.fbx(filepath=str(path),axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
            use_selection=True,use_mesh_modifiers=True,add_leaf_bones=False,object_types={'ARMATURE','EMPTY','MESH'},use_custom_props=True,
            bake_anim=animated,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,
            bake_anim_simplify_factor=0.0,path_mode='RELATIVE')
    finally:
        for o in made:
            data=o.data;bpy.data.objects.remove(o,do_unlink=True)
            if data and data.users==0:bpy.data.meshes.remove(data)
        for o,had in muted.items():o.hide_viewport=had
        for o,old in names.items():o.name=old
        bpy.data.collections.remove(stage);rig.data.pose_position=opt
        bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.context.view_layer.update()

