"""Cut the notebook sling into the actual moving shoulder and add a low rounded welt."""
import bpy
import bmesh
from mathutils import Vector

# The top portion follows the shoulder fore/aft; the lower portion passes from
# the left shoulder to the right satchel along both the front and the back.
LINE=[(.861,.184),(.898,.177),(.934,.162),(1.205,-.020),
      (1.267,-.064),(1.312,-.099),(1.346,-.122),(1.370,-.133),
      (1.405,-.137),(1.465,-.138)]
def section(z):
    for (lo,x0),(hi,x1) in zip(LINE,LINE[1:]):
        if z<=hi:
            m=(x1-x0)/(hi-lo)
            return x0+m*(z-lo)
    return LINE[-1][1]

def sew_notebook_sling(shell,rig):
    old=[ob for ob in rig.children if ob.name.startswith('Workwear notebook sling')]
    if len(old)!=3:raise ValueError('The editable source must contain the three original shoulder strap panels')
    leather=old[0].data.materials[0]
    for ob in old:
        bpy.data.objects.remove(ob,do_unlink=True)
    mat=next((i for i,m in enumerate(shell.data.materials) if m==leather),-1)
    if mat<0:
        mat=len(shell.data.materials);shell.data.materials.append(leather)
    bm=bmesh.new();bm.from_mesh(shell.data)
    def cut(fs,point,normal):
        if not fs:return
        geom=set(fs)|{v for f in fs for v in f.verts}|{e for f in fs for e in f.edges}
        bmesh.ops.bisect_plane(bm,geom=list(geom),plane_co=Vector(point),plane_no=Vector(normal),dist=.0000005)
    for z,_ in LINE:
        fs=[f for f in bm.faces if any(v.co.z<=z+.00001 for v in f.verts) and any(v.co.z>=z-.00001 for v in f.verts)]
        cut(fs,(0,0,z),(0,0,1))
    for (lo,x0),(hi,x1) in zip(LINE,LINE[1:]):
        slope=(x1-x0)/(hi-lo)
        for offset in (-.017,-.014,-.011,0.,.011,.014,.017):
            fs=[f for f in bm.faces if lo-.000001<f.calc_center_median().z<hi+.000001]
            cut(fs,(x0+offset,0,lo),(1,0,-slope))
    bm.normal_update()
    mask=bm.faces.layers.int.new('NotebookSlingSurface')
    pending={f for f in bm.faces if LINE[0][0]<f.calc_center_median().z and abs(f.calc_center_median().x-section(f.calc_center_median().z))<.017}
    components=[]
    while pending:
        seed=pending.pop();connected={seed};frontier=[seed]
        while frontier:
            current=frontier.pop()
            adjacent={n for edge in current.edges for n in edge.link_faces if n in pending}
            connected.update(adjacent);pending.difference_update(adjacent);frontier.extend(adjacent)
        components.append(connected)
    band=max(components,key=len)
    coords=[f.calc_center_median() for f in band]
    if min(p.y for p in coords)>-.070 or max(p.y for p in coords)<.070 or max(p.z for p in coords)<1.36:
        raise ValueError('Shoulder seam does not connect both sides of the coat')
    for f in band:
        f.material_index=mat;f[mask]=1
    adjustments=[]
    for v in {v for f in band for v in f.verts}:
        p=v.co;d=abs(p.x-section(p.z))
        if p.z<LINE[0][0] or d>=.017:continue
        # The rise and fall occur inside an accurately cut 34-mm wide band.
        # Outside and inside share seam vertices and interpolated cloth weights.
        t=min(1.,(.017-d)/.003);height=.0035*t*(2-t)+.00055*(1-min(1,d/.016))**2
        adjustments.append((v,v.normal.copy()*height))
    for v,d in adjustments:v.co+=d
    bm.to_mesh(shell.data);bm.free();shell.data.update()
    for ob in list(rig.children):
        if not ob.name.startswith(('Felled seam rear yoke','Workwear concealed placket','Workwear field pocket flap')):continue
        layer=bmesh.new();layer.from_mesh(ob.data)
        # Cut both edges before trimming an underlay. A broad pocket polygon
        # straddling the band must not disappear in its entirety.
        for (lo,x0),(hi,x1) in zip(LINE,LINE[1:]):
            slope=(x1-x0)/(hi-lo)
            for edge in (-.018,.018):
                fs=[f for f in layer.faces if any(lo-.012<=v.co.z<=hi+.012 for v in f.verts)]
                if fs:
                    elements=set(fs)|{v for f in fs for v in f.verts}|{e for f in fs for e in f.edges}
                    bmesh.ops.bisect_plane(layer,geom=list(elements),plane_co=Vector((x0+edge,0,lo)),plane_no=Vector((1,0,-slope)),dist=.0000005)
        between=[f for f in layer.faces if abs(f.calc_center_median().x-section(f.calc_center_median().z))<.018 and f.calc_center_median().z>LINE[0][0]]
        if between:bmesh.ops.delete(layer,geom=between,context='FACES')
        layer.to_mesh(ob.data);layer.free();ob.data.update()
    shell['notebookSling']='34 mm continuous raised leather, joined across front, shoulder and back on the deforming coat.'
    return len(band)
