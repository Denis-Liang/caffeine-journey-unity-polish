"""Render the authored right hand and its clay handle at source frames 20, 49 and 132."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def direction(object_, point):
    object_.rotation_euler=(point-object_.location).to_track_quat('-Z','Y').to_euler()


def main(output):
    output.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    body=bpy.data.objects['HostSkin']
    handle=bpy.data.objects['SideHandle']
    rig=bpy.data.objects['HostRig']
    for item in scene.objects:
        if item.type=='MESH' and item not in (body,handle):item.hide_render=True
        if item.type=='LIGHT':item.hide_render=True
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.use_nodes=False
    scene.render.resolution_x=430
    scene.render.resolution_y=330
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG'
    scene.render.film_transparent=False
    world=bpy.data.worlds.new('Neutral studio')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.20,.22,.22,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.7
    scene.world=world
    camera_data=bpy.data.cameras.new('Right hand')
    camera=bpy.data.objects.new('Right hand',camera_data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera_data.lens=97
    camera_data.clip_start=.005
    for name,loc,energy in [('Key',(-1.7,-2,2.5),140),('Fill',(.7,.5,2.2),65)]:
        light=bpy.data.lights.new(name,'AREA')
        light.energy=energy
        light.shape='DISK'
        light.size=1
        lamp=bpy.data.objects.new(name,light)
        scene.collection.objects.link(lamp)
        lamp.location=loc
        direction(lamp,Vector((0,0,1)))
    for frame in (20,49,132):
        scene.frame_set(frame)
        wrist=rig.matrix_world@rig.pose.bones['Hand.R'].head
        index=rig.matrix_world@rig.pose.bones['Index1.R'].head
        point=wrist.lerp(index,.62)
        camera.location=point+Vector((-.37,-.19,.16))
        direction(camera,point)
        scene.render.filepath=str(output/('f%03d.jpg'%frame))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
