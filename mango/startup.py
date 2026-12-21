"""Per-user Windows startup; no scheduled service or idle polling."""
import sys
import winreg
from pathlib import Path

RUN_KEY=r'Software\Microsoft\Windows\CurrentVersion\Run'

def startup_command(executable=None, frozen=None):
    executable=Path(executable or sys.executable)
    frozen=getattr(sys,'frozen',False) if frozen is None else frozen
    if frozen: return f'"{executable}" --background'
    script=Path(__file__).resolve().parent.parent/'main.py'
    # pythonw.exe avoids a console window for --background startup.
    return f'"{executable.with_name("pythonw.exe")}" "{script}" --background'

def configure_startup(enabled, executable=None, frozen=None):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN_KEY) as key:
        if enabled: winreg.SetValueEx(key,'Mango',0,winreg.REG_SZ,startup_command(executable,frozen))
        else:
            try: winreg.DeleteValue(key,'Mango')
            except FileNotFoundError: pass
