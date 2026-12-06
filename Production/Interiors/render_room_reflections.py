"""Render the actual bar interior to a linear HDR latitude-longitude map for the Unity probe."""
from pathlib import Path
import sys, math
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
dest=root/'UnityRemake/Assets/Art/Stations/Reflections'
dest.mkdir(parents=True,exist_ok=True)
def area(name,position,target,watts,size,colour):
    data=bpy.data.lights.new(name,'AREA');data.energy=watts;data.shape='DISK';data.size=size;data.color=colour
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj);obj.location=position
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def setup(room):
    bpy.ops.wm.open_mainfile(filepath=str(root/'Production/HistoricalRooms'/(room+'.blend')))
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8
    s.cycles.max_bounces=3;s.cycles.use_denoising=True
    world=bpy.data.worlds.new('Diffuse cloud cover');world.use_nodes=True;s.world=world
    sky=world.node_tree.nodes.get('Background')
    sky.inputs['Color'].default_value=(.65,.73,.83,1);sky.inputs['Strength'].default_value=.46
    area('Window',(-3.65,-.8,2.6),(.1,.3,1),520,3.2,(.84,.91,1))
    area('Counter return',(.6,1.4,3.35),(0,.6,.9),250,2.1,(1,.83,.64))
    area('Front bounce',(1,-3.2,2.1),(0,.4,1),160,2.5,(.92,.95,1))
    if room=='londonCoffee':area('Hearth',(-2.9,3.1,.51),(-2.0,1.1,1.1),58,.65,(1,.37,.11))
    return s
def render(room):
    s=setup(room)
    cam=bpy.data.cameras.new('Probe lens');cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR'
    obs=bpy.data.objects.new('Counter height probe',cam);s.collection.objects.link(obs);s.camera=obs
    obs.location=(0,-.56,1.40);obs.rotation_euler=(math.pi/2,0,0)
    s.render.resolution_x=768;s.render.resolution_y=384;s.render.resolution_percentage=100
    s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
    s.render.filepath=str(dest/(room+'.exr'));bpy.ops.render.render(write_still=True)
    print('INTERIOR_REFLECTION',s.render.filepath)
if __name__=='__main__':
    for room in sys.argv[sys.argv.index('--')+1:]:render(room)

