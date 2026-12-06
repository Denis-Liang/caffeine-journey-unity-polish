"""Detailed botanical close-up of the same two-leaf field shoot, in metres, Blender 5.2."""
from pathlib import Path
from math import sin, cos, pi
import bpy, math, os, sys
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ["TEMP"])/"cj-remake-player-tests" if "--stage" in sys.argv else ROOT/"UnityRemake/Assets/Resources/Science"
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system="METRIC"
palette={"MatureLeaf":(.19,.31,.12),"LeafReverse":(.24,.35,.17),"BudLight":(.34,.45,.17),
         "LeafVein":(.32,.405,.18),"TeaPetiole":(.26,.32,.115),"BudDown":(.51,.56,.302),
         "EbonizedOak":(.039,.021,.012),"StudyBrass":(.31,.215,.10)}
materials={}
for key,rgb in palette.items():
    m=bpy.data.materials.new(key);m.diffuse_color=(*rgb,1);m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"];b.inputs["Base Color"].default_value=(*rgb,1);b.inputs["Roughness"].default_value=.46 if key=="MatureLeaf" else .56
    if key=="StudyBrass":b.inputs["Metallic"].default_value=.65
    materials[key]=m
def add_mesh(name,verts,faces,materials_,indices=None):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
    for mat in materials_:data.materials.append(materials[mat])
    for i,p in enumerate(data.polygons):p.use_smooth=True;p.material_index=indices[i] if indices else 0
    return o
def vessel(name,nodes,radii,mat,sides=7):
    points=[Vector(n) for n in nodes];verts=[];faces=[]
    for i,p in enumerate(points):
        t=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        a=t.cross(Vector((0,1,0)))
        if a.length_squared<.001:a=t.cross(Vector((1,0,0)))
        a.normalize();b=t.cross(a)
        for k in range(sides):
            angle=2*pi*k/sides;verts.append(p+radii[i]*(a*cos(angle)+b*sin(angle)))
            if i:
                j=(i-1)*sides+k;j2=(i-1)*sides+(k+1)%sides
                faces.append((j,j2,j2+sides,j+sides))
    return add_mesh(name,verts,faces,[mat])
# Match the positions and axial directions used by HarvestShoot/TwoLeafBud in the garden.
stem=[Vector(p) for p in [(0,0,.032),(-.009,.004,.096),(.001,-.001,.157),(.0071,-.0088,.194)]]
vessel("Warm green stem",stem,[.0034,.0033,.00255,.0015],"TeaPetiole",16)
def stem_point(z):
    for a,b in zip(stem,stem[1:]):
        if a.z<=z<=b.z+1e-7:return a.lerp(b,(z-a.z)/(b.z-a.z))
    raise ValueError(z)
# A turned botanical specimen mount locates the cut stalk on the study surface.
# The field's original hero shoot stays attached to its own plant in HistoricalRooms.
def mount(name,profile,slot):
    verts=[];faces=[];segments=56
    for i,(radius,z) in enumerate(profile):
        for j in range(segments):
            a=j*2*pi/segments;verts.append((-.006+radius*cos(a),.003+radius*sin(a),z))
            if i:
                p=(i-1)*segments+j;q=(i-1)*segments+(j+1)%segments
                faces.append((p,q,q+segments,p+segments))
    add_mesh(name,verts,faces,[slot])
mount("Turned specimen foot",[(.001,.0643),(.018,.0643),(.019,.0649),(.019,.066),(.0184,.0668),(.0153,.0675),
     (.0144,.0683),(.0137,.0702),(.0104,.0713),(.0056,.0713)],"EbonizedOak")
mount("Pinned brass collar",[(.0115,.0705),(.0117,.0712),(.0109,.0718),(.0067,.0723),(.0063,.077),
     (.0071,.0773),(.0072,.0782),(.0065,.0789),(.0035,.0789),(.0034,.0721)],"StudyBrass")
for k,(az,z,length,width) in enumerate([(1.18,.146,.091,.022),(4.53,.174,.078,.019),(1.91,.194,.050,.008)]):
    direction=Vector((cos(az),sin(az),0));across=Vector((-sin(az),cos(az),0));up=Vector((0,0,1))
    folded=k==2;node=stem_point(z)
    start=node+direction*(.001 if folded else .0048)+up*(.0016 if folded else .0026)
    vessel("Bud base" if folded else "Leaf petiole",[node,node.lerp(start,.47)+up*.0004,start],
           [.0017,.00145,.00085],"TeaPetiole",12)
    def surface(t,s):
        # Arched newly unfolded leaves, narrow sawteeth toward the distal margin.
        pct=sin(pi*t)**.78
        if t==1:pct=.0001
        edge=1+(.025*cos(t*32*pi+(.55 if s>0 else .15)) if .3<t<.95 else 0)*abs(s)**5
        halfWidth=max(.00016,width*pct)*edge
        centre=start+direction*(length*t)+up*(.042*sin(t*pi*.85)+(.033 if folded else .015)*t)
        centre+=across*(.004*sin(pi*t*1.38)*(1 if k!=1 else -1))
        tilt=.17 if folded else .49 if k==0 else -.38
        return centre+across*s*halfWidth*(.54 if folded else 1)+up*(halfWidth*((abs(s)**1.24)*(.91 if folded else .26)+tilt*s)+.0016*sin(9*t)*s*pct)
    if folded:
        centre=surface(.85,0)
        print("UNITY_FOLDED_MIDRIB_XYZ_METRES",centre.x,centre.z,centre.y)
    verts=[];faces=[];indices=[];rows=89;cols=11
    for layer in range(2):
        for row in range(rows):
            t=row/(rows-1)
            for col in range(cols):
                s=col/(cols-1)*2-1
                p=surface(t,s);p.z-=layer*.00017;verts.append(p)
                if row and col:
                    i=layer*rows*cols+row*cols+col
                    f=(i-cols-1,i-cols,i,i-1)
                    faces.append(f[::-1] if layer==0 else f);indices.append(layer)
    for row in range(rows-1):
        for col in [0,cols-1]:
            i=row*cols+col;side=(i,i+cols,i+cols+rows*cols,i+rows*cols)
            faces.append(side[::-1] if col==0 else side);indices.append(1)
    add_mesh("Folded apical bud" if folded else ["Outer leaf","Tender leaf"][k],verts,faces,
             ["BudLight" if folded else "MatureLeaf","LeafReverse"],indices)
    ts=[i/34 for i in range(35)]
    vessel("Raised midvein", [surface(t,0)+up*.00028 for t in ts],[.00076*(1-t)+.00008 for t in ts],"LeafVein",7)
    if not folded:
        for j in range(1,10):
            for sign in (-1,1):
                startT=.05+j*.077+(sign+1)*.006
                samples=[u/10 for u in range(11)]
                vessel("Fine lateral vein",[surface(startT+.155*u-.025*u*u,sign*(.87*u-.095*u**2))+up*.000165 for u in samples],
                       [.00025*(1-u)+.000040 for u in samples],"LeafVein",5)
    else:
        # Sparse silver bud hairs follow the curvature; hair bases emerge from the outer face.
        for j in range(56):
            t=.11+.78*((j*.61803399)%1);side=((j*.41421)%1)*1.8-.9
            p=surface(t,side)+up*.00019
            tip=p+direction*.0011+across*(side*.00085)+up*.00058
            vessel("Bud hair",[p,p.lerp(tip,.6)+up*.00018,tip],[.000074,.000044,.000008],"BudDown",4)
# Preserve editable leaves, veins and down in .blend. Export a material-batched mesh at a zero origin.
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"Production/Science/TeaBud.blend"),compress=True)
bpy.ops.object.select_all(action="SELECT")
zero=bpy.data.objects.new("TeaBud",bpy.data.meshes.new("TeaBud"));scene.collection.objects.link(zero)
zero.select_set(True);bpy.context.view_layer.objects.active=zero;bpy.ops.object.join()
bpy.ops.export_scene.fbx(filepath=str(OUT/"TeaBud.fbx"),use_selection=True,object_types={"MESH"},axis_forward="-Z",axis_up="Y",
    bake_anim=False,add_leaf_bones=False)
print("BOTANICAL_EXPORT",len(zero.data.vertices),len(zero.data.polygons),OUT/"TeaBud.fbx")

