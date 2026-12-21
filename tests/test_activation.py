"""Hook-callback regressions for Alt / F8 / Ctrl+Space activation."""
import ctypes
import pytest
from PySide6.QtWidgets import QApplication
from mango import windows

@pytest.mark.parametrize('keys,held,expected',[
    ([(164,True),(164,False)],set(),[False]),
    ([(165,True),(165,False)],set(),[False]),
    ([(18,True),(18,False)],set(),[False]),
    ([(160,True),(160,False)],set(),[]),
    ([(164,True),(9,True),(9,False),(164,False)],set(),[]),
    ([(165,True),(165,False)],{17},[]),
    ([(164,True),(164,False)],{1},[True]),
    ([(164,True),(13,True),(13,False),(164,False)],set(),[]),
])
def test_alt_activation_observer(monkeypatch,keys,held,expected):
    qt=QApplication.instance() or QApplication([])
    class Native:
        def SetWindowsHookExW(self,kind,callback,module,thread): self.callback=callback; return 1
        def CallNextHookEx(self,*args): return 0
        def GetAsyncKeyState(self,key): return 0x8000 if key in held else 0
        def GetMessageW(self,*args):
            for key,down in keys:
                event=windows.KeyData();event.vk=key
                self.callback(0,0x104 if down else 0x105,ctypes.addressof(event))
            return 0
        def UnhookWindowsHookEx(self,*args): return True
    monkeypatch.setattr(windows,'u',Native())
    monkeypatch.setattr(windows.win32gui,'GetForegroundWindow',lambda:123)
    monkeypatch.setattr(windows.win32gui,'GetCursorPos',lambda:(100,100))
    keyboard=windows.Keyboard();events=[];keyboard.activate.connect(lambda hwnd,drag:events.append(drag))
    keyboard.run()
    assert events==expected

@pytest.mark.parametrize('mode,keys,held,expected',[
    ('f8',[(119,True),(119,False)],set(),[False]),
    ('f8',[(119,True),(119,True),(119,False)],set(),[False]),
    ('f8',[(164,True),(164,False)],set(),[]),
    ('f8',[(119,True),(119,False)],{1},[True]),
    ('f8',[(119,True),(119,False)],{17},[]),
    ('ctrl_space',[(32,True),(32,False)],{17},[False]),
    ('ctrl_space',[(32,True),(32,False)],set(),[]),
])
def test_direct_shortcuts(monkeypatch,mode,keys,held,expected):
    qt=QApplication.instance() or QApplication([])
    class Native:
        def SetWindowsHookExW(self,kind,callback,module,thread): self.callback=callback; return 1
        def CallNextHookEx(self,*args): return 0
        def GetAsyncKeyState(self,key): return 0x8000 if key in held else 0
        def GetMessageW(self,*args):
            for key,down in keys:
                event=windows.KeyData();event.vk=key
                self.callback(0,0x100 if down else 0x101,ctypes.addressof(event))
            return 0
        def UnhookWindowsHookEx(self,*args): return True
    monkeypatch.setattr(windows,'u',Native())
    monkeypatch.setattr(windows.win32gui,'GetForegroundWindow',lambda:123)
    keyboard=windows.Keyboard();keyboard.activation_key=mode;events=[]
    keyboard.activate.connect(lambda hwnd,drag:events.append(drag));keyboard.run()
    assert events==expected
