"""Closely fitted costume studies for the reconstructed Jiangnan tea inn and Huishan desk."""
from pathlib import Path
import bpy,math,sys
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from make_kyoto_guests import mesh,reed,dye
out=R/'UnityRemake/Assets/Art/Stations/WorkshopCast';out.mkdir(parents=True,exist_ok=True)
def rings(name,levels,mat,rig,bone,n=54):
    v=[];f=[]
    for j,(cx,cy,z,rx,ry) in enumerate(levels):
        for i in range(n):
            a=math.tau*i/n
            v.append((cx+rx*math.cos(a),cy+ry*math.sin(a),z+.001*math.sin(3*a)))
            if j:
                k=(j-1)*n+i;l=(j-1)*n+(i+1)%n;f.append((k,l,l+n,k+n))
    o=mesh(name,v,f,mat,rig,bone)
    for face in o.data.polygons:face.use_smooth=True
    return o
def outfit(role):
    bpy.ops.wm.open_mainfile(filepath=str(R/'Production/Characters/KyotoHost.blend'))
    bpy.context.preferences.filepaths.save_version=0
    artist=role=='HuishanCompanion'
    rig=bpy.data.objects['HostRig'];rig.location=(0,0,0);rig.name=role+'Rig'
    silk=dye('CeladonSilk' if artist else 'MulberryLinen',(.22,.297,.258) if artist else (.31,.175,.125))
    dark=dye('InkSilk' if artist else 'CharcoalHemp',(.072,.085,.09) if artist else (.13,.106,.079))
    pale=dye('CreamSilk' if artist else 'ApricotWeft',(.73,.65,.48) if artist else (.49,.34,.19))
    hair=dye('CombedInkHair',(.060,.047,.038),.49)
    for ob in list(rig.children_recursive):
        if ob.type!='MESH':continue
        if any(word in ob.name for word in ('Tonsured','BrowBand')):
            bpy.data.objects.remove(ob,do_unlink=True);continue
        if 'Robe' in ob.name:
            ob.name="Lined scholar gown" if artist else "Innkeeper's double cloth coat"
            for v in ob.data.vertices:
                x,y,z=v.co
                fold=max(0.,1-z/1.03)
                v.co.x*=1+(.14 if artist else -.024)*fold
                v.co.y*=1+.105*fold
        if 'Sleeve' in ob.name:
            for v in ob.data.vertices:
                x,y,z=v.co
                t=max(0,min(1,(abs(x)-.165)/.19));v.co.y*=1+.19*t if artist else 1-.05*t
                v.co.z-=.035*t if artist else -.008*t
        for slot in ob.material_slots:
            key=slot.material.name.lower() if slot.material else ''
            if 'indigo' in key:slot.material=silk
            elif 'parchment' in key:slot.material=pale
            elif 'cord' in key:slot.material=dark
        if ob.name=='HostSkin':
            for v in ob.data.vertices:
                x,y,z=v.co
                if y<-.08 and 1.43<z<1.59:
                    k=math.exp(-((z-1.501)/.033)**2)
                    v.co.x*=1+(.079 if not artist else -.039)*k
    from workshop_faces import portrait
    from tailored_workwear import make_workwear
    body=bpy.data.objects['HostSkin'];portrait(R,role,rig,body);make_workwear(R,role,rig,body)
    # Hair is gathered above the nape, with a separate soft cap and cloth binding.
    rings('Gathered hair',[(0,-.037,1.578,.078,.090),(0,-.044,1.627,.086,.095),(0,-.038,1.687,.061,.066),(0,-.033,1.70,.005,.007)],hair,rig,'Head')
    levels=[(0,-.038,1.614,.091,.103),(0,-.041,1.629,.093,.105),(0,-.029,1.679,.087,.100),(.006,-.013,1.711,.080,.077),(.016,-.011,1.729,.046,.051),(.021,-.014,1.729,.003,.004)]
    if not artist:levels=[(x,y,z-.006,max(.002,rx*.98),max(.002,ry*.98)) for x,y,z,rx,ry in levels]
    rings('Folded scholar cap' if artist else 'Cloth cap',levels,dark,rig,'Head')
    for j in range(3):
        ring=[(.091*math.cos(i*math.tau/49),-.038+.103*math.sin(i*math.tau/49),1.617+j*.004+.003*math.cos(2*i*math.tau/49)) for i in range(50)]
        reed('Woven headband seam',ring,.0017,silk if artist else pale,rig,'Head')
    if artist:
        for s in (-1,1):
            q=[(s*.057,.033,1.625),(s*.085,.053,1.605),(s*.084,.082,1.548),(s*.073,.072,1.485)]
            reed('Folded cap tie',q,.0089,dark,rig,'Head')
    # Narrow silk binding along an asymmetric crossed collar. The exposed inner layer is linen.
    for s in (-1,1):
        pts=[(s*.056,-.042,1.424),(s*.084,-.086,1.379),(s*.070,-.139,1.307),(s*.01,-.168,1.227),(-s*.074,-.151,1.131)]
        reed('Inner collar fold',pts,.0094,pale,rig,'Chest')
        if artist:reed('Stitched collar line',[(x+.005,y-.001,z) for x,y,z in pts],.00125,dark,rig,'Chest')
    # A hanging cloth tally or brush sheath gives each attendant a different working silhouette.
    if artist:
        for j in range(2):
            reed('Bamboo brush case',[(.165,-.061+j*.014,.974),(.164,-.069+j*.014,1.070),(.152,-.082+j*.014,1.170)],.0066,pale,rig,'Spine')
    else:
        v=[];f=[]
        for j in range(10):
            t=j/9
            for i in range(17):
                u=i/16
                v.append(((u-.5)*(.324+.043*t),-.16+.042*(2*u-1)**2-.018*math.sin(math.pi*t)-.007*math.cos(u*math.tau*5),1.02-.46*t))
                if i and j:k=j*17+i;f.append((k-18,k-17,k,k-1))
        cloth=mesh('Tied work apron',v,f,pale,rig,'Hips')
        for face in cloth.data.polygons:face.use_smooth=True
    if not artist:
        from merchant_fit import fit_merchant
        fit_merchant(R,rig,bpy.data.objects['HostSkin'])
    from workshop_headwear import finish_head
    finish_head(R,role,rig)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(R/f'Production/Characters/Stations/{role}.blend'),compress=True)
    from actor_export import export_actor as export_for_unity
    export_for_unity(out/(role+'.fbx'),False)
    print('EAST_CAST',role,len(rig.children_recursive),len(rig.data.bones))
roles=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['HuishanCompanion','TeaInnMerchant']
for name in roles:
    if name not in ('HuishanCompanion','TeaInnMerchant'):raise ValueError(name)
    outfit(name)

