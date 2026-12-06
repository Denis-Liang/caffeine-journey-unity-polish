"""Soft lids frame the anatomical eye. The upper lid retains a real blink blend shape."""
import bpy,math
from mathutils import Vector
from kyoto_craft import mesh,pathmesh
def corneal_patch(i,loc,eye,rigid,m):
    from mathutils.bvhtree import BVHTree
    eye_surface=BVHTree.FromPolygons([v.co for v in eye.data.vertices],[tuple(p.vertices) for p in eye.data.polygons])
    for name,radius,lift in [('Iris',.0057,.000065),('Pupil',.00245,.000115)]:
        vv=[];ff=[];n=36;rings=7
        def point(x,z):
            origin=Vector((loc.x+(-.00028 if i==0 else .00028)+x,loc.y-.045,loc.z-.00125+z))
            hit=eye_surface.ray_cast(origin,Vector((0,1,0)),.085)[0]
            if hit is None:raise RuntimeError('Eye pigment leaves the anatomical cornea')
            return hit+Vector((0,-lift,0))
        vv.append(point(0,0))
        for j in range(1,rings+1):
            rad=radius*j/rings
            for k in range(n):
                t=math.tau*k/n;vv.append(point(rad*math.cos(t),rad*math.sin(t)))
            ring=1+(j-1)*n
            for k in range(n):
                b=ring+(k+1)%n;a=ring+k
                ff.append((0,a,b) if j==1 else (a-n,a,b,b-n))
        rigid(mesh(name+str(i),vv,ff,[m[name]]),'Head')

def lids(i,loc,m,rigid):
    rr=.01228;nx=30;ny=6
    def project(x,z,push=0):
        y=-math.sqrt(max(.000001,rr*rr-x*x-z*z))
        return Vector((x,y-push,z))+loc
    for top in (True,False):
        vv=[];blink=[];ff=[];uv=[]
        for j in range(ny+1):
            p=j/ny
            for k in range(nx+1):
                t=-1.+2.*k/nx;a=max(.001,1-t*t)**.68
                x=rr*.955*t;lim=math.sqrt(max(.000001,rr*rr-x*x))*.979
                edge=.0028*a+.00045*t*(1 if i else -1) if top else -.00250*a+.00045*t*(1 if i else -1)
                z=edge*(1-p)+(lim if top else -lim)*p
                v=project(x,z,.00028*math.sin(p*math.pi));vv.append(v)
                closed=(-.0025*a)*(1-p)+lim*p if top else z
                blink.append(project(x,closed,.0004*math.sin(p*math.pi)))
                if j and k:
                    q=(j-1)*(nx+1)+k-1;face=(q,q+1,q+nx+2,q+nx+1)
                    ff.append(face if top else tuple(reversed(face)))
                    coord=[]
                    for n in ff[-1]:
                        xx,yy,zz=vv[n];coord.append(((math.atan2(xx,-(yy+.026))/(math.pi*2)+.5)%1,zz/1.70))
                    uv.append(coord)
        name=('UpperLid' if top else 'LowerLid')+str(i)
        obj=rigid(mesh(name,vv,ff,[m['Skin']],uvs=uv),'Head')
        if top:
            obj.shape_key_add(name='Basis');key=obj.shape_key_add(name='Blink')
            for pt,co in zip(key.data,blink):pt.co=co
            key.value=0.0
        else:
            coords=[];rad=[]
            for k in range(24):
                t=-.88+1.76*k/23;a=(1-t*t)**.68
                coords.append(project(rr*.955*t,-.00250*a+.00045*t*(1 if i else -1),.00015))
                rad.append(.000045+.00016*math.sin(math.pi*k/23))
            rigid(pathmesh('LowerLash'+str(i),coords,rad,m['Hair'],segments=6),'Head')

def key_blink(last):
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith('UpperLid') or obj.type!='MESH' or not obj.data.shape_keys:continue
        key=obj.data.shape_keys.key_blocks.get('Blink')
        for f,val in ((1,0),(16,0),(18,.99),(21,0),(last-17,0),(last-15,.99),(last-12,0),(last,0)):
            key.value=val;key.keyframe_insert('value',frame=f)

