"""Idle measurement: one CPU/memory sample of the running Mango process.

Usage: .venv/Scripts/python.exe tools/diagnose_idle.py [interval_seconds]

Methodology matches TEST_REPORT.md: two seconds of settling, then a single
sample. Observed values, not guarantees.
"""
import ctypes as C
import json
import subprocess
import sys
import time
from ctypes import wintypes as W

k32 = C.WinDLL('kernel32', use_last_error=True)
psapi = C.WinDLL('psapi', use_last_error=True)


class PMCOUNTERS(C.Structure):
    _fields_ = [
        ('PageFaultCount', W.DWORD),
        ('PeakWorkingSetSize', C.c_size_t),
        ('WorkingSetSize', C.c_size_t),
        ('QuotaPeakPagedPoolUsage', C.c_size_t),
        ('QuotaPagedPoolUsage', C.c_size_t),
        ('QuotaPeakNonPagedPoolUsage', C.c_size_t),
        ('QuotaNonPagedPoolUsage', C.c_size_t),
        ('PagefileUsage', C.c_size_t),
        ('PeakPagefileUsage', C.c_size_t),
    ]


class PMCOUNTERS_EX(PMCOUNTERS):
    _fields_ = PMCOUNTERS._fields_ + [('PrivateUsage', C.c_size_t)]


def find_mango():
    out = subprocess.run(
        ['tasklist', '/fi', 'imagename eq Mango.exe', '/fo', 'csv', '/nh'],
        capture_output=True, text=True).stdout
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) > 1 and parts[0].lower() == 'mango.exe':
            return int(parts[1])
    return None


def cpu_seconds(handle):
    creation, exit_k, kernel, user = (W.FILETIME() for _ in range(4))
    k32.GetProcessTimes(handle, C.byref(creation), C.byref(exit_k),
                        C.byref(kernel), C.byref(user))

    def filetime(t):
        return (t.dwHighDateTime << 32) | t.dwLowDateTime

    return (filetime(kernel) + filetime(user)) / 1e7


def sample(pid, interval):
    handle = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        raise SystemExit('OpenProcess failed: ' + str(C.get_last_error()))
    time.sleep(2)  # settle, matching TEST_REPORT.md
    cpu0 = cpu_seconds(handle)
    t0 = time.monotonic()
    time.sleep(interval)
    cpu1 = cpu_seconds(handle)
    info = PMCOUNTERS_EX()
    psapi.GetProcessMemoryInfo(handle, C.byref(info), C.sizeof(info))
    dt = time.monotonic() - t0
    result = {
        'ProcessId': pid,
        'IntervalSeconds': round(dt, 3),
        'CpuSeconds': round(cpu1 - cpu0, 6),
        'CpuPercentOneCore': round((cpu1 - cpu0) / dt * 100, 4),
        'WorkingSetMiB': round(info.WorkingSetSize / 2 ** 20, 2),
        'PrivateMemoryMiB': round(info.PrivateUsage / 2 ** 20, 2),
    }
    print(json.dumps(result, indent=2))
    C.CloseHandle(handle)


if __name__ == '__main__':
    interval = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
    pid = find_mango()
    if not pid:
        raise SystemExit('Mango.exe is not running')
    sample(pid, interval)