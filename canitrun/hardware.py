"""فحص الجهاز: الموديل، المعالج، الرامات، كارت الشاشة، التخزين."""
import json
import os
import platform
import re
import shutil
import subprocess
from datetime import datetime

import psutil

from .gpu_db import gpu_score, is_integrated

_JUNK = ("to be filled", "system manufacturer", "system product", "default string", "o.e.m")


def _ps(cmd, timeout=20):
    try:
        flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
            capture_output=True, text=True, timeout=timeout, creationflags=flags,
            encoding="utf-8", errors="ignore",
        )
        return r.stdout.strip()
    except Exception:
        return ""


def _ps_json(cmd):
    raw = _ps(cmd + " | ConvertTo-Json -Compress")
    try:
        data = json.loads(raw)
    except Exception:
        return []
    return data if isinstance(data, list) else [data]


def cpu_power(name, cores, threads, ghz):
    """رقم تقريبي لقوة المعالج (أنوية × تردد × جيل)."""
    ghz = min(ghz or 2.5, 5.0)
    if ghz < 3.0:  # الـ MaxClockSpeed غالباً بيبقى التردد الأساسي، نعوّض جزء من الـ Boost
        ghz += (4.0 - ghz) * 0.3
    n = (name or "").lower()
    factor = 1.0
    if re.search(r"core\s*ultra|ryzen\s*\d\s*[5-9]\d{3}|i[3579]-1[1-9]\d{3}", n):
        factor = 1.25
    elif re.search(r"i[3579]-[2-4]\d{3}\b|\bfx-|core\s*2|pentium|celeron|athlon", n):
        factor = 0.8
    ht = 1 + 0.03 * max(0, threads - cores)
    return round(cores * ghz * factor * ht, 1)


def _nvidia_vram():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=8,
            creationflags=0x08000000 if os.name == "nt" else 0,
        ).stdout
        res = {}
        for line in out.strip().splitlines():
            name, mem = [x.strip() for x in line.split(",")]
            res[name.lower()] = round(int(mem) / 1024, 1)
        return res
    except Exception:
        return {}


def _registry_vram():
    """VRAM حقيقي من الريجستري (AdapterRAM بيقف عند 4GB). بيرجع {اسم الكارت: GB}."""
    rows = _ps_json(r"Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\0*' "
                    r"-ErrorAction SilentlyContinue | Select-Object DriverDesc,"
                    r"@{n='Mem';e={$_.'HardwareInformation.qwMemorySize'}}")
    res = {}
    for r in rows:
        try:
            if isinstance(r, dict) and r.get("DriverDesc") and r.get("Mem"):
                res[r["DriverDesc"].strip().lower()] = round(int(r["Mem"]) / 1024 ** 3, 1)
        except Exception:
            pass
    return res


def list_drives():
    """الدرايفات الثابتة: [{mount, free, total}] (GB)."""
    out = []
    try:
        for p in psutil.disk_partitions(all=False):
            if os.name == "nt" and "fixed" not in p.opts.lower():
                continue
            try:
                u = shutil.disk_usage(p.mountpoint)
            except Exception:
                continue
            out.append({"mount": p.mountpoint, "free": round(u.free / 1024 ** 3), "total": round(u.total / 1024 ** 3)})
    except Exception:
        pass
    return out


def set_install_drive(hw, mount):
    """بيغيّر الدرايف اللي اللعبة هتتسطب عليه (بيأثر على المساحة والتنبيهات)."""
    d = next((x for x in hw.get("drives", []) if x["mount"].lower() == mount.lower()), None)
    if d is None:
        du = shutil.disk_usage(mount)
        d = {"mount": mount, "free": round(du.free / 1024 ** 3), "total": round(du.total / 1024 ** 3)}
    hw["install_drive"] = d["mount"]
    hw["disk_free"], hw["disk_total"] = d["free"], d["total"]
    is_sys = d["mount"].lower() == hw.get("sys_drive", "").lower()
    hw["disk_type"] = hw.get("sys_disk_type", "غير معروف") if is_sys else "غير معروف"
    return hw


def _clean(s):
    s = (s or "").strip()
    return "" if any(j in s.lower() for j in _JUNK) else s


def scan():
    hw = {}
    # --- الجهاز والنظام ---
    cs = (_ps_json("Get-CimInstance Win32_ComputerSystem | Select Manufacturer,Model") or [{}])[0]
    maker, model = _clean(cs.get("Manufacturer")), _clean(cs.get("Model"))
    hw["device"] = f"{maker} {model}".strip() or "جهاز مجمّع (Desktop PC)"
    try:
        build = int(platform.version().split(".")[-1])
    except Exception:
        build = 0
    hw["os"] = f"Windows {'11' if build >= 22000 else platform.release()}" if os.name == "nt" else platform.platform()

    # --- المعالج ---
    cp = (_ps_json("Get-CimInstance Win32_Processor | Select Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed") or [{}])[0]
    hw["cpu_name"] = (cp.get("Name") or platform.processor() or "معالج غير معروف").strip()
    hw["cores"] = int(cp.get("NumberOfCores") or psutil.cpu_count(logical=False) or 2)
    hw["threads"] = int(cp.get("NumberOfLogicalProcessors") or psutil.cpu_count() or hw["cores"])
    hw["cpu_ghz"] = round((cp.get("MaxClockSpeed") or 2500) / 1000, 2)
    hw["cpu_power"] = cpu_power(hw["cpu_name"], hw["cores"], hw["threads"], hw["cpu_ghz"])

    # --- الرامات ---
    refresh_ram(hw)

    # --- كارت الشاشة ---
    nv = _nvidia_vram()
    reg = _registry_vram()
    gpus = _ps_json(
        "Get-CimInstance Win32_VideoController | Select Name,AdapterRAM,DriverVersion,"
        "@{n='DriverDate';e={if($_.DriverDate){$_.DriverDate.ToString('yyyy-MM-dd')}}}"
    )
    best = None
    for g in gpus:
        name = (g.get("Name") or "").strip()
        if not name or "basic" in name.lower() or "virtual" in name.lower() or "remote" in name.lower():
            continue
        score = gpu_score(name)
        vram = nv.get(name.lower())
        if vram is None:
            vram = reg.get(name.lower())
        if vram is None:
            ram = g.get("AdapterRAM") or 0
            vram = round(ram / 1024 ** 3, 1) if 0 < ram < 4294967295 else None
        item = {"name": name, "score": score, "vram": vram, "integrated": is_integrated(name),
                "driver_date": g.get("DriverDate")}
        if best is None or (item["score"] or 0) > (best["score"] or 0):
            best = item
    best = best or {"name": "مش قادر أحدد كارت الشاشة", "score": None, "vram": None,
                    "integrated": True, "driver_date": None}
    hw.update(gpu_name=best["name"], gpu_score=best["score"], gpu_vram=best["vram"],
              gpu_integrated=best["integrated"], gpu_driver_date=best["driver_date"],
              gpu_known=best["score"] is not None)
    if best["score"] is None:
        hw["gpu_score"] = 25  # تقدير متحفظ لو الكارت مش في القاعدة

    # --- التخزين ---
    sysdrive = (os.environ.get("SystemDrive", "C:") + "\\") if os.name == "nt" else "/"
    hw["sys_drive"] = sysdrive
    hw["drives"] = list_drives()
    kinds = " ".join(str(d.get("MediaType", "")) for d in _ps_json("Get-PhysicalDisk | Select MediaType")).lower()
    hw["sys_disk_type"] = "SSD" if "ssd" in kinds else "HDD" if "hdd" in kinds else "غير معروف"
    set_install_drive(hw, sysdrive)

    # --- لابتوب؟ ---
    try:
        hw["is_laptop"] = psutil.sensors_battery() is not None
    except Exception:
        hw["is_laptop"] = False
    return hw


def refresh_ram(hw):
    vm = psutil.virtual_memory()
    hw["ram_total"] = round(vm.total / 1024 ** 3, 1)
    hw["ram_avail"] = round(vm.available / 1024 ** 3, 1)
    return hw


def driver_age_days(hw):
    try:
        return (datetime.now() - datetime.strptime(hw["gpu_driver_date"], "%Y-%m-%d")).days
    except Exception:
        return None
