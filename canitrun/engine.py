"""محرك المقارنة: بيطابق مواصفات الجهاز مع متطلبات اللعبة ويطلع التقرير + جدول فريمات + نصايح ترقية."""
from .hardware import driver_age_days

STATUS = {
    "smooth": ("🟢", "هتشتغل زي الفل", "Smooth", "#22c55e",
               "توكل على الله يا بطل، جهازك معدي المتطلبات، متوقع تجيب {fps} فريم على إعدادات {preset} بدقة {res}."),
    "low": ("🟡", "هتشتغل بالعافية", "Playable / Low", "#eab308",
            "هتمشي حالها بس على الحرف؛ متوقع تجيب حوالي {fps} فريم بدقة {res} وإعدادات {preset}، ولو حسّيت بتقطيع نزّل الإعدادات خطوة."),
    "tweakable": ("🟠", "فيها أمل بسيط", "Tweakable", "#f97316",
                  "المواصفات أقل شوية من الأدنى، بس فيه أمل لو قللت الإعدادات لأقصى حاجة؛ ممكن تفتح معاك على حوالي {fps} فريم بدقة {res} وإعدادات {preset}، بس استعد لـ drops."),
    "no": ("🔴", "انسى يا معلم", "Not Supported", "#ef4444",
           "بصراحة مش هتقضي، {reason} مش مساعدين وهتتعبك عالفاضي."),
}

EXTRA = {
    "smooth": " لو لقيت تمزيق في الصورة فعّل الـ VSync.",
    "low": " وقفّل الـ VSync والظلال والـ Motion Blur.",
    "tweakable": " وقفّل أي برنامج في الخلفية وجرّب Render Scale حوالي 70%.",
    "no": "مفيش إعدادات هتنقذ الموقف؛ جرّب لعبة أخف أو نسخة أقدم من اللعبة.",
}

FLAGS = {
    "thermal": ("🔵", "هتشتغل بس هتدفي الأوضة",
                "اللعبة هتشتغل وفريماتها حلوة، بس جهازك هيسخن والمروحة هتعمل صوت طيارة؛ لو لعبت كتير الحرارة هتعلى وهتقلل الأداء تلقائياً، فخلي بالك من التبريد."),
    "ram": ("🟣", "هتشتغل على قد الرامات",
            "المعالج والكارت ماشيين، بس الرامات على القد؛ اللعبة هتشتغل بس لو فتحت كروم أو ديسكورد أو أي حاجة في الخلفية هتحصل تقطيعة أو تهنيجة مفاجئة."),
    "storage": ("🟤", "محتاجة مساحة وتخزين رايق",
                "الجهاز يشغلها، بس لو اللعبة على هارد قديم أو المساحة مليانة على الآخر، التحميل هياخد وقت وهتلاقي تقطيعة في دخول المناطق الجديدة؛ الأفضل تكون على SSD ومساحة فاضية."),
    "online": ("⚪", "أونلاين.. على حسب النت والـ Ping",
               "الجهاز هيجيب فريمات كويسة، بس دي لعبة أونلاين؛ لو النت عندك مش ثابت أو البنج عالي، الأداء جوه الماتش هيحسسك إن فيه تأخير حتى لو الفريمات عالية."),
    "resolution": ("🟡➕", "مش على أقصى حاجة في الـ Resolution",
                   "على 1080p هتقيل وممكن تهنّج، بس لو نزلت الدقة لـ 768p أو 720p هتاخد تجربة أهدى وفريمات أحسن بكتير من غير ما تبوظ شكل اللعبة."),
    "driver": ("🟠➕", "حدّث التعريفات وفحص الـ DirectX",
               "المواصفات قريبة من المطلوب، بس أحياناً المشكلة بتكون في تعريف كارت الشاشة قديم أو مكتبات ناقصة؛ ظبّط التعريفات الأول وجرب قبل ما تحكم."),
    "vram": ("🟦", "رامات كارت الشاشة (VRAM) قليلة",
             "قوة الكارت كويسة بس الذاكرة بتاعته أقل من اللي اللعبة بتحبه؛ نزّل جودة الـ Textures وماتشغلش Ultra عشان ماتحصلش تقطيع مفاجئ وتهنيج."),
    "cpubound": ("⚫", "المعالج هو اللي ماسك الأداء",
                 "كارت الشاشة أقوى من المعالج بالنسبة للعبة دي؛ تنزيل الجرافيك مش هيرفع الفريمات كتير، وقفل البرامج اللي في الخلفية أفيد. وممكن ترفع الدقة بدون خسارة فريمات."),
}

NAMES = {"ram": "الرامات", "gpu": "كارت الشاشة", "cpu": "المعالج", "storage": "المساحة / نوع الهارد",
         "heat": "الحرارة", "vram": "رامات كارت الشاشة (VRAM)"}

RANK = {"no": 0, "tweakable": 1, "low": 2, "smooth": 3}
PRESET_ORDER = ("Low", "Medium", "High", "Ultra")
RES_ORDER = ("720p", "1080p", "1440p", "4K")
PRESET_LOAD = {"Low": 0.5, "Medium": 0.75, "High": 1.0, "Ultra": 1.4}      # حِمل الكارت
PRESET_CPU = {"Low": 1.1, "Medium": 1.05, "High": 1.0, "Ultra": 0.95}      # تأثير بسيط على المعالج
RES_PIX = {"720p": 0.444, "1080p": 1.0, "1440p": 1.778, "4K": 4.0}         # نسبة البيكسلات لـ 1080p
PRESET_VRAM = {"Low": 0.5, "Medium": 0.75, "High": 1.0, "Ultra": 1.3}
RES_VRAM = {"720p": 0.85, "1080p": 1.0, "1440p": 1.15, "4K": 1.45}

# كروت بنقترحها في الترقية (الاسم، الدرجة)
GPU_STEPS = (("GTX 1650", 85), ("RTX 2060", 140), ("RTX 3060", 160), ("RTX 4060", 170),
             ("RTX 4070", 240), ("RTX 4080", 330))
CPU_TARGET = 28  # قوة معالج حديث متوسط (Ryzen 5 5600 / i5-12400)


def _ratios(hw, game):
    mn, rc = game["min"], game["rec"]
    r = {
        "min": {"gpu": hw["gpu_score"] / max(mn["gpu"], 1), "cpu": hw["cpu_power"] / max(mn["cpu"], 1),
                "ram": hw["ram_total"] / max(mn["ram"], 1)},
        "rec": {"gpu": hw["gpu_score"] / max(rc["gpu"], 1), "cpu": hw["cpu_power"] / max(rc["cpu"], 1),
                "ram": hw["ram_total"] / max(rc["ram"], 1)},
    }
    storage = hw["disk_free"] / max(game["size"] * 1.15, 1)
    if hw["disk_type"] == "HDD" and (game["ssd"] or game["size"] > 40):
        storage *= 0.8
    r["rec"]["storage"] = storage
    return r


def _round5(x):
    return max(5, int(round(x / 5.0)) * 5)


def need_vram(game):
    """VRAM اللي اللعبة بتفضله (من المصدر لو موجود، وإلا تقدير من قوة الكارت الموصى)."""
    if game.get("vram"):
        return float(game["vram"])
    g = game["rec"]["gpu"]
    return 12 if g >= 260 else 8 if g >= 160 else 6 if g >= 110 else 4 if g >= 60 else 2


def _vram_known(hw):
    return bool(hw.get("gpu_vram")) and not hw.get("gpu_integrated")


def _vram_ok(hw, game, res, preset):
    if not _vram_known(hw):
        return True
    return hw["gpu_vram"] + 0.01 >= need_vram(game) * PRESET_VRAM[preset] * RES_VRAM[res]


def fps_at(hw, game, res, preset):
    rc = game["rec"]
    g = hw["gpu_score"] / max(rc["gpu"] * PRESET_LOAD[preset] * RES_PIX[res] ** 0.8, 1)
    c = hw["cpu_power"] * 1.15 * PRESET_CPU[preset] / max(rc["cpu"], 1)
    est = game.get("fps", 60) * (max(min(g, c), 0.05) ** 0.85)
    if not _vram_ok(hw, game, res, preset):
        est *= 0.55
    return max(8, min(300, est))


def fps_table(hw, game):
    """{دقة: {إعداد: فريمات}} — مقرّبة لأقرب 5."""
    return {r: {p: _round5(fps_at(hw, game, r, p)) for p in PRESET_ORDER} for r in RES_ORDER}


def pick_settings(table, res, target):
    """أعلى إعدادات توصّل للهدف. بيرجع (دقة، إعداد، وصلنا للهدف عند الدقة المطلوبة؟)."""
    order = RES_ORDER[:RES_ORDER.index(res) + 1][::-1]
    for r in order:
        for p in reversed(PRESET_ORDER):
            if table[r][p] >= target:
                return r, p, r == res
    floor = min(target, 30)  # لو الهدف بعيد: أقل حاجة قابلة للعب
    for r in order:
        if table[r]["Low"] >= floor:
            return r, "Low", False
    return "720p", "Low", False


def evaluate(hw, game, target_res="1080p", target_fps=60, advice=True):
    if target_res not in RES_PIX:
        target_res = "1080p"
    r = _ratios(hw, game)
    mn, rc = game["min"], game["rec"]
    rmin = min(r["min"].values())
    rrec = min(r["rec"]["gpu"], r["rec"]["cpu"], r["rec"]["ram"])
    table = fps_table(hw, game)
    bench = table[target_res]["High"]

    dx_fail = game.get("dx", 11) >= 12 and hw["gpu_score"] < 35
    if rmin < 0.6 or dx_fail:
        key = "no"
    elif rmin < 1.0:
        key = "tweakable"
    elif rrec < 0.7:
        key = "low"
    else:
        key = "smooth"

    res_, preset, reached = pick_settings(table, target_res, target_fps)
    v = table[res_][preset]
    lo, hi = _round5(v * 0.85), _round5(v * 1.15)
    if hi <= lo:
        hi = lo + 5

    reason, fps_text, note = "", None, ""
    if key == "no":
        weakest = min(r["min"], key=r["min"].get)
        reason = "كارت الشاشة (اللعبة محتاجة DirectX 12)" if dx_fail else NAMES[weakest]
    else:
        fps_text = f"{lo}–{hi}"
        if reached:
            note = f"✅ هتحقق هدفك ({target_fps} فريم) بدقة {res_}."
        elif v >= target_fps:
            note = f"🎯 عشان توصل {target_fps} فريم لازم تنزل الدقة لـ {res_} (إعدادات {preset})."
        else:
            note = f"🎯 {target_fps} فريم صعبة على جهازك؛ أقصى حاجة واقعية حوالي {v} فريم بدقة {res_}."
    icon, title, label, color, msg = STATUS[key]
    msg = msg.format(fps=fps_text, preset=preset, res=res_, reason=reason)
    settings = EXTRA["no"] if key == "no" else f"الدقة {res_}، الجرافيك {preset}." + EXTRA[key]

    # ---------- التنبيهات ----------
    flags = []
    heavy = rc["gpu"] >= 40
    if hw["is_laptop"] and key != "no" and heavy and (rrec < 1.6 or hw["gpu_integrated"]):
        flags.append("thermal")
    if key != "no" and (hw["ram_total"] < rc["ram"] or hw["ram_avail"] < mn["ram"] * 0.8):
        flags.append("ram")
    if key != "no" and (hw["disk_free"] < game["size"] * 1.15 or (hw["disk_type"] == "HDD" and (game["ssd"] or game["size"] > 40))):
        flags.append("storage")
    if game.get("online"):
        flags.append("online")
    if key in ("low", "tweakable") and r["rec"]["gpu"] < 0.9:
        flags.append("resolution")
    age = driver_age_days(hw)
    if key != "no" and 0.8 <= rmin <= 1.3 and (age is None or age > 365):
        flags.append("driver")
    need_v = need_vram(game)
    if key != "no" and _vram_known(hw) and hw["gpu_vram"] < need_v:
        flags.append("vram")
    g_high = r["rec"]["gpu"]
    c_high = hw["cpu_power"] * 1.15 / max(rc["cpu"], 1)
    if key != "no" and c_high < g_high * 0.8 and c_high < 1.5:
        flags.append("cpubound")

    # ---------- مكتشف الخنقة + العدادات ----------
    comps = {"gpu": r["rec"]["gpu"], "cpu": r["rec"]["cpu"], "ram": r["rec"]["ram"], "storage": r["rec"]["storage"]}
    vram_ratio = None
    if _vram_known(hw):
        vram_ratio = hw["gpu_vram"] / need_v
        comps["vram"] = vram_ratio
    if "thermal" in flags:
        comps["heat"] = 0.95
    worst = min(comps, key=comps.get)
    if comps[worst] >= 1.5:
        bottleneck = "مفيش خنقة واضحة، جهازك مرتاح مع اللعبة دي 👌"
    else:
        bottleneck = f"الخنقة الأساسية: {NAMES[worst]}"
        if worst == "ram":
            bottleneck += f" (عندك {hw['ram_total']:g} GB واللعبة بتفضّل {rc['ram']:g} GB)"
        elif worst == "gpu":
            bottleneck += f" ({hw['gpu_name']})"
        elif worst == "cpu":
            bottleneck += f" ({hw['cpu_name']})"
        elif worst == "storage":
            bottleneck += f" (فاضل {hw['disk_free']} GB واللعبة حوالي {game['size']:g} GB)"
        elif worst == "vram":
            bottleneck += f" (كارتك {hw['gpu_vram']:g} GB واللعبة بتفضّل حوالي {need_v:g} GB)"

    need_disk = round(game["size"] * 1.15)
    meters = [
        {"key": "gpu", "name": "كارت الشاشة", "have": hw["gpu_score"], "min": mn["gpu"], "rec": rc["gpu"],
         "unit": "", "rmin": r["min"]["gpu"], "rrec": r["rec"]["gpu"]},
        {"key": "cpu", "name": "المعالج", "have": hw["cpu_power"], "min": mn["cpu"], "rec": rc["cpu"],
         "unit": "", "rmin": r["min"]["cpu"], "rrec": r["rec"]["cpu"]},
        {"key": "ram", "name": "الرامات", "have": hw["ram_total"], "min": mn["ram"], "rec": rc["ram"],
         "unit": "GB", "rmin": r["min"]["ram"], "rrec": r["rec"]["ram"]},
        {"key": "storage", "name": "المساحة", "have": hw["disk_free"], "min": None, "rec": need_disk,
         "unit": "GB", "rmin": r["rec"]["storage"], "rrec": r["rec"]["storage"]},
    ]
    if vram_ratio is not None:
        meters.append({"key": "vram", "name": "رامات الكارت", "have": hw["gpu_vram"], "min": None, "rec": need_v,
                       "unit": "GB", "rmin": vram_ratio, "rrec": vram_ratio})
    for m in meters:
        m["level"] = "ok" if m["rrec"] >= 1 else "warn" if m["rmin"] >= 1 else "bad"

    out = {
        "status": key, "emoji": icon, "title": f"{icon} {title}", "label": title, "color": color,
        "message": msg, "fps": fps_text, "settings": settings, "bottleneck": bottleneck,
        "flags": [{"key": k, "emoji": FLAGS[k][0], "title": FLAGS[k][1], "text": FLAGS[k][2]} for k in flags],
        "ratios": r, "res": res_, "preset": preset, "target_res": target_res, "target_fps": target_fps,
        "target_note": note, "table": None if key == "no" else table, "bench": bench, "meters": meters,
        "upgrades": [],
    }
    if advice and (key != "smooth" or (not reached and key != "no")):
        out["upgrades"] = _upgrades(hw, game, out, target_res, target_fps)
    return out


def _upgrades(hw, game, base, res, fps):
    """بيجرّب ترقيات افتراضية ويقولك أنهي واحدة بتفرق فعلاً."""
    out = []

    def add(key, icon, title, r2):
        up = RANK[r2["status"]] - RANK[base["status"]]
        gain = r2["bench"] / max(base["bench"], 1)
        if up > 0 or gain >= 1.25:
            out.append({"key": key, "title": f"{icon} {title}", "_s": (up, gain),
                        "text": f"{base['label']} ← {r2['label']}، والفريمات من حوالي {base['bench']} لحوالي {r2['bench']} (بدقة {res} High)."})

    def ev(**chg):
        return evaluate({**hw, **chg}, game, res, fps, advice=False)

    want = 16 if hw["ram_total"] < 16 else 32 if hw["ram_total"] < 32 and game["rec"]["ram"] > 16 else None
    if want:
        add("ram", "🧮", f"ارفع الرامات لـ {want} GB",
            ev(ram_total=want, ram_avail=max(hw["ram_avail"], want * 0.6)))

    cands = []
    for name, sc in GPU_STEPS:
        if sc >= hw["gpu_score"] * 1.3:
            cands.append((name, ev(gpu_score=sc, gpu_integrated=False, gpu_vram=None)))
    if cands:
        name, r2 = next((c for c in cands if c[1]["status"] == "smooth"), cands[-1])
        add("gpu", "🎮", f"كارت شاشة زي {name} أو أقوى", r2)

    if hw["cpu_power"] < CPU_TARGET * 0.8:
        add("cpu", "🧠", "معالج أحدث (زي Ryzen 5 5600 أو Core i5-12400)", ev(cpu_power=CPU_TARGET))

    if hw["disk_type"] == "HDD" and any(f["key"] == "storage" for f in base["flags"]):
        out.append({"key": "ssd", "title": "💾 حط اللعبة على SSD", "_s": (0, 1.0),
                    "text": "الفريمات مش هتتغير كتير، لكن التحميل ودخول المراحل هيبقوا أسرع والتقطيع هيقل."})

    out.sort(key=lambda x: x["_s"], reverse=True)
    for o in out:
        o.pop("_s")
    return out[:3]


def report_text(hw, game, res):
    """تقرير نصي جاهز للنسخ والمشاركة."""
    L = [f"🎮 {game['name']} — {res['title']}",
         f"الجهاز: {hw['device']}", f"المعالج: {hw['cpu_name']}",
         f"كارت الشاشة: {hw['gpu_name']}", f"الرامات: {hw['ram_total']:g} GB",
         f"التخزين: {hw['disk_type']} • فاضل {hw['disk_free']} GB"]
    if res["fps"]:
        L.append(f"الفريمات المتوقعة: {res['fps']} FPS ({res['res']} • {res['preset']})")
    if res["target_note"]:
        L.append(res["target_note"])
    L.append(f"🔎 {res['bottleneck']}")
    for u in res["upgrades"]:
        L.append(f"{u['title']}: {u['text']}")
    L.append("— اتعمل بـ CanItRun")
    return "\n".join(L)
