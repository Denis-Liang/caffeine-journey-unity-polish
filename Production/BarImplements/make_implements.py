"""Other original working implements, modeled in metres for the London and Milan station sockets."""
import bpy, sys, math, random
from math import pi,sin,cos
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
from kyoto_craft import mesh,radial,pathmesh,material,empty,box
from export_vessels import export_fbx
out=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else root/'UnityRemake/Assets/Art/Stations'
bpy.context.preferences.filepaths.save_version=0
def make(room):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    brass=material('DarkBronze',(.39,.289,.133),.37,.66)
    clay=material('MottledEarthenware',(.30,.21,.14),.40)
    iron=material('HammeredIron',(.12,.105,.087),.53,.65)
    wood=material('PestleWood',(.33,.19,.084),.62)
    coal=material('FireCoal',(.126,.093,.076),.81)
    amber=material('LiveCinder',(.72,.24,.052),.65)
    steel=material('MeasureSteel',(.51,.475,.40),.34,.78)
    bean=material('ToastedCoffee',(.15,.077,.037),.79)
    ground=material('GroundCoffee',(.12,.062,.029),.85)
    tan=material('BarCrema',(.52,.282,.097),.26)
    brew=material('BrewSurface',(.066,.03,.016),.22)
    rng=random.Random(1652)
    def lathe(name,arr,mat,par):return radial(name,arr,[mat],par,width=48)
    def tube(name,p,rad,mat,par):return pathmesh(name,p,[rad]*len(p),mat,par,9)
    def grains(name,par,radius,height,count,whole):
        vv=[];ff=[]; ids=[]
        for ii in range(count):
            a=rng.random()*2*pi;r=radius*rng.random()**.5;x,y=r*cos(a),r*sin(a)
            size=(.0041 if whole else .0024)*rng.uniform(.65,1.28)
            z=height+(radius-r)*.12 + rng.random()*.002
            p=len(vv);ang=rng.random()*pi
            for j in range(5):
                h=pi*(j+.15)/4.3
                for i in range(8):
                    q=2*pi*i/8
                    xx=size*(1.48 if whole else 1)*sin(h)*cos(q); yy=size*.81*sin(h)*sin(q)
                    u=x+xx*cos(ang)-yy*sin(ang);v=y+xx*sin(ang)+yy*cos(ang)
                    vv.append((u,v,z+size*.59*cos(h)))
            for j in range(4):
                for i in range(8):
                    b=p+j*8+i;c=p+j*8+(i+1)%8;ff.append((b,c,c+8,b+8));ids.append(0 if (ii+j)%8 else 1)
        mesh(name,vv,ff,[bean,ground],par,ids)
    if room=='LondonBrewTools':
        mortar=empty('Mortar',(-.63,-.105,.851))
        lathe('Bell-shaped bronze mortar',[(.002,0),(.060,0),(.066,.007),(.053,.015),(.052,.035),(.058,.067),(.077,.093),(.086,.101),(.086,.11),(.076,.114),(.065,.096),(.046,.052),(.030,.041),(.002,.040)],brass,mortar)
        for sign in (-1,1):tube('Bronze lug',[(sign*.066,0,.077),(sign*.094,0,.079),(sign*.104,0,.069),(sign*.088,0,.059),(sign*.061,0,.06)],.0058,brass,mortar)
        pestle=empty('Pestle',(-.63,-.105,.899))
        lathe('Turned pestle',[(.001,0),(.023,.003),(.029,.017),(.027,.030),(.016,.045),(.012,.068),(.013,.117),(.018,.145),(.019,.180),(.015,.187),(.002,.188)],wood,pestle)
        empty('PestleGrip',(0,0,.129),pestle)
        grains('Whole roasted beans',empty('WholeBeans',(.0,0,0),mortar),.051,.050,72,True)
        grains('Ground coffee in mortar',empty('GroundsInMortar',(0,0,0),mortar),.049,.048,140,False)
        braz=empty('Brazier',(.00,.190,.85))
        lathe('Shallow footed brazier',[(.002,.011),(.054,.011),(.058,.016),(.055,.022),(.081,.028),(.102,.066),(.107,.077),(.105,.079),(.098,.079),(.093,.060),(.074,.035),(.002,.03)],iron,braz)
        for n in range(10):
            a=2*pi*n/10;cube=box('Cinder',(cos(a)*.056,sin(a)*.055,.042),(.032,.024,.022),amber if n%4==0 else coal,braz,.006);cube.rotation_euler.z=a
        for k in (-1,0,1):tube('Brazier grate',[(-.095,k*.034,.080),(.095,k*.034,.080)],.0042,iron,braz)
        jug=empty('WaterJug',(-.09,.305,.851))
        lathe('Salt-glazed hot-water jug',[(.001,0),(.037,0),(.040,.007),(.043,.017),(.064,.063),(.057,.118),(.038,.135),(.034,.172),(.040,.178),(.042,.184),(.036,.185),(.030,.176),(.029,.143),(.051,.117),(.052,.06),(.036,.018),(.001,.015)],clay,jug)
        tube('Water jug ear',[(-.038,0,.146),(-.068,0,.149),(-.079,0,.126),(-.076,0,.09),(-.056,0,.073)],.0075,clay,jug)
        empty('WaterJugLip',(.041,0,.180),jug);empty('WaterJugGrip',(-.077,0,.112),jug)
        cap=empty('PotLid',(-.37,-.13,.854))
        lathe('Copper lid with rolled bead',[(.001,.002),(.063,.002),(.070,.006),(.069,.011),(.048,.022),(.023,.029),(.001,.034)],brass,cap)
        lathe('Lid knob',[(.003,.031),(.011,.033),(.012,.048),(.006,.052),(.001,.053)],wood,cap)
        for k,r,h in [('LondonBrew',.043,.046),('WaterInPot',.053,.169)]:
            fluid=empty(k)
            lathe(k+' curved meniscus',[(.0005,0),(r*.80,.0002),(r,.001),(r,.0018)],brew,fluid)
    else:
        puck=empty('BasketCoffee',(-.37,-.31,.897)); grains('Measured ground bed',puck,.034,.0,112,False)
        shot=empty('FinishedShot',(.42,-.23,.89))
        lathe('Shot with oily rim',[(.001,0),(.032,.0002),(.037,.0018),(.038,.0019)],brew,shot)
        for i in range(4):
            a=.008+.005*i
            tube('Flecked crema ring',[(a*cos(t*pi/23)*1.06,a*sin(t*pi/23)*.87+.0017*sin(3*t*pi/23),.002) for t in range(47)],.0009,tan,shot)
        outlets=empty('TwinSpouts',(-.19,-.069,1.059))
        for sign in (-1,1):
            tube('Brewer twin outlet',[(0,0,-.009),(sign*.010,0,-.019),(sign*.025,0,-.025),(sign*.026,0,-.038)],.0053,steel,outlets)
            empty('Jet'+('Left' if sign<0 else 'Right'),(sign*.026,0,-.041),outlets)
    spoon=empty('GroundsMeasure',(-.475,-.198,.855) if room=='LondonBrewTools' else (-.637,-.251,.856))
    lathe('Shallow dished measure',[(.001,0),(.026,.002),(.038,.008),(.041,.016),(.040,.019),(.035,.016),(.025,.008),(.001,.005)],brass if room=='LondonBrewTools' else steel,spoon)
    tube('Stem of grounds measure',[(-.033,0,.012),(-.086,0,.023),(-.141,0,.031),(-.177,0,.029)],.0045,wood if room=='LondonBrewTools' else steel,spoon)
    empty('MeasureGrip',(-.117,0,.027),spoon)
    grains('Carried grounds',empty('SpoonCoffee',parent=spoon),.031,.012,63,False)
    dest=Path(__file__).parent/(room+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);out.mkdir(parents=True,exist_ok=True);export_fbx(out/(room+'.fbx'))
    print('WORKING_SET',room,len(bpy.data.meshes))
for r in ('LondonBrewTools','MilanBrewTools'):make(r)
