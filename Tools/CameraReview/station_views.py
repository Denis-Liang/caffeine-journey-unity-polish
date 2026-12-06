"""Obtain default, close and reverse views in each released playable station, by actual mouse and keyboard."""
import argparse,json,shutil,time
from pathlib import Path
from live import Live,check,win32api,win32con,win32gui
from keyboard_route import marks
from right_drag import RightDragLive

ROOMS={'Molecule':'molecule','Garden':'gardenArrival','TeaRoom':'teaDoor','Huishan':'salonArrival','Kyoto':'kyotoGuests',
       'London':'londonPublicSheet','Milan':'milanDosed','Seattle':'seattleArrival','Chemistry':'chemArrival','Receptor':'signalArrival','Cabinet':'cabinetArrival'}
WALK=('Garden','TeaRoom','Huishan')
def inspect_apparatus(g,dest,right_drag=False):
    if not right_drag:g.tap('V','V to use the chemistry instrument');time.sleep(.35)
    readings=[]
    for start,end in [((780,400),(960,400)),((960,400),(780,400))]:
        check(g.h)
        p=win32gui.ClientToScreen(g.h,start)
        if win32gui.WindowFromPoint(p)!=g.h:raise RuntimeError('The physical instrument is covered')
        win32api.SetCursorPos(p);time.sleep(.09)
        g.note('Drag the molecule by its visible ring nitrogen',start=start,end=end)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,0,0)
        try:
            for step in range(1,16):
                x=round(start[0]+(end[0]-start[0])*step/15)
                check(g.h);win32api.SetCursorPos(win32gui.ClientToScreen(g.h,(x,start[1])));time.sleep(.028)
        finally:win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,0,0)
        time.sleep(.5);v=g.view()
        readings.append(dict(angle=marks(g).get('moleculeAngle','0'),cameraYaw=v['yaw'],cameraPitch=v['pitch'],node=g.state()['node']))
    if readings[0]['angle']=='0' or readings[1]['angle']!='0' or any(row['node']!='molecule' or abs(float(row['cameraYaw']))>.2 for row in readings):
        raise ValueError('Instrument drag or pointer ownership failed: '+str(readings))
    if not right_drag:g.tap('V','Resume looking after manipulating the molecule');time.sleep(.25)
    (dest/'physical-apparatus.json').write_text(json.dumps(readings,indent=2),encoding='utf8')
def sample(game,scan,out,seeds,place,record_video,right_drag=False):
    node=ROOMS[place];dest=out/place;dest.mkdir(parents=True,exist_ok=True)
    profile=seeds/node/'personal.json'
    session_type=RightDragLive if right_drag else Live
    g=session_type(game,scan/place,seed=profile,trace=True);data=[]
    def shot(name):
        g.capture(dest/(name+'.png'));data.append({'name':name,'view':g.view(),'node':g.state()['node']})
    try:
        g.enter(node);g.tap(0x24,'Home recommended angle');time.sleep(.7)
        if record_video:g.record()
        shot('01-recommended')
        if place in WALK:g.tap('W','Walk closer to subject',.73);g.tap('D','Move along the working edge',.34);time.sleep(.3)
        g.turn(58)
        if right_drag:g.zoom(120)
        else:
            check(g.h);g.note('Physical scroll forward to inspect working distance',wheel=120)
            win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL,0,0,120,0)
        time.sleep(.5);shot('02-close-side')
        if right_drag:g.zoom(-120)
        else:
            check(g.h);g.note('Physical scroll back to normal distance',wheel=-120)
            win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL,0,0,-120,0)
        g.turn(174);time.sleep(.45);shot('03-look-behind')
        g.move(0,-9,12,.022);time.sleep(.38);shot('04-look-up')
        g.move(0,16,13,.022);time.sleep(.38);shot('05-look-down')
        g.tap(0x24,'Home return to authored camera');time.sleep(.95);shot('06-returned')
        if abs(float(data[-1]['view']['yaw']))>3:raise RuntimeError('Home did not restore default yaw')
        if g.state().get('node')!=node:raise RuntimeError('Looking changed the narrative node')
        if place=='Molecule' and record_video:inspect_apparatus(g,dest,right_drag)
    finally:g.close()
    shutil.copyfile(g.session/'physical-input.jsonl',dest/'physical-input.jsonl')
    shutil.copyfile(g.session/'pid.json',dest/'launch.json')
    shutil.copyfile(g.proof/'view.csv',dest/'view.csv')
    if record_video:
        shutil.copyfile(g.session/'Window/game.mp4',dest/'near-side-reverse-1080p.mp4')
        shutil.copyfile(g.session/'Window/capture.json',dest/'window-capture.json')
    (dest/'verified.json').write_text(json.dumps(dict(pid=g.pid,node=node,ordinaryWalking=place in WALK,recorded=record_video,angles=data),indent=2),encoding='utf8')
    print(place,'complete',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player',type=Path);p.add_argument('session',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--seeds',type=Path,default=Path('Evidence/CameraPerformance/ReferenceSavepoints'));p.add_argument('--video',action='store_true')
    p.add_argument('--right-drag',action='store_true',help='Use the right button for orbit and zoom, with direct left-button apparatus interaction.')
    p.add_argument('--rooms',nargs='+',choices=ROOMS,default=list(ROOMS));args=p.parse_args()
    failures={}
    for room in args.rooms:
        if (args.out/room/'verified.json').is_file():continue
        try:sample(args.player.resolve(),args.session.resolve(),args.out.resolve(),args.seeds.resolve(),room,args.video,args.right_drag)
        except Exception as error:
            failures[room]=repr(error)
            print(room,repr(error),flush=True)
    if failures:
        (args.session/'failed-stations.json').write_text(json.dumps(failures,indent=2),encoding='utf8')
        raise RuntimeError('Station inspection incomplete: '+str(failures))

