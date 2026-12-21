"""Narrowly scoped, non-suppressing Win32 keyboard observer and Shell selection."""
import ctypes as C
from ctypes import wintypes as W
import time
import win32gui
import win32com.client
from PySide6.QtCore import QThread, Signal
u=C.WinDLL('user32',use_last_error=True)
k=C.WinDLL('kernel32',use_last_error=True)
LRESULT=C.c_ssize_t
HOOKPROC=C.WINFUNCTYPE(LRESULT,C.c_int,W.WPARAM,W.LPARAM)
u.CallNextHookEx.restype=LRESULT
u.CallNextHookEx.argtypes=[W.HHOOK,C.c_int,W.WPARAM,W.LPARAM]
u.SetWindowsHookExW.restype=W.HHOOK
u.SetWindowsHookExW.argtypes=[C.c_int,HOOKPROC,W.HINSTANCE,W.DWORD]
k.GetModuleHandleW.restype=W.HMODULE
k.GetCurrentThreadId.restype=W.DWORD
class GUIINFO(C.Structure):
    _fields_=[('cbSize',W.DWORD),('flags',W.DWORD),('hwndActive',W.HWND),('hwndFocus',W.HWND),('hwndCapture',W.HWND),('hwndMenuOwner',W.HWND),('hwndMoveSize',W.HWND),('hwndCaret',W.HWND),('rcCaret',W.RECT)]

class KeyData(C.Structure):
    _fields_=[('vk',W.DWORD),('scan',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]

def explorer_context(hwnd=None):
    hwnd=hwnd or win32gui.GetForegroundWindow()
    if win32gui.GetClassName(hwnd) not in {'CabinetWClass','ExploreWClass','Progman','WorkerW'}: return None
    # Renaming, address bars, search boxes and other editable focus are excluded.
    try:
        import win32process
        thread,_=win32process.GetWindowThreadProcessId(hwnd)
        info=GUIINFO(); info.cbSize=C.sizeof(info)
        if not u.GetGUIThreadInfo(thread,C.byref(info)): return None
        focus=info.hwndFocus
        cls=win32gui.GetClassName(focus).lower() if focus else ''
        if any(x in cls for x in ['edit','richedit','combobox']): return None
    except Exception: return None
    return hwnd

def selected_files(hwnd):
    shell=win32com.client.Dispatch('Shell.Application')
    for window in shell.Windows():
        try:
            if int(window.HWND)==hwnd:
                return [item.Path for item in window.Document.SelectedItems() if item.IsFileSystem and not item.IsFolder]
        except Exception: continue
    # Desktop IShellWindows.FindWindowSW(SWC_DESKTOP, SWFO_NEEDDISPATCH).
    if win32gui.GetClassName(hwnd) in {'Progman','WorkerW'}:
        try:
            desktop=shell.Windows().FindWindowSW(0,0,8,0,1)
            return [item.Path for item in desktop.Document.SelectedItems() if item.IsFileSystem and not item.IsFolder]
        except Exception: return []
    return []

class Keyboard(QThread):
    activate=Signal(int,bool)
    escape=Signal()
    status=Signal(str)
    def __init__(self):
        super().__init__(); self.enabled=True; self.alt_only=True; self.activation_key='alt'; self.thread_id=0; self.hook=None
    def run(self):
        self.thread_id=k.GetCurrentThreadId()
        self.started_at=0; self.context=0; self.chord=False; self.origin=(0,0); self.hotkey_held=False
        def callback(code,wparam,lparam):
            try:
                if code>=0:
                    event=C.cast(lparam,C.POINTER(KeyData)).contents
                    down=wparam in (0x100,0x104)
                    if not event.flags & 0x10:
                        if event.vk==27 and down: self.escape.emit()
                        if self.activation_key in {'f8','ctrl_space'}:
                            trigger=(119 if self.activation_key=='f8' else 32)
                            if event.vk==trigger and not down: self.hotkey_held=False
                            if down and event.vk==trigger and not self.hotkey_held:
                                self.hotkey_held=True
                                ctrl=bool(u.GetAsyncKeyState(17)&0x8000)
                                extra=any(u.GetAsyncKeyState(v)&0x8000 for v in (16,18,91,92))
                                matches=(not ctrl if self.activation_key=='f8' else ctrl)
                                if self.enabled and matches and not extra:
                                    self.activate.emit(win32gui.GetForegroundWindow(),bool(u.GetAsyncKeyState(1)&0x8000))
                        elif event.vk in (18,164,165):
                            if down and not self.started_at:
                                self.status.emit('Alt received')
                                self.started_at=time.monotonic(); self.context=win32gui.GetForegroundWindow() or 0
                                self.chord=any(u.GetAsyncKeyState(v)&0x8000 for v in (16,17,91,92))
                                self.origin=win32gui.GetCursorPos()
                                if self.enabled and self.context and not self.chord and u.GetAsyncKeyState(1)&0x8000:
                                    self.activate.emit(self.context,True); self.chord=True
                            elif not down:
                                if self.enabled and self.alt_only and self.context and not self.chord and not u.GetAsyncKeyState(1)&0x8000:
                                    self.activate.emit(self.context,False)
                                self.started_at=0
                        elif down and self.started_at:
                            self.chord=True
            except Exception as exc: self.status.emit('Keyboard error: '+str(exc))
            return u.CallNextHookEx(self.hook,code,wparam,lparam)
        self.callback=HOOKPROC(callback)
        # WH_KEYBOARD_LL (13): non-suppressing, module-scoped to this thread.
        self.hook=u.SetWindowsHookExW(13,self.callback,k.GetModuleHandleW(None),0)
        if not self.hook:
            self.status.emit('Keyboard hook unavailable: '+str(C.get_last_error())); return
        self.status.emit('Ready: '+self.activation_key)
        msg=W.MSG()
        while u.GetMessageW(C.byref(msg),None,0,0)>0:
            u.TranslateMessage(C.byref(msg)); u.DispatchMessageW(C.byref(msg))
        u.UnhookWindowsHookEx(self.hook)
    def stop(self):
        if self.thread_id: u.PostThreadMessageW(self.thread_id,0x12,0,0)
        self.wait(3000)
