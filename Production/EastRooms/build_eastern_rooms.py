"""Regenerate just Jiangnan, the tea inn and the Huishan study from native Blender sources.
The original story/prop transforms are imported from model_stations unchanged.
"""
from pathlib import Path
import json
import math
import random
import sys
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/"Production/HistoricalRooms")]
import model_stations as stations
import east_scenes as east
from east_geometry import Builder
from eastern_returns_03 import add as build_return
OUTPUT=ROOT/"UnityRemake/Assets/Art/Stations"
ROOMS={"garden":(stations.garden,east.garden,1597),"teaRoom":(stations.tea_room,east.tea_room,1601),"salon":(stations.salon,east.salon,1518)}

def materials():
    mats=stations.game_mat()
    for name in ["EastTimber","EastReed","EastWall","EastClay","EastStone","EastRoof","EastMoss","EastBark","EastLinen","EastTeaSprigs","EastPineSprays"]:
        mat=stations.material(name,(.48,.42,.32),.77,0)
        tree=mat.node_tree
        principled=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
        image=bpy.data.images.load(str(OUTPUT/"Surfaces"/(name+".png")),check_existing=True)
        tex=tree.nodes.new("ShaderNodeTexImage");tex.image=image;tex.extension="REPEAT"
        tree.links.new(tex.outputs["Color"],principled.inputs["Base Color"])
        if name.endswith(("Sprigs","Sprays")):
            tree.links.new(tex.outputs["Alpha"],principled.inputs["Alpha"])
            mat.diffuse_color=(.24,.37,.18,1)
        else:
            np=OUTPUT/"Surfaces"/(name+"_n.png")
            normal=bpy.data.images.load(str(np),check_existing=True);normal.colorspace_settings.name="Non-Color"
            nt=tree.nodes.new("ShaderNodeTexImage");nt.image=normal
            no=tree.nodes.new("ShaderNodeNormalMap");no.inputs["Strength"].default_value=.28
            tree.links.new(nt.outputs["Color"],no.inputs["Color"]);tree.links.new(no.outputs["Normal"],principled.inputs["Normal"])
        mats[name]=mat
    mats["StreamWater"]=stations.material("StreamWater",(.135,.245,.218),.19,.14)
    mats["InfusedTea"]=stations.material("InfusedTea",(.40,.204,.047),.18,0)
    return mats

def roasting_leaves():
    rng=random.Random(1597)
    def handful(name,owner,count,spread,wok):
        verts=[];faces=[];kinds=[];uv=[]
        for j in range(count):
            a=rng.uniform(0,math.tau);r=spread*math.sqrt(rng.random());heading=rng.uniform(0,math.tau)
            pos=Vector((r*math.cos(a),r*math.sin(a),0))
            d=Vector((math.cos(heading),math.sin(heading),0));side=Vector((-d.y,d.x,0))
            length=rng.uniform(.026,.049);width=rng.uniform(.0027,.0059);first=len(verts);kind=rng.randrange(4)
            for k in range(9):
                u=k/8;mid=pos+d*(u-.5)*length+side*(.0029*math.sin(u*math.pi*1.4))
                radius=math.hypot(mid.x,mid.y);z=.022+.119*(radius/.228)**2 if wok else .008
                mid.z=z+.0039+.0047*math.sin(u*math.pi*1.45)+rng.uniform(0,.0009)
                w=width*max(.04,math.sin(u*math.pi)**.78)
                verts.extend([mid-w*side,mid+Vector((0,0,.0024)),mid+w*side])
                if k:
                    m=first+k*3
                    for f in ((m-3,m,m+1,m-2),(m-2,m+1,m+2,m-1)):
                        faces.extend((f,tuple(reversed(f))));kinds.extend((kind,kind))
                        uv.extend(([(0,0),(1,0),(1,1),(0,1)],[(0,1),(1,1),(1,0),(0,0)]))
        return stations.mesh(name,verts,faces,[stations.m[n] for n in ("TeaLeaf","Tip","RoastAmber","TeaLeaf")],owner,index=kinds,uvs=uv)
    pan=bpy.data.objects["RoastPan"];group=stations.A("WokTea",(0,0,0),pan)
    handful("Tea twisting against the iron",group,94,.178,True)
    cooled=stations.A("TrayTea",(.69,-.18,.799));handful("Thin tea cooling on paper",cooled,76,.164,False)
    sample=stations.A("DryLeafSample",(0,0,0));handful("Olive leaves turned between fingers",sample,3,.007,False)

def build(name):
    make_props,make_arch,seed=ROOMS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
    stations.m=materials()
    old_shell,old_table=stations.room_shell,stations.table
    stations.room_shell=lambda room:None
    if name=="garden": stations.table=lambda *args:None
    try:make_props()
    finally:stations.room_shell=old_shell;stations.table=old_table
    if name=="garden":
        for obj in list(bpy.context.scene.objects):
            if obj.name.startswith("Tea plot and crossing bank") or obj.name.startswith("New shoots") and not obj.parent:
                bpy.data.objects.remove(obj,do_unlink=True)
        roasting_leaves()
    if name=="salon":
        pen=bpy.data.objects["WorkingBrush"]
        shaft=bpy.data.objects["Bamboo brush shaft"];shaft.data.materials[0]=stations.m["EastReed"]
        stations.wire("Extended writing brush with bone end",[(0,0,.201),(0,0,.264),(0,0,.267)],[.0052,.0048,.0031],"EastReed",pen,14)
        for zz in (.040,.045,.051,.244,.251):stations.ring("Brush binding",.0056,zz,.0013,"Charcoal",pen)
    if name=="teaRoom":
        pot=bpy.data.objects["TeaKettle"]
        lid=stations.A("TeaKettleLid",(0,0,.212),pot)
        for n in ("Domed lid","Turned finial"):
            part=bpy.data.objects[n];local=part.matrix_basis.copy();part.parent=lid
            part.matrix_basis=Matrix.Translation((0,0,-.212))@local
            if n=="Domed lid":part.data.flip_normals()
        stations.A("TeaKettleLidKnob",(0,0,.053),lid)
        stations.A("TeaKettleMouth",(0,0,.20),pot)
        stations.A("TeaKettleLidRest",(.11,.20,.854))
        for name0 in ("InfusionA","InfusionB","TeaKettle"):
            owner=bpy.data.objects[name0];isPot=name0=="TeaKettle"
            floor=.03 if isPot else .014;rim=.204 if isPot else .067
            radius=.057 if isPot else .048
            stations.A(name0+"FluidFoot",(0,0,floor),owner);stations.A(name0+"FluidTop",(0,0,rim),owner)
            stations.A(name0+"FluidR",(radius,0,rim),owner);stations.A(name0+"FluidF",(0,radius,rim),owner)
        cup=bpy.data.objects["InfusionA"]
        cup.scale=(1.52,1.45,1.24)
        bpy.data.objects.remove(bpy.data.objects["InfusionA glazed shell"],do_unlink=True)
        # A broad receiving/pouring bowl has a formed lip opposite its foot. The three contour beads
        # have physical thickness and allow the silhouette to be read through contact with both hands.
        profile=[(.002,0),(.027,0),(.030,.003),(.030,.009),(.032,.011),(.044,.032),(.052,.055),(.054,.065),(.054,.070),(.050,.071),(.047,.065),(.044,.048),(.037,.032),(.021,.013),(.002,.012)]
        vv=[];ff=[];uv=[];N=72
        for j,(r,h) in enumerate(profile):
            for i in range(N):
                a=math.tau*i/N;w=max(0,math.cos(a-math.pi))**24*max(0,(h-.039)/.032)
                vv.append((r*math.cos(a)-.018*w,r*math.sin(a),h+.003*w))
        for j in range(len(profile)-1):
            for i in range(N):
                k=j*N+i;l=j*N+(i+1)%N
                ff.append((k,l,l+N,k+N));uv.append([(i/N,j/14),((i+1)/N,j/14),((i+1)/N,(j+1)/14),(i/N,(j+1)/14)])
        stations.mesh("InfusionA formed pouring bowl",vv,ff,[stations.m["Celadon"]],cup,uvs=uv)
        for h,r in ((.012,.032),(.019,.035),(.038,.046)):stations.ring("Thrown belly rib",r,h,.0015,"Celadon",cup)
        stations.A("ReturningBowlLip",(-.070,0,.071),cup)
        stations.A("ReturningBowlGripA",(-.029,-.034,.043),cup)
        stations.A("ReturningBowlGripB",(.030,.017,.022),cup)
        stations.A("ReturningBowlAimA",(-.036,-.022,.056),cup)
        stations.A("ReturningBowlAimB",(.019,.012,.046),cup)
        inf=stations.A("OpenedLeaves",(0,0,.155),pot)
        for j in range(7):
            a=__import__("math").tau*j/7;cs=__import__("math").cos(a);sn=__import__("math").sin(a)
            v=[(.012*cs,.012*sn,.001),(.034*cs-.006*sn,.034*sn+.006*cs,.004),(.052*cs,.052*sn,.008),(.034*cs+.006*sn,.034*sn-.006*cs,.003)]
            stations.mesh("Whole infused tea blade",v,[(0,1,2,3),(3,2,1,0)],[stations.m["TeaLeaf"]],inf)
        stations.A("TeaKettleHandleGrip",(-.141,0,.118),pot)
        stations.A("TeaKettleSupportGrip",(.014,.085,.086),pot)
        stations.A("TeaKettleHandleAim",(-.141,.02,.093),pot)
        stations.A("TeaKettleSupportAim",(.040,.066,.116),pot)
        # A folded heat cloth is part of the moving object and cushions the supporting hand.
        for j in range(4):
            p=[(-.058,.070+j*.001,.073+j*.004),(-.031,.087+j*.001,.072+j*.004),(.007,.092+j*.001,.077+j*.004),(.047,.081+j*.001,.079+j*.004)]
            stations.wire("Hem of folded lifting cloth",p,.006,"EastLinen",pot,8)
        verts=[];faces=[]
        for j in range(9):
            for i in range(11):
                x=-.057+i*.011;z=.068+j*.008
                y=(.094**2-min(.085,abs(x))**2)**.5+.003*__import__("math").sin(j*.75+i*.5)
                verts.append((x,y,z))
                if i and j:
                    k=j*11+i;faces.append((k-12,k-1,k,k-11))
        cloth=stations.mesh("Linen heat cloth",verts,faces,[stations.m["EastLinen"]],pot,uvs=[[(verts[k][0]*8,verts[k][2]*8) for k in f] for f in faces])
        solid=cloth.modifiers.new("Fold depth","SOLIDIFY");solid.thickness=.003
    b=Builder(stations.m,seed);make_arch(b);build_return(b,name);b.finalize()
    for n,v in [("StationCentre",(0,0,0)),("StationFar",(0,1,0)),("StationWest",(-1,0,0))]:stations.A(n,v)
    for image in bpy.data.images:
        if image.filepath and not image.packed_file:image.pack()
    model=ROOT/"Production/HistoricalRooms"/(name+".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(model),compress=True)
    static=[o for o in bpy.context.scene.objects if o.type=="MESH" and not o.parent and not o.name.startswith("East ") and o.name not in ("ScorchedPinch","DryLeafJar","Inkstone")]
    if static:
        bpy.ops.object.select_all(action="DESELECT")
        for o in static:o.select_set(True)
        bpy.context.view_layer.objects.active=static[0];bpy.ops.object.join();bpy.context.object.name="RoomArchitecture"
    target=OUTPUT/(name+".fbx")
    bpy.ops.export_scene.fbx(filepath=str(target),object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",bake_anim=False,add_leaf_bones=False,path_mode="STRIP")
    print("EAST_EXPORT",name,target.stat().st_size,flush=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else list(ROOMS)
    for room in args:build(room)

