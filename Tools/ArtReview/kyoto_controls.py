"""Play the Kyoto exhibit via foreground Windows keys and pointer, preserving native take timings."""
import argparse,csv,json,time
from pathlib import Path
from window_input import focus_game, key, side, window
from window_record import latest_state
def play(pid, proof, output, screenshots=True, contacts=False):
    hwnd=window(pid); start=time.perf_counter()
    with output.open('w',newline='',encoding='utf8') as f:
        log=csv.writer(f);log.writerow(['clock','elapsed','node','physicalInput','purpose'])
        def note(cmd,why):
            t=time.perf_counter();log.writerow([round(t,5),round(t-start,3),latest_state(proof).get('node',''),cmd,why]);f.flush()
        def press(vk,why,hold=.12):
            focus_game(hwnd)
            note(str(vk),why);key(hwnd,vk,hold)
        def sideview(dx):
            focus_game(hwnd)
            note('right drag '+str(dx),'turn to observe body, hands, and surrounding stall');side(hwnd,dx);time.sleep(1.0)
        def snap(why):
            if screenshots:press(0x77,why)
            else:note('observation',why);time.sleep(.12)
            time.sleep(.25)
        if latest_state(proof).get('node')!='kyotoArrival':raise RuntimeError('Expected a genuine Kyoto arrival')
        snap('standing front');press(ord('W'),'approach at ordinary walking speed',.92);press(ord('D'),'step along stall',.45);time.sleep(.6);sideview(14);snap('walking side view');time.sleep(1.2);sideview(-14)
        sequence=['underEaves','addSenchaLeaf','steepSencha','divideSencha','bringSenchaTray','lowStool','passNext','readTeaBook','drawGathering','inspectFoot','keepBowl']
        for action in sequence:
            deadline=time.perf_counter()+25
            while time.perf_counter()<deadline:
                state=latest_state(proof)
                if state.get('reading'):
                    snap('historical reading');time.sleep(1.1);press(0x1b,'close historical archive');time.sleep(.6);continue
                if not state.get('busy') and action in state.get('choices',[]):break
                time.sleep(.075)
            else:raise RuntimeError(str((action,state)))
            time.sleep(.8);action_start=time.perf_counter();press(ord('1')+state['choices'].index(action),action);time.sleep(.93)
            snap(action+' native action');time.sleep(.65)
            milestones={'divideSencha':[(2.33,'first bowl stream'),(3.97,'second bowl stream')],'lowStool':[(4.58,'porter hand approaching'),(5.13,'porter dual contact'),(5.59,'porter after release')],'passNext':[(5.10,'second guest handoff')]}
            if contacts:
                for elapsed,observed in milestones.get(action,[]):
                    time.sleep(max(0,action_start+elapsed-time.perf_counter()));snap(observed)
                settled={'lowStool':('kyotoFirst','porter holding after transfer'),'passNext':('kyotoSecond','second guest holding after transfer')}
                if action in settled:
                    next_node,caption=settled[action];end=time.perf_counter()+16
                    while time.perf_counter()<end:
                        state=latest_state(proof)
                        if state.get('node')==next_node and not state.get('sequence'):break
                        time.sleep(.025)
                    else:raise TimeoutError('A handoff failed to settle at '+next_node)
                    snap(caption)
        time.sleep(2);snap('last Kyoto receipt or archive')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pid',type=int);p.add_argument('proof',type=Path);p.add_argument('journal',type=Path);a=p.parse_args();play(a.pid,a.proof,a.journal)
