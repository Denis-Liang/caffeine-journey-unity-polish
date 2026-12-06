"""Blender 5.2. Porcelain saucer, lidded travelware and reusable counter pitchers for the Seattle interaction."""
from pathlib import Path
from math import pi, sin, cos, exp
import bpy, sys
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Production/TeaService/Scripts'))
from kyoto_craft import empty, radial, pathmesh, mesh, material, box
from export_vessels import export_fbx
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
clay = material('CafeIvory', (.80,.77,.65), .19)
green = material('CafeDoubleStripe', (.085,.18,.14), .28)
black = material('LidCharcoal', (.075,.079,.078), .44)
coffee = material('EspressoSurface', (.086,.034,.013), .19)
crema = material('AmberCrema', (.49,.265,.101), .29)
milk = material('SteamedMilk', (.86,.80,.65), .32)
alloy = material('BrushedMilkJug', (.45,.49,.48), .29, .81)
def revolve(name, profile, mat, parent):
    return radial(name, profile, [mat], parent, width=80)
def tube(name, points, r, mat, parent):
    return pathmesh(name, points, [r]*len(points), mat, parent, 9)
saucer = empty('SaucerSocket')
profile = [(.001,.005),(.034,.005),(.037,.001),(.042,.001),(.044,.005),(.069,.008),(.091,.014),(.096,.017),(.0965,.019),(.094,.021),(.090,.020),(.069,.014),(.045,.010),(.038,.008),(.001,.008)]
revolve('Rolled porcelain saucer',profile,clay,saucer)
for radius,height in [(.085,.0189),(.082,.0179)]:
    tube('Concentric green transfer',[(radius*cos(i*pi/48),radius*sin(i*pi/48),height) for i in range(97)],.00055,green,saucer)
lid = empty('LidSocket')
profile=[(.044,0),(.046,-.002),(.048,-.002),(.050,.002),(.049,.007),(.045,.009),(.042,.011),(.041,.020),(.037,.022),(.001,.021),(.001,.019),(.037,.019),(.040,.017),(.040,.009),(.044,.004),(.044,0)]
revolve('Snap bead and raised lip',profile,black,lid)
tube('Drinking aperture',[(.028+.006*cos(i*pi/24),.0028*sin(i*pi/24),.0218) for i in range(49)],.00076,green,lid)
for key,base,accent in [('BlackCoffee',coffee,crema),('LatteFoam',crema,milk)]:
    hold=empty(key)
    revolve(key+' meniscus',[(.0001,0),(.0505,.0002),(.054,.0011),(.0545,.0015)],base,hold)
    for j in range(7 if key=='LatteFoam' else 3):
        rad=.003+.0044*j
        pts=[]
        for i in range(65):
            t=i/64*2*pi; pts.append((rad*cos(t)*1.14,rad*sin(t)*.75+.0028*sin(t*2),.0017+.0002*cos(t)))
        tube(key+' marbling',pts,.0011 if key=='LatteFoam' else .00065,accent,hold)
for j,key in enumerate(('CoffeeMeasure','MilkMeasure')):
    jug=empty(key)
    # One asymmetric folded lip continues each tapered, thin-walled vessel.
    verts=[]; faces=[]; steps=64
    for rad,h in [(.001,.001),(.035,.001),(.038,.006),(.038,.02),(.045,.079),(.048,.108),(.046,.109),(.043,.078),(.035,.008),(.001,.007)]:
        for i in range(steps):
            a=2*pi*i/steps
            lip=exp(-((min(a,2*pi-a))/.24)**2)*max(0,(h-.066)/.043)
            verts.append((cos(a)*(rad+.017*lip),sin(a)*rad,h+.012*lip))
    for k in range(len(verts)//steps-1):
        for i in range(steps):
            a=k*steps+i;b=k*steps+(i+1)%steps;faces.append((a,b,b+steps,a+steps))
    mesh(key+' tapered wall',verts,faces,[alloy if j else clay],jug)
    tube(key+' rolled handle',[(-.037,0,.088),(-.054,0,.089),(-.064,0,.077),(-.066,0,.049),(-.057,0,.034),(-.038,0,.033)],.0048,alloy if j else clay,jug)
    empty(key+'Lip',(.064,0,.121),jug);empty(key+'Grip',(-.061,0,.064),jug)
wood=material('SeattleAsh',(.46,.329,.192),.51)
paper=material('NotebookWarmPaper',(.74,.72,.62),.85)
ink=material('NotebookPencil',(.24,.27,.255),.78)
graphite=material('CounterGraphite',(.106,.119,.111),.53,.49)
def chair(name,xy,yaw):
    parent=empty(name,(*xy,0));parent.rotation_euler.z=yaw
    seat=box('Steam-bent ash seat',(0,0,.435),(.39,.37,.029),wood,parent,.024)
    for x in (-.166,.166):
        tube('Leg and back standard',[(x,-.158,.012),(x,-.140,.39),(x,-.145,.41),(x,.112,.415),(x,.165,.431),(x,.195,.744)],.012,graphite,parent)
        tube('Continuous back leg',[(x,.18,.009),(x,.134,.392),(x,.117,.411)],.012,graphite,parent)
    box('Curved ply backrest',(0,.183,.678),(.399,.029,.154),wood,parent,.015)
    tube('Rear stretcher',[(-.164,.15,.201),(.164,.15,.201)],.009,graphite,parent)
    return parent
table=empty('SeattleRoundTable',(2,2,0))
revolve('Round ash meeting tabletop',[(.001,.694),(.444,.694),(.458,.703),(.459,.714),(.452,.72),(.001,.72)],wood,table)
revolve('Cast pedestal',[(.001,.015),(.287,.015),(.289,.026),(.255,.044),(.053,.075),(.043,.097),(.045,.654),(.089,.675),(.123,.692),(.001,.692)],graphite,table)
chair('FriendChair',(2.06,2.53),0)
chair('VisitorChair',(2.0,1.49),pi)
chair('WorkChair',(-2.20,1.01),pi)
book=empty('ReadingNotebook',(-2.42,1.57,.744))
for side in (-1,1):
    part=box('Cream reading page',(side*.079,0,.004),(.154,.211,.007),paper,book,.002)
    part.rotation_euler.y=side*.032
    for k in range(14):
        sx=side*.077;yy=.087-k*.012
        tube('Pencilled notebook line',[(sx-.059,yy,.010),(sx+.045+(k%3)*.004,yy,.010)],.00035,ink,book)
box('Notebook spine',(0,0,.005),(.008,.212,.007),wood,book,.001)
door=empty('CafeExit',(1.38,-1.66,0))
for x in (-.61,.61):box('Painted exit jamb',(x,0,1.12),(.075,.10,2.24),green,door,.009)
box('Door head',(0,0,2.21),(1.29,.10,.076),green,door,.009)
leaf=empty('Standing open door',(.57,.01,0),door);leaf.rotation_euler.z=1.38
for x in (-.557,.0):box('Door stile',(x,0,1.065),(.048,.045,2.1),green,leaf,.004)
for h in (.055,.85,2.08):box('Door rail',(-.277,0,h),(.566,.050,.059),green,leaf,.005)
tube('Bar pull',[(-.49,-.04,.86),(-.49,-.075,.86),(-.49,-.075,1.10),(-.49,-.04,1.10)],.012,alloy,leaf)
bus=empty('Street bus stop',(2.76,-3.12,0))
tube('Transit sign standard',[(0,0,0),(0,0,2.06)],.019,graphite,bus)
box('Green bus flag',(0,0,1.97),(.32,.032,.31),green,bus,.015)
box('Light bus pictogram',(0,-.022,1.965),(.206,.007,.12),paper,bus,.012)
for x in (-.068,0,.068):box('Pictogram window',(x,-.028,1.984),(.053,.007,.043),green,bus,.002)
for x in (-.068,.068):box('Wheel pictogram',(x,-.023,1.89),(.032,.010,.029),paper,bus,.008)
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).parent/'SeattleTableware.blend'),compress=True)
dest=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else root/'UnityRemake/Assets/Art/Stations/SeattleTableware.fbx'
dest.parent.mkdir(parents=True,exist_ok=True)
export_fbx(dest)
print('SEATTLE_SERVICE',dest,len(bpy.data.meshes))
