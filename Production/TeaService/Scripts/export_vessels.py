"""Run with Blender -b --factory-startup -P export_vessels.py -- WORKTREE."""
import sys
from pathlib import Path
import bpy
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kyoto_craft as art

def export_fbx(path,animated=False):
    bpy.ops.export_scene.fbx(filepath=str(path),axis_forward='-Z',axis_up='Y',apply_unit_scale=True,
         apply_scale_options='FBX_SCALE_UNITS',use_mesh_modifiers=True,add_leaf_bones=False,
         object_types={'ARMATURE','EMPTY','MESH'},use_custom_props=True,bake_anim=animated,
         bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,
         bake_anim_simplify_factor=0.0,path_mode='RELATIVE')

if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from build_performer import texture
    bpy.context.preferences.filepaths.save_version=0
    mats=art.make_materials();texture(mats,root/'UnityRemake/Assets/Art/Kyoto/TeaService/Textures');art.vessels(mats)
    rootdir=root/'Production/TeaService';rootdir.mkdir(parents=True,exist_ok=True)
    destination=root/'UnityRemake/Assets/Art/Kyoto/TeaService';destination.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(rootdir/'KyotoTeaVessels.blend'),compress=True)
    export_fbx(destination/'KyotoTeaVessels.fbx')

