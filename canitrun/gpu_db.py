"""درجات أداء تقريبية لكروت الشاشة (الأعلى = أقوى). GTX 1060 ≈ 95."""
import re

NV = {
    "rtx 5090": 480, "rtx 5080": 400, "rtx 5070 ti": 350, "rtx 5070": 300,
    "rtx 4090": 400, "rtx 4080": 330, "rtx 4070 ti": 280, "rtx 4070": 240,
    "rtx 4060 ti": 200, "rtx 4060": 170, "rtx 3090": 300, "rtx 3080": 260,
    "rtx 3070 ti": 235, "rtx 3070": 220, "rtx 3060 ti": 200, "rtx 3060": 160,
    "rtx 3050": 110, "rtx 2080 ti": 220, "rtx 2080": 190, "rtx 2070": 170,
    "rtx 2060": 140, "gtx 1660 ti": 125, "gtx 1660": 115, "gtx 1650": 85,
    "gtx 1080 ti": 175, "gtx 1080": 150, "gtx 1070 ti": 138, "gtx 1070": 125,
    "gtx 1060": 95, "gtx 1050 ti": 62, "gtx 1050": 52, "gtx 980 ti": 120,
    "gtx 980": 95, "gtx 970": 80, "gtx 960": 55, "gtx 950": 45, "gtx 780": 62,
    "gtx 770": 52, "gtx 760": 42, "gtx 750 ti": 32, "gtx 750": 28, "gtx 660": 35,
    "gtx 650": 20, "gt 1030": 28, "gt 730": 10, "gt 710": 6, "gt 640": 10,
    "mx 130": 12, "mx 150": 25, "mx 230": 20, "mx 250": 30, "mx 330": 33,
    "mx 350": 35, "mx 450": 45, "mx 550": 50,
}
AMD = {
    "rx 7900 xtx": 340, "rx 7900 xt": 310, "rx 7800 xt": 260, "rx 7700 xt": 235,
    "rx 7600": 160, "rx 6950 xt": 300, "rx 6900 xt": 285, "rx 6800 xt": 265,
    "rx 6800": 250, "rx 6750 xt": 215, "rx 6700 xt": 210, "rx 6650 xt": 175,
    "rx 6600 xt": 170, "rx 6600": 150, "rx 6500 xt": 80, "rx 6400": 60,
    "rx 5700 xt": 175, "rx 5700": 160, "rx 5600 xt": 140, "rx 5500 xt": 105,
    "rx 590": 110, "rx 580": 95, "rx 570": 85, "rx 560": 50, "rx 550": 40,
    "rx 480": 90, "rx 470": 75, "rx 460": 50, "r9 390": 100, "r9 290": 90,
    "r9 380": 75, "r7 370": 55, "r7 260": 35, "r7 250": 25,
}
# أسماء بتتدور عليها كنص جوه الاسم (الأطول الأول)
SUBSTR = {
    "arc b580": 200, "arc a770": 180, "arc a750": 165, "arc a580": 140,
    "arc a380": 70, "arc graphics": 55, "iris xe": 40, "iris plus": 28,
    "iris pro": 22, "uhd graphics 770": 30, "uhd graphics 750": 28,
    "uhd graphics 730": 26, "uhd graphics 630": 20, "uhd graphics 620": 17,
    "uhd graphics 610": 12, "uhd graphics": 18, "hd graphics 630": 18,
    "hd graphics 620": 15, "hd graphics 530": 14, "hd graphics 520": 13,
    "hd graphics 4600": 10, "hd graphics 4000": 7, "hd graphics 3000": 4,
    "hd graphics 2000": 3, "hd graphics": 8, "radeon 780m": 85, "radeon 680m": 70,
    "radeon 660m": 50, "radeon 610m": 25, "vega 11": 35, "vega 10": 32,
    "vega 8": 28, "vega 7": 26, "vega 6": 24, "vega 3": 14,
    "radeon graphics": 40, "940mx": 30, "930mx": 22, "920mx": 18, "840m": 25,
    "intel graphics": 30,
}
_SUB_ORDER = sorted(SUBSTR, key=len, reverse=True)
_RX = re.compile(r"\b(rtx|gtx|gt|mx|rx|r9|r7)\s*-?(\d{3,4})(?:\s*(ti|xtx|xt|gre))?\b(?:\s*(super))?")


def normalize(name):
    return re.sub(r"\((tm|r)\)", "", (name or "").lower()).strip()


def gpu_score(name):
    """بيرجع درجة الكارت أو None لو مش معروف."""
    n = normalize(name)
    if not n:
        return None
    for key in _SUB_ORDER:
        if key in n:
            return SUBSTR[key]
    m = _RX.search(n)
    if m:
        series, num, suffix, sup = m.groups()
        table = AMD if series in ("rx", "r9", "r7") else NV
        base = f"{series} {num}"
        score = table.get(f"{base} {suffix}") if suffix else None
        if score is None:
            score = table.get(base)
        if score is not None:
            if sup:
                score *= 1.08
            if "laptop" in n or "max-q" in n or "mobile" in n:
                score *= 0.8
            return round(score)
    return None


def is_integrated(name):
    n = normalize(name)
    if re.search(r"\b(rtx|gtx|gt|mx|rx)\s*-?\d", n) or re.search(r"arc\s*[ab]\d", n):
        return False
    return any(k in n for k in ("intel", "uhd", "iris", "hd graphics", "vega", "radeon graphics", "radeon(tm)")) \
        or bool(re.search(r"radeon\s*\d{3}m", n))
