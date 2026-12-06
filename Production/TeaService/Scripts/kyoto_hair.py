"""A receding, close-cropped salt-and-pepper hairstyle for the reconstructed roadside host."""
import math
from mathutils import Vector
from kyoto_craft import mesh, pathmesh


def cropped_hair(body, tree, rigid, materials):
    n=100
    rings=25
    verts=[]
    faces=[]
    uvs=[]
    def strand(t, q, offset=0):
        back=(1-math.cos(t))*.5
        # High temples keep the profile distinct from a helmet; a soft V at the
        # centre of the forehead and variable nape give the hairline an irregular edge.
        edge=1.638-.113*back+.022*math.exp(-((abs(math.atan2(math.sin(t),math.cos(t)))-.76)/.36)**2)
        edge+=.0025*math.sin(9*t+.6)+.0019*math.cos(17*t)
        z=1.6818-(1.6818-edge)*q
        v=Vector((math.sin(t),-math.cos(t),0))
        hit=tree.ray_cast(Vector((0,-.027,z))+.28*v,-v,.42)[0]
        if hit is None:hit=Vector((0,-.028,z))+.012*v
        crown=(1-q)**2
        return hit+(.0017+.0026*math.sin(math.pi*q)+offset)*v+Vector((0,0,.0045*crown))
    for j in range(rings+1):
        p=.006+.994*j/rings
        for i in range(n):
            theta=math.tau*i/n
            verts.append(strand(theta,p,.0004*math.sin(theta*63+p*11)))
            if j:
                a=(j-1)*n+i;b=(j-1)*n+(i+1)%n
                faces.append((a,a+n,b+n,b))
                uvs.append([(i/n,(j-1)/rings),(i/n,j/rings),((i+1)/n,j/rings),((i+1)/n,(j-1)/rings)])
    pole=len(verts);verts.append((0,-.028,max(v.z for v in verts)+.0013))
    for i in range(n):
        faces.append((pole,i,(i+1)%n));uvs.append([(.5,0),(i/n,.002),((i+1)/n,.002)])
    rigid(mesh('KyotoCroppedHair',verts,faces,[materials['KyotoCrop']],uvs=uvs),'Head')
    # Short grey threads follow the brushed direction, concentrated at the temples.
    for i in range(46):
        theta=i*math.tau/46+.012*math.sin(i*7.2)
        for row in range(2):
            start=.26+row*.31+.11*(1+math.sin(i*10.7+row*.7))
            pts=[strand(theta+.055*math.sin(j/6*math.pi),min(.985,start+j*.032),.00025) for j in range(7)]
            rad=[.00012+.00035*math.sin(math.pi*j/6) for j in range(7)]
            rigid(pathmesh('KyotoTempleSilver',pts,rad,materials['SilverStrand'],segments=4),'Head')

