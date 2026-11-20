"""زرار تجهيز الجهاز للعبة: تفضية رامات + وضع الأداء + قفل برامج خلفية (بموافقتك)."""
import ctypes
import os
import subprocess

import psutil

BACKGROUND = {
    "chrome.exe": "Chrome", "msedge.exe": "Edge", "firefox.exe": "Firefox",
    "opera.exe": "Opera", "brave.exe": "Brave", "teams.exe": "Teams",
    "ms-teams.exe": "Teams", "onedrive.exe": "OneDrive", "spotify.exe": "Spotify",
    "skype.exe": "Skype", "telegram.exe": "Telegram", "whatsapp.exe": "WhatsApp",
}


def find_background():
    """بيرجع [(اسم البرنامج, حجم الرامات MB, [PIDs])]"""
    found = {}
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            label = BACKGROUND.get((p.info["name"] or "").lower())
            if label:
                mb = p.info["memory_info"].rss / 1024 ** 2
                item = found.setdefault(label, [0, []])
                item[0] += mb
                item[1].append(p.info["pid"])
        except Exception:
            pass
    return [(k, round(v[0]), v[1]) for k, v in sorted(found.items(), key=lambda x: -x[1][0])]


def trim_memory():
    """بيفضّي الـ Working Set للعمليات. بيرجع تقدير للـ MB اللي اتحررت."""
    if os.name != "nt":
        return 0
    k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
    before = psutil.virtual_memory().available
    for p in psutil.process_iter(["pid"]):
        try:
            h = k32.OpenProcess(0x0100 | 0x0400, False, p.info["pid"])  # SET_QUOTA | QUERY_INFO
            if h:
                psapi.EmptyWorkingSet(h)
                k32.CloseHandle(h)
        except Exception:
            pass
    return max(0, (psutil.virtual_memory().available - before) // 1024 ** 2)


def set_high_performance():
    if os.name != "nt":
        return False
    try:
        r = subprocess.run(["powercfg", "/setactive", "SCHEME_MIN"], capture_output=True,
                           creationflags=0x08000000, timeout=10)
        return r.returncode == 0
    except Exception:
        return False


def close_apps(apps):
    closed = 0
    for _, _, pids in apps:
        for pid in pids:
            try:
                psutil.Process(pid).terminate()
                closed += 1
            except Exception:
                pass
    return closed
