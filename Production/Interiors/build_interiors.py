"""Rebuild the three urban Blender sources, keeping every interactive mount in its original space.
Blender 5.2 --background --python Production/Interiors/build_interiors.py -- londonCoffee milan seattle
"""
from pathlib import Path
import sys
import bpy
project=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(project/'Production/HistoricalRooms'))
sys.path.insert(0,str(Path(__file__).parent))
import model_stations as original
from joinery import make_materials,Joinery
from room_craft import london,milan,seattle
from street_returns import streets
from room_returns_03 import urban

def prepare_join_uvs():
    # The legacy architectural join merges UV layers by name. Without a shared primary
    # layer Unity samples the corner texel of every new poster, gauge and timber face.
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or not obj.data.uv_layers:
            continue
        layers = obj.data.uv_layers
        authored = next((layer for layer in layers if layer.active_render),layers.active)
        if authored is None:
            continue
        uv0 = layers.get('UVMap')
        if uv0 is None:
            authored.name='UVMap'
        elif uv0 != authored:
            for dest,source in zip(uv0.data,authored.data):
                dest.uv=source.uv
        layers.active=layers['UVMap']
        layers.active.active_render=True

def old_surfaces(room,mats):
    oak='PubElm' if room=='londonCoffee' else 'FrenchPolish'
    replace={'Walnut':oak,'Chrome':'NickelPlate','Charcoal':'LampBlack','Brass':'OldBrass'}
    if room=='milan': replace.update({'OxBlood':'EnamelRed','Stone':'BarGraniglia'})
    if room=='seattle':replace['BankGreen']='BottleGreen'
    for obj in list(bpy.context.scene.objects):
        if obj.type!='MESH':continue
        if room=='milan' and obj.name.startswith(('Radiused cheek','Enamel boiler body','Polished front fascia','Heated cup rail')):
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        for i,material in enumerate(obj.data.materials):
            if not material:continue
            name=material.name
            if name in replace:obj.data.materials[i]=mats[replace[name]]
        if room=='milan' and obj.name.startswith('Terrazzo counter'):
            obj.data.materials[0]=mats['CounterMarble']
        # Original cube UVs stretched a single board graining over the full floor and wall.
        if len(obj.data.polygons)==6:
            uv=obj.data.uv_layers.active or obj.data.uv_layers.new(name='Metre scale')
            for face in obj.data.polygons:
                axes=sorted(range(3),key=lambda j:abs(face.normal[j]))[:2]
                if obj.dimensions[axes[1]]>obj.dimensions[axes[0]]:axes.reverse()
                for li in face.loop_indices:
                    v=obj.matrix_world@obj.data.vertices[obj.data.loops[li].vertex_index].co
                    uv.data[li].uv=(v[axes[0]]*.88,v[axes[1]]*.88)
def build(room):
    old_landscape=original.landscape
    def full_stage(n,api):
        old_landscape(n,api,open_west=True)
        mats=make_materials()
        bpy.context.view_layer.update()
        old_surfaces(n,mats)
        art=Joinery(mats)
        {'londonCoffee':london,'milan':milan,'seattle':seattle}[n](art)
        streets(art,n)
        urban(art,n)
        sites=art.finish()
        prepare_join_uvs()
        print('CRAFTED SET',n,sites,'editable groups')
    original.landscape=full_stage
    try:original.finish(room,{'londonCoffee':original.london,'milan':original.milan,'seattle':original.seattle}[room])
    finally:original.landscape=old_landscape
if __name__=='__main__':
    rooms=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['londonCoffee','milan','seattle']
    for room in rooms:build(room)

