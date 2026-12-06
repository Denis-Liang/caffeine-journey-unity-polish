"""Authoring review of the same socket positions and stream gates consumed by the game."""
import math,bpy
from mathutils import Vector,kdtree
from kyoto_craft import radial

def measure_contact(scene,body,parts):
    frames=[27,39,49,58,68,76,87,99,108,118,128]
    measured=[]
    for f in frames:
        scene.frame_set(f);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
        skin=body.evaluated_get(deps);cloud=kdtree.KDTree(len(skin.data.vertices))
        for v in skin.data.vertices:cloud.insert(skin.matrix_world@v.co,v.index)
        cloud.balance()
        each={}
        for key,ob in parts.items():
            evalpart=ob.evaluated_get(deps)
            verts=[v for v in evalpart.data.vertices if (v.co.y>.105 if key=='Handle' else v.co.z>.144)]
            shortest=min(cloud.find(evalpart.matrix_world@v.co)[2] for v in verts)
            each[key]=round(shortest,5)
        measured.append({'frame':f,'closestSkinToSurfaceM':each})
    return measured

def author_preview(scene,anchors,cups,m):
    f0=scene.frame_current
    for idx,(cup,first,last) in enumerate(zip(cups,(49,87),(68,108))):
        # Set profile at the actual cup's foot and lift through its sloping interior.
        meniscus=radial('PreviewLiquidAB'[0:13]+str(idx),[(.0001,0),(.97,.0001),(1,.0003),(.99,.0011),(.96,.0006),(.0001,.0006)],[m['Tea']],cup,width=64)
        geo=bpy.data.curves.new('PreviewInfusion'+str(idx),'CURVE');geo.dimensions='3D';geo.resolution_u=5;geo.bevel_depth=.0024;geo.resolution_u=8;geo.bevel_resolution=3;geo.use_fill_caps=True
        spline=geo.splines.new('POLY');spline.points.add(7)
        stream=bpy.data.objects.new('PreviewStream'+str(idx),geo);bpy.context.collection.objects.link(stream);geo.materials.append(m['Tea'])
        for f in range(1,146):
            scene.frame_set(f)
            v=max(0,min(1,(f-first)/(last-first)))
            z=.016+.031*v;r=.020+.029*v**.55
            meniscus.location.z=z;meniscus.scale=(r,r,1 if f>=first else .0001)
            meniscus.hide_render=f<first;meniscus.hide_viewport=f<first
            for k in ('location','scale','hide_render','hide_viewport'):meniscus.keyframe_insert(data_path=k,frame=f)
            a=anchors['SpoutTip'].matrix_world.translation.copy();b=cup.matrix_world@Vector((0,0,z+.001))
            for i,p in enumerate(spline.points):
                t=i/7
                q=a.lerp(b,t);q.x+=.009*math.sin(t*math.pi)*(1.-t);p.co=(*q,1)
                p.radius=(.75+.2*math.sin(t*4-f*.3)) if first<=f<=last else .0001
                p.keyframe_insert(data_path='co',frame=f);p.keyframe_insert(data_path='radius',frame=f)
            stream.hide_render=not first<=f<=last;stream.hide_viewport=stream.hide_render
            stream.keyframe_insert(data_path='hide_render',frame=f);stream.keyframe_insert(data_path='hide_viewport',frame=f)
    scene.frame_set(f0)

