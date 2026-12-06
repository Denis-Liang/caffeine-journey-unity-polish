"""Pattern finishing for the shoulder yoke, leather shoes, notebook case and woven textile maps."""
import bpy,math
from pathlib import Path
from math import sin,cos,tau,pi
from mathutils import Vector
from kyoto_craft import mesh,pathmesh,box

def woven_maps(work):
    # The prepared image textures are provided by the source tree, also used by Unity materials.
    base=work/'UnityRemake/Assets/Art/Stations/Performers/Textures'
    for mat in list(bpy.data.materials):
        p=base/(mat.name+'.png')
        if not p.exists():continue
        mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF')
        im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(p),check_existing=True);im.image.pack()
        nt.links.new(im.outputs['Color'],bs.inputs['Base Color'])
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.11;bump.inputs['Distance'].default_value=.00025
        nt.links.new(im.outputs['Color'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        bs.inputs['Roughness'].default_value=.51 if 'Hair' in mat.name or 'Chestnut' in mat.name else .8
        if 'Hair' in mat.name or 'Chestnut' in mat.name:bs.inputs['Anisotropic'].default_value=.34

def fitted_shirt(body,rig,shade,attach,reader,keeper,observer):
    # A single continuous panel contains the shoulder caps and upper arms. The body
    # topology keeps the shoulder-to-sleeve contour continuous when the arm rotates.
    verts=[];faces=[];uv=[];ids={};data=body.data
    threshold=.948 if reader or keeper else 1.027
    for p in data.polygons:
        x,y,z=p.center
        if z>1.425 or z<.86 or (abs(x)>.235 and z<threshold):continue
        if z>1.385 and abs(x)<.076 and y<-.084:continue
        # A fitted torso avoids double clothing layers penetrating an outer waistcoat.
        # Keep the shirt beneath an open waistcoat, including the exposed centre strip.
        face=[]; coords=[]
        for vi in p.vertices:
            if vi not in ids:
                v=data.vertices[vi];xx,yy,zz=v.co
                puff=.011+.006*math.exp(-((abs(xx)-.25)/.09)**2)
                if abs(xx)<.16 and zz<1.33:puff=.004
                inflate=(1+.25*sin(zz*64+xx*28))*puff
                pos=v.co+v.normal*inflate
                ids[vi]=len(verts);verts.append(pos)
            face.append(ids[vi]);xx,yy,zz=verts[ids[vi]]
            coords.append(((xx+yy)*2.6,zz*2.6))
        faces.append(tuple(face));uv.append(coords)
    def options():
        out=['Hips','Spine','Chest','Neck','Clavicle.L','Clavicle.R','UpperArm.L','UpperArm.R','Forearm.L','Forearm.R']
        return out
    ob=attach(mesh('YokedShirtAndSleeves',verts,faces,[shade],uvs=uv),options());sm=ob.modifiers.new('Rounded woven shoulder','SUBSURF');sm.levels=1
    sl=ob.modifiers.new('Shirt lining','SOLIDIFY');sl.thickness=.002
    return ob

def shoes(sign,side,leather,thread,metal,attach,barista):
    # Loft an asymmetric shoe last from heel through instep to toe, then run a
    # separate welt and outsole around the edge. The sole presents a flat tread.
    def point(x,y,z):
        ang=sign*.37;return (sign*.209+x*cos(ang)-y*sin(ang),-.011+x*sin(ang)+y*cos(ang),z)
    sections=[(.113,.023,.068),(.105,.040,.091),(.064,.050,.101),(.022,.058,.116),(-.020,.059,.097),(-.061,.061,.070),(-.106,.054,.056),(-.132,.034,.048),(-.138,.010,.037)]
    vv=[];ff=[];uv=[];n=28
    for k,(y,w,h) in enumerate(sections):
        for i in range(n+1):
            t=i*pi/n
            vv.append(point(w*cos(t),y,.016+(h-.016)*sin(t)**.72))
            if i and k:
                a=(k-1)*(n+1)+i-1;ff.append((a,a+1,a+n+2,a+n+1));uv.append([((i-1)/n,(k-1)/8),(i/n,(k-1)/8),(i/n,k/8),((i-1)/n,k/8)])
    for k in (0,len(sections)-1):
        y,w,h=sections[k];mid=len(vv);vv.append(point(0,y,.016))
        for i in range(n):
            a=k*(n+1)+i;b=a+1;ff.append((mid,a,b) if k else (mid,b,a));uv.append([(.5,0),(i/n,.75),((i+1)/n,.75)])
    attach(mesh('StitchedLeatherUpper',vv,ff,[leather],uvs=uv),'Foot.'+side)
    outline=[(w+.002,y) for y,w,h in sections]+[(-w-.002,y) for y,w,h in reversed(sections)]
    sole=[];f=[];n=len(outline)
    for z,sc in [(0,.975),(.006,1),(.013,1),(.017,.975)]:
        sole += [point(x*sc,y*sc,z) for x,y in outline]
    for j in range(3):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;f.append((a,b,b+n,a+n))
    f += [tuple(reversed(range(n))),tuple(range(3*n,4*n))]
    attach(mesh('StackedLeatherSole',sole,f,[leather]),'Foot.'+side)
    seam=[point(x,y,.0172) for x,y in outline];seam.append(seam[0])
    attach(pathmesh('LeatherWelt',seam,[.0016]*len(seam),thread,segments=8),'Foot.'+side)
    if barista:
        for j in range(3):
            y=-.034+j*.013;z=.093+j*.006
            for s in (-1,1):
                attach(pathmesh('ShoeLacing',[point(s*.024,y,z-.004),point(0,y+.008,z+.006),point(-s*.024,y+.010,z+.002)],[.0015,.0017,.0015],leather,segments=6),'Foot.'+side)
    else:
        outline=[(-.020,-.068,.078),(.020,-.068,.078),(.020,-.050,.086),(-.020,-.050,.086),(-.020,-.068,.078)]
        attach(pathmesh('BrassShoeBuckle',[point(*p) for p in outline],[.0021]*5,metal,segments=8),'Foot.'+side)

def satchel(attach,leather,shade,metal):
    ob=box('LeatherNotebookCase',(.17,-.094,.858),(.150,.073,.130),leather,edge=.015)
    bpy.context.view_layer.objects.active=ob
    for md in list(ob.modifiers):bpy.ops.object.modifier_apply(modifier=md.name)
    ob.data.transform(ob.matrix_world);ob.location=(0,0,0);attach(ob,'Hips')
    vv=[(.096,-.133,.909),(.244,-.133,.909),(.239,-.143,.857),(.224,-.143,.843),(.109,-.143,.843),(.101,-.143,.856)]
    flapuv=[((x-.096)/.148,(z-.839)/.072) for x,y,z in vv]
    attach(mesh('CaseFlap',vv,[(0,1,2,3,4,5)],[shade],uvs=[flapuv]),'Hips')
    for x in (.119,.222):
        attach(pathmesh('SaddleStitch',[(x,-.144,.85),(x,-.144,.896)],[.001,.001],metal,segments=8),'Hips')

