"""Seam, cut and contact detail for the period coffeehouse, Jiangnan workshop and modern counters."""
import math,bpy,bmesh
from mathutils import Vector
from kyoto_craft import mesh,pathmesh
from workshop_faces import mapped_material,rigid,detail_maps
from workshop_hands import finish_hands

def finish(work,role,rig,body):
    london=role.startswith('London');garden=role in ('AHePick','TeaMakerRoast');guest=role=='SeattleGuest'
    palette={
        'LondonKeeperPour':('KeeperSerge','UnbleachedLinen'),
        'LondonReaderPost':('ReaderStormWool','BookGoldBraid'),
        'LondonCompanion':('ReaderMadderWool','BookGoldBraid'),
        'MilanBaristaLock':('MilanDrill','MilanHerringbone'),
        'SeattleBarista':('FirDenim','CafeChambray'),
        'SeattleGuest':('SeattlePurl','SeattleWale'),
        'AHePick':('AHemp','AHeBias'),
        'TeaMakerRoast':('RoastRamie','RoastBinding'),
    }
    prefix,contrast=palette[role];base=mapped_material(prefix,work,.82);trim=mapped_material(contrast,work,.79)
    old={ 'LondonKeeperPour':{'CoffeeKeeperTwill':base,'UnbleachedLinen':trim},
          'LondonReaderPost':{'ReaderBlueWool':base,'CoffeehouseBrocade':trim},
          'LondonCompanion':{'CompanionRusset':base,'CoffeehouseBrocade':trim},
          'MilanBaristaLock':{'CanvasApron':base,'CounterShirt':trim},
          'SeattleBarista':{'FirCanvas':base,'SeattleChambray':trim},
          'SeattleGuest':{'CityCardigan':base,'CityJersey':trim},
          'AHePick':{'DyersResidue':base,'TeaWorkApron':trim},
          'TeaMakerRoast':{'PondFlax':base,'TeaWorkApronDark':trim} }[role]
    finish_hands(work,rig,body)
    from workshop_headwear import finish_head
    finish_head(work,role,rig)
    for ob in list(rig.children):
        if ob.type!='MESH':continue
        for sl in ob.material_slots:
            if sl.material and sl.material.name in old:sl.material=old[sl.material.name]
        if ob.name.startswith('TurnedCuff') and london:bpy.data.objects.remove(ob,do_unlink=True);continue
        if not ob.name.startswith(('YokedShirtAndSleeves','SplitTailJustaucorps','CanvasApronPanel','PressCreasedTrouser','KneeBreeches','WoolStocking','CrossCollarWorkJacket','FittedWaistcoat','FieldJacket')):continue
        if london and ob.name.startswith(('SplitTailJustaucorps','FittedWaistcoat')):
            layer=next((md for md in ob.modifiers if md.type=='SOLIDIFY'),None) or ob.modifiers.new('Turned coat edge','SOLIDIFY')
            layer.thickness=.0055 if ob.name.startswith('SplitTailJustaucorps') else .0032;layer.offset=-.5
        bm=bmesh.new();bm.from_mesh(ob.data)
        bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=1,use_grid_fill=True);bm.to_mesh(ob.data);bm.free();ob.data.update()
        for v in ob.data.vertices:
            x,y,z=v.co.copy();side=1 if x>=0 else -1;ax=abs(x)
            if ob.name.startswith('YokedShirtAndSleeves') and ax>.16:
                angle=math.atan2(y+.017,ax-(.267+(1.15-z)*.20))
                bend=.0069*math.exp(-((z-1.113-.020*math.cos(angle))/.022)**2)-.0035*math.exp(-((z-1.053+.018*math.cos(angle+.46))/.019)**2)
                factor=(min(1,max(0,(ax-.15)/.09))*(.92 if garden or london else .58))
                v.co+=v.normal*bend*factor
            if ob.name.startswith(('PressCreasedTrouser','KneeBreeches','WoolStocking')):
                # Align each trouser opening with the bound ankle and the measured shoe last.
                t=min(1,max(0,(.49-z)/.39));v.co.x+=side*.038*t;v.co.y+=.019*t
                if .11<z<.55:
                    fold=.0026*math.exp(-((z-.44-.012*math.cos(18*x))/.035)**2)*math.cos(20*y)+.0021*math.exp(-((z-.18+.010*math.cos(16*y))/.019)**2)
                    v.co+=v.normal*fold
            if ob.name.startswith(('SplitTailJustaucorps','FieldJacket','CanvasApronPanel','CrossCollarWorkJacket','FittedWaistcoat')):
                ang=math.atan2(x,-y-.015)
                # Tension descends diagonally from the apron tape or the cut coat opening;
                # sculpted ridges end at the side seam, with compressed cloth at the waist.
                if ob.name.startswith('Canvas'):
                    v.co.y-=.009*math.sin(13*ang+4*z+.7*math.sin(4*ang))*min(1,max(0,(.98-z)/.35))
                    v.co.y-=.004*math.exp(-((z-.938-.032*abs(x)/.17)/.032)**2)
                else:
                    factor=min(1,max(0,(1.09-z)/.28))
                    v.co+=v.normal*(.007*factor*math.cos(14*ang+4*z)+.004*math.exp(-((z-1.16-x*.44)/.04)**2))
        ob.data.update()
    if not london:
        from mathutils.bvhtree import BVHTree
        for ob in list(rig.children):
            if ob.name.startswith(('ShirtStand','SpreadCollar','FoldedServiceScarf')):bpy.data.objects.remove(ob,do_unlink=True)
        portrait=bpy.data.objects['WorkshopPortrait'];shell=bpy.data.objects['YokedShirtAndSleeves']
        necktree=BVHTree.FromPolygons([v.co for v in portrait.data.vertices],[tuple(p.vertices) for p in portrait.data.polygons])
        chesttree=BVHTree.FromPolygons([v.co for v in shell.data.vertices],[tuple(p.vertices) for p in shell.data.polygons])
        v=[];f=[];uv=[];n=82;rows=7
        for j in range(rows):
            t=j/(rows-1)
            for k in range(n):
                a=math.tau*k/n;axis=Vector((math.sin(a),-math.cos(a),0))
                top=1.439-.025*max(0,math.cos(a))**2
                z=1.383+(top-1.383)*t;mid=Vector((0,-.039,z))
                hit=necktree.ray_cast(mid+axis*.22,-axis,.31)[0]
                if hit is None:hit=mid+axis*.066
                cut=hit+axis*(.0034+.022*(1-t)**2);v.append(cut)
                if j:
                    ix=(j-1)*n+k;b=(j-1)*n+(k+1)%n;f.append((ix,b,b+n,ix+n));uv.append([(k/n,(j-1)/(rows-1)),((k+1)/n,(j-1)/(rows-1)),((k+1)/n,t),(k/n,t)])
        cloth=trim if not garden else base
        ob=rigid(mesh('Sewn collar stand',v,f,[cloth],uvs=uv),rig,'Chest');md=ob.modifiers.new('Turned collar seam','SOLIDIFY');md.thickness=.002
        for sign in (-1,1):
            v=[];f=[];uv=[]
            for j in range(19):
                t=j/18;wx=(.018+.028*math.sin(math.pi*t)**.75)*(1-.64*t)
                if garden:wx*=.62
                cx=sign*(.055+.027*math.sin(t*math.pi)-(.019 if not garden else .051)*t)
                z=1.411-(.073 if not garden else .096)*t
                for k in range(7):
                    q=k/6;x=cx+(q-.5)*wx
                    p=chesttree.ray_cast(Vector((x,-.31,z)),Vector((0,1,0)),.42)[0]
                    if p is None or p.y>-.057:p=Vector((x,-.100-.041*t,z))
                    v.append(p+Vector((0,-.0036-.002*math.sin(q*math.pi),0)))
                    if j and k:
                        ix=(j-1)*7+k-1;f.append((ix,ix+7,ix+8,ix+1));uv.append([((k-1)/6,(j-1)/18),((k-1)/6,t),(q,t),(q,(j-1)/18)])
            ob=rigid(mesh('Folded collar point',v,f,[cloth],uvs=uv),rig,'Chest');md=ob.modifiers.new('Cloth point thickness','SOLIDIFY');md.thickness=.0018
    # A period reader's cuff really turns back over the sleeve, with three fabric-covered
    # buttons pressing into the fold. A washed workman's cuff is narrower and untrimmed.
    if london:
        for side in ('L','R'):
            bone=rig.data.bones['Forearm.'+side];w=bone.tail_local.copy();up=(bone.head_local-w).normalized()
            through=Vector((0,1,0));cross=up.cross(through).normalized();normal=cross.cross(up).normalized()
            rows=[(.045,.048),(.051,.052),(.069,.052),(.073,.065),(.084,.068),(.126,.069),(.134,.071)] if role!='LondonKeeperPour' else [(.048,.041),(.053,.052),(.067,.053),(.087,.052),(.092,.050)]
            v=[];f=[];uv=[];n=52
            for j,(z,rad) in enumerate(rows):
                for k in range(n):
                    a=k*math.tau/n;r=rad*(1+.04*math.cos(4*a+.5*j));v.append(w+up*(z+.002*math.cos(3*a))+r*(cross*math.cos(a)+normal*math.sin(a)))
                    if j:
                        i=(j-1)*n+k;b=(j-1)*n+(k+1)%n;f.append((i,b,b+n,i+n));uv.append([(k/n,0),((k+1)/n,0),((k+1)/n,1),(k/n,1)])
            cuff=rigid(mesh('Turnback cuff '+side,v,f,[base if role!='LondonKeeperPour' else trim],uvs=uv),rig,'Forearm.'+side)
            sol=cuff.modifiers.new('Turned wool lining','SOLIDIFY');sol.thickness=.003
            for z in ([.090,.107,.123] if role!='LondonKeeperPour' else [.079]):
                mid=w+up*z+cross*(.069 if role!='LondonKeeperPour' else .053)
                ring=[mid+.0043*(up*math.sin(i*math.tau/18)+normal*math.cos(i*math.tau/18)) for i in range(19)]
                rigid(pathmesh('Cuff button welt',ring,[.0014]*len(ring),trim,segments=7),rig,'Forearm.'+side)
    if garden or role in ('MilanBaristaLock','SeattleBarista'):
        side=-1 if role in ('AHePick','MilanBaristaLock') else 1
        mid=Vector((side*.132,-.107,.94));cloth=mapped_material('AHeBias' if garden else 'CounterTowel',work,.85)
        v=[];f=[];uv=[];n=13;step=22
        for j in range(step):
            t=j/(step-1)
            for k in range(n):
                u=k/(n-1);width=(.093 if garden else .085)*(1+.17*t)
                v.append(mid+Vector(((u-.5)*width+side*.014*math.sin(2*t),-.034*(1-(u-.5)**2)+.009*math.cos(u*math.tau*2.5+t*2),-.205*t+.006*math.sin(5*u+t)*t)))
                if k and j:
                    i=(j-1)*n+k-1;f.append((i,i+1,i+n+1,i+n));uv.append([((k-1)/(n-1),(j-1)/(step-1)),(u,(j-1)/(step-1)),(u,t),((k-1)/(n-1),t)])
        towel=rigid(mesh('Tucked embroidered working cloth',v,f,[cloth],uvs=uv),rig,'Hips')
        thick=towel.modifiers.new('Turned terry edge','SOLIDIFY');thick.thickness=.0023
    if role=='SeattleGuest':
        # Wale ribs form a deep, distinguishable soft cardigan placket around her layers.
        for sign in (-1,1):
            pts=[(sign*(.046+.012*math.sin(j/22*math.pi)),-.171+.029*math.cos(j/22*math.pi*2),.845+j*.020) for j in range(23)]
            rigid(pathmesh('Cardigan bound opening',pts,[.0055]*len(pts),trim,segments=8,ratio=.6),rig,'Chest')

