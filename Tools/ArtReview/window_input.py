"""Direct physical controls only to the foreground window belonging to the named Windows Player."""
import argparse,ctypes,time
import win32api,win32con,win32gui,win32process
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
def window(pid):
    found=[]
    def visit(hwnd,_):
        if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1]==pid and win32gui.GetClassName(hwnd)=="UnityWndClass":
            found.append(hwnd)
    win32gui.EnumWindows(visit,None)
    if len(found)!=1:raise RuntimeError(f"Expected one visible Unity window for {pid}: {found}")
    return found[0]
def check(hwnd):
    if win32gui.GetForegroundWindow()!=hwnd:raise RuntimeError("Player window does not have focus; input withheld")
def focus_game(hwnd):
    # The Unity splash can relinquish focus briefly when it creates its main
    # window. Retry the targeted activation and never transmit input on failure.
    for attempt in range(12):
        try:
            _focus_window(hwnd)
            return
        except RuntimeError:
            if attempt == 11:
                raise
            time.sleep(.18)


def _focus_window(hwnd):
    if win32gui.GetClassName(hwnd)!="UnityWndClass":raise RuntimeError("Only a verified Unity player window may receive focus")
    if win32gui.GetForegroundWindow()==hwnd:return
    user=ctypes.windll.user32
    current=ctypes.windll.kernel32.GetCurrentThreadId()
    listed=[]
    try:
        for handle in (win32gui.GetForegroundWindow(),hwnd):
            if handle:
                target=win32process.GetWindowThreadProcessId(handle)[0]
                if target!=current and target not in listed and user.AttachThreadInput(current,target,True):listed.append(target)
        if win32gui.IsIconic(hwnd):win32gui.ShowWindow(hwnd,win32con.SW_RESTORE)
        user.BringWindowToTop(hwnd);user.SetForegroundWindow(hwnd);user.SetActiveWindow(hwnd)
    finally:
        for thread in reversed(listed):user.AttachThreadInput(current,thread,False)
    check(hwnd)
def key(hwnd,vk,secs=.13):
    check(hwnd)
    win32api.keybd_event(vk,win32api.MapVirtualKey(vk,0),0,0)
    try:time.sleep(secs)
    finally:win32api.keybd_event(vk,win32api.MapVirtualKey(vk,0),win32con.KEYEVENTF_KEYUP,0)
def side(hwnd,dx):
    check(hwnd);w,h=win32gui.GetClientRect(hwnd)[2:];win32api.SetCursorPos(win32gui.ClientToScreen(hwnd,(w//2,h//2)))
    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN,0,0)
    try:
        for _ in range(14):
            check(hwnd);win32api.mouse_event(win32con.MOUSEEVENTF_MOVE,dx,0);time.sleep(.035)
    finally:win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP,0,0)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("pid",type=int);p.add_argument("actions",nargs="+");args=p.parse_args()
    h=window(args.pid);print("PID",args.pid,"HWND",h,"client",win32gui.GetClientRect(h))
    for action in args.actions:
        if action.startswith("wait:"):time.sleep(float(action.split(":")[1]));continue
        if action.startswith("side:"):side(h,int(action.split(":")[1]));continue
        value,_,duration=action.partition(":");vk={"F8":win32con.VK_F8,"ESC":win32con.VK_ESCAPE}.get(value)
        if vk is None:vk=ord(value.upper())
        key(h,vk,float(duration) if duration else .13)

