"""محرك المقارنة: بيطابق مواصفات الجهاز مع متطلبات اللعبة ويطلع التقرير."""
from .hardware import driver_age_days

STATUS = {
    "smooth": ("🟢", "هتشتغل زي الفل", "Smooth", "#22c55e",
               "توكل على الله يا بطل، جهازك معدي المتطلبات، اللعبة هتشتغل معاك سالكة ومتوقع تجيب {fps} فريم على إعدادات {preset}.",
               "الجرافيك {preset}، الدقة 1080p. لو لقيت تمزيق في الصورة فعّل الـ VSync."),
    "low": ("🟡", "هتشتغل بالعافية", "Playable / Low", "#eab308",
            "هتمشي حالها بس على الحرف؛ متوقع تجيب حوالي {fps} فريم لو نزلت الدقة لـ 720p وقفلت الـ VSync وخليت الجرافيك Low.",
            "الجرافيك Low، الدقة 720p، VSync مقفول، وقفّل الظلال والـ Motion Blur."),
    "tweakable": ("🟠", "فيها أمل بسيط", "Tweakable", "#f97316",
                  "المواصفات أقل شوية، بس فيه أمل لو ركبت ملفات تحسين أداء أو قللت الإعدادات لأقصى حاجة؛ ممكن تفتح معاك بس استعد لـ drops.",
                  "كل الإعدادات على أقل حاجة، الدقة 720p أو أقل (Render Scale حوالي 70%)، وقفّل أي برنامج في الخلفية."),
    "no": ("🔴", "انسى يا معلم", "Not Supported", "#ef4444",
           "بصراحة مش هتقضي، {reason} مش مساعدين وهتتعبك عالفاضي.",
           "مفيش إعدادات هتنقذ الموقف؛ جرّب لعبة أخف أو نسخة أقدم من اللعبة."),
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
}

NAMES = {"ram": "الرامات", "gpu": "كارت الشاشة", "cpu": "المعالج", "storage": "المساحة / نوع الهارد", "heat": "الحرارة"}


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


def evaluate(hw, game):
    r = _ratios(hw, game)
    rmin = min(r["min"].values())
    rrec = min(r["rec"]["gpu"], r["rec"]["cpu"], r["rec"]["ram"])
    limiting = min(r["rec"]["gpu"], r["rec"]["cpu"] * 1.15)
    est = max(8, min(300, game.get("fps", 60) * (max(limiting, 0.05) ** 0.85)))
    lo, hi = _round5(est * 0.85), _round5(est * 1.15)

    dx_fail = game.get("dx", 11) >= 12 and hw["gpu_score"] < 35
    if rmin < 0.6 or dx_fail:
        key = "no"
    elif rmin < 1.0:
        key = "tweakable"
    elif rrec < 0.7:
        key = "low"
    else:
        key = "smooth"

    reason, fps_text = "", None
    if key == "no":
        weakest = min(r["min"], key=r["min"].get)
        reason = "كارت الشاشة (اللعبة محتاجة DirectX 12)" if dx_fail else NAMES[weakest]
    else:
        if key == "low":
            hi = min(hi, 50)
            lo = min(lo, hi - 5)
        fps_text = f"{lo}–{hi}"
    preset = "Ultra/High" if rrec >= 2 else "High" if rrec >= 1.3 else "High/Medium"
    icon, title, label, color, msg, settings = STATUS[key]
    msg = msg.format(fps=fps_text, preset=preset, reason=reason)
    settings = settings.format(preset=preset)

    flags = []
    heavy = game["rec"]["gpu"] >= 40
    if hw["is_laptop"] and key != "no" and heavy and (rrec < 1.6 or hw["gpu_integrated"]):
        flags.append("thermal")
    if key != "no" and (hw["ram_total"] < game["rec"]["ram"] or hw["ram_avail"] < game["min"]["ram"] * 0.8):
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

    # مكتشف الخنقة
    comps = {"gpu": r["rec"]["gpu"], "cpu": r["rec"]["cpu"], "ram": r["rec"]["ram"], "storage": r["rec"]["storage"]}
    if "thermal" in flags:
        comps["heat"] = 0.95
    worst = min(comps, key=comps.get)
    if comps[worst] >= 1.5:
        bottleneck = "مفيش خنقة واضحة، جهازك مرتاح مع اللعبة دي 👌"
    else:
        bottleneck = f"الخنقة الأساسية: {NAMES[worst]}"
        if worst == "ram":
            bottleneck += f" (عندك {hw['ram_total']} GB واللعبة بتفضّل {game['rec']['ram']:g} GB)"
        elif worst == "gpu":
            bottleneck += f" ({hw['gpu_name']})"
        elif worst == "cpu":
            bottleneck += f" ({hw['cpu_name']})"
        elif worst == "storage":
            bottleneck += f" (فاضل {hw['disk_free']} GB واللعبة حوالي {game['size']:g} GB)"

    return {
        "status": key, "emoji": icon, "title": f"{icon} {title}", "label": title, "color": color,
        "message": msg, "fps": fps_text, "settings": settings, "bottleneck": bottleneck,
        "flags": [{"key": k, "emoji": FLAGS[k][0], "title": FLAGS[k][1], "text": FLAGS[k][2]} for k in flags],
        "ratios": r,
    }
