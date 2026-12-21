#!/usr/bin/env python3
"""resource_cap.py - keep this machine usable while the sprite scripts run.

Import it FIRST in a script (`import resource_cap`) and it caps the process while a time window is open:
  * CPU: a hard Windows job-object cap (CPU_PERCENT of the whole machine), below-normal priority, and fewer BLAS/torch threads;
  * GPU: a duty-cycle throttle for diffusers (`callback_on_step_end=resource_cap.gpu_step_throttle`): after each denoising step it sleeps
    long enough that the GPU is busy about GPU_DUTY of the time. (A utilisation percentage cannot be set directly; this approximates it.)
The window lives in resource_cap.json next to this file (`until` = epoch seconds). After it ends the caps switch themselves off.

    python resource_cap.py hours 2     # open a 2 hour window from now (25% / 25%)
    python resource_cap.py off         # close the window now
    python resource_cap.py status
"""
import ctypes
import json
import math
import os
import sys
import time
from pathlib import Path

CFG = Path(__file__).resolve().parent / "resource_cap.json"


def _cfg():
    try:
        c = json.loads(CFG.read_text(encoding="utf-8"))
    except Exception:
        return None
    return c if c.get("until", 0) > time.time() else None


def active():
    return _cfg() is not None


def _cpu_cap(percent):
    """Hard CPU cap for this process via a job object (Windows). Returns True on success."""
    if os.name != "nt":
        return False
    try:
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        job = k.CreateJobObjectW(None, None)
        if not job:
            return False

        class CPU(ctypes.Structure):
            _fields_ = [("ControlFlags", ctypes.c_uint32), ("CpuRate", ctypes.c_uint32)]
        info = CPU(0x1 | 0x4, int(percent * 100))                 # ENABLE | HARD_CAP; CpuRate is in 1/100 of a percent
        if not k.SetInformationJobObject(job, 15, ctypes.byref(info), ctypes.sizeof(info)):
            return False
        me = k.GetCurrentProcess()
        if not k.AssignProcessToJobObject(job, me):
            return False
        k.SetPriorityClass(me, 0x00004000)                        # BELOW_NORMAL_PRIORITY_CLASS
        return True
    except Exception:
        return False


def apply():
    c = _cfg()
    if not c:
        return False
    pct = float(c.get("cpu_percent", 25))
    n = max(1, int((os.cpu_count() or 4) * pct / 100.0))
    for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[v] = str(n)
    ok = _cpu_cap(pct)
    os.environ["RESOURCE_CAP_ACTIVE"] = "1"
    if c.get("gpu_allowed", True) is False:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"          # the GPU is off limits: torch sees no device, so GPU scripts fail fast instead of running
    sys.stderr.write(f"[resource_cap] CPU capped to {pct:.0f}% ({'job object' if ok else 'threads only'}), {n} threads; "
                     f"GPU duty {float(c.get('gpu_duty', 0.25)):.0%}; window ends in {int((c['until'] - time.time()) / 60)} min\n")
    return True


_last = [None]
_tot = {"busy": 0.0, "slept": 0.0, "steps": 0}


def gpu_step_throttle(pipe=None, step=0, timestep=None, kwargs=None):
    """diffusers callback_on_step_end: sleep so the GPU is busy ~GPU_DUTY of the time (idle the rest). Returns the callback kwargs untouched."""
    c = _cfg()
    now = time.perf_counter()
    if c and _last[0] is not None and (now - _last[0]) < 10:
        duty = max(0.01, min(1.0, float(c.get("gpu_duty", 0.25))))
        busy = now - _last[0]
        sleep = busy * (1.0 / duty - 1.0)
        time.sleep(sleep)
        _tot["busy"] += busy
        _tot["slept"] += sleep
        _tot["steps"] += 1
        now = time.perf_counter()
    _last[0] = now
    return kwargs if kwargs is not None else {}


def _report():
    if _tot["steps"]:
        d = _tot["busy"] / (_tot["busy"] + _tot["slept"])
        sys.stderr.write(f"[resource_cap] denoising steps throttled: {_tot['steps']}, busy {_tot['busy']:.0f}s, idle {_tot['slept']:.0f}s -> duty {d:.1%}\n")


import atexit
atexit.register(_report)


def reset_throttle():
    _last[0] = None


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "hours":
        hrs = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
        CFG.write_text(json.dumps({"until": time.time() + hrs * 3600, "cpu_percent": 25, "gpu_duty": 0.25}), encoding="utf-8")
        print(f"cap window open for {hrs} h")
    elif cmd == "off":
        CFG.write_text(json.dumps({"until": 0}), encoding="utf-8")
        print("cap window closed")
    else:
        c = _cfg()
        print("active, ends in %d min" % int((c["until"] - time.time()) / 60) if c else "inactive")
else:
    apply()
