"""Physical orbit and zoom inputs for the ordinary right-button Windows controls."""
import time

from live import Live, check, win32api, win32con, win32gui


class RightDragLive(Live):
    def move(self,x,y,count=16,interval=.026,button=False,walk=False):
        return super().move(x,y,count,interval,button=True,walk=walk)

    def zoom(self,delta):
        check(self.h)
        w,h=win32gui.GetClientRect(self.h)[2:]
        screen=win32gui.ClientToScreen(self.h,(w//2,h//2))
        win32api.SetCursorPos(screen)
        if win32gui.WindowFromPoint(screen)!=self.h:
            raise RuntimeError('The player is covered at the zoom target')
        self.note('Zoom with wheel during physical right-button hold',wheel=delta,rightButton=True)
        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN,0,0)
        try:
            time.sleep(.12)
            check(self.h)
            win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL,0,0,delta,0)
            time.sleep(.12)
        finally:
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP,0,0)

