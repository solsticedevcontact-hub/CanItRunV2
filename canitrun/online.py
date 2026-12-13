"""بحث تلقائي عن متطلبات أي لعبة عبر Steam Store API، مع كاش محلي."""
import difflib
import html
import json
import re
import urllib.parse
import urllib.request

from .games_db import find_local
from .gpu_db import gpu_score
from .storage import cache_get, cache_set

UA = {"User-Agent": "Mozilla/5.0 CanItRun/1.0"}


class OnlineError(Exception):
    """مشكلة اتصال (النت فاصل أو المصدر مش بيرد)."""


def _get(url, timeout=8):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        raise OnlineError(str(e)) from e


# ---------- تحليل نص المتطلبات ----------
def _text(raw):
    raw = re.sub(r"<br\s*/?>|</li>|</p>", "\n", raw or "", flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", "", raw))


def _num(pattern, text):
    m = re.search(pattern, text, re.I)
    if not m:
        return None
    v = float(m.group(1))
    unit = m.group(2).lower()
    return v / 1024 if unit == "mb" else v * 1024 if unit == "tb" else v


def _split(s):
    return [p for p in re.split(r"\s+or\s+|/|,|\||;|\sأو\s", s, flags=re.I) if p.strip()]


def _one_cpu(p):
    p = p.lower()
    m = re.search(r"i([3579])[\s-]*(\d{4,5})?", p)
    if m and "core" in p or m and re.search(r"\bi[3579]-", p):
        base = {"3": 8, "5": 12, "7": 16, "9": 22}[m.group(1)]
        if m.group(2):
            gen = int(m.group(2)[:-3])
            base *= 0.75 if gen <= 3 else 0.85 if gen <= 5 else 1.0 if gen <= 9 else 1.15
        return base
    m = re.search(r"ryzen\s*([3579])\s*(\d{4})?", p)
    if m:
        base = {"3": 9, "5": 14, "7": 18, "9": 24}[m.group(1)]
        if m.group(2):
            gen = int(m.group(2)[0])
            base *= 0.85 if gen == 1 else 0.95 if gen in (2, 3) else 1.1
        return base
    m = re.search(r"fx[-\s]*(\d)\d{3}", p)
    if m:
        return {"4": 9, "6": 11, "8": 13}.get(m.group(1), 11)
    if re.search(r"core\s*2|core2", p):
        return 6
    if re.search(r"pentium|celeron", p):
        return 5
    if "athlon" in p:
        return 7
    if re.search(r"quad", p):
        return 9
    if re.search(r"dual", p):
        return 6
    m = re.search(r"(\d(?:\.\d+)?)\s*ghz", p)
    return float(m.group(1)) * 3.5 if m else None


def _avg(vals):
    vals = [v for v in vals if v]
    return sum(vals) / len(vals) if vals else None


def parse_requirements(raw, default):
    """بيحوّل HTML المتطلبات لـ {ram, gpu, cpu} + معلومات إضافية. default للقيم الناقصة."""
    t = _text(raw)
    out = dict(default)
    est = False
    ram = _num(r"(?:memory|ram)[^:\n]*:\s*(\d+(?:\.\d+)?)\s*(gb|mb)", t)
    if ram:
        out["ram"] = ram
    else:
        est = True
    m = re.search(r"(?:graphics|video card|gpu|video)[^:\n]*:\s*(.+)", t, re.I)
    g = _avg([gpu_score(p) for p in _split(m.group(1))]) if m else None
    if g is None and m:
        vm = re.search(r"(\d+)\s*gb", m.group(1), re.I)  # مثال: "2 GB VRAM"
        g = min(60, int(vm.group(1)) * 18) if vm else None
    if g:
        out["gpu"] = round(g)
    else:
        est = True
    m = re.search(r"(?:processor|cpu)[^:\n]*:\s*(.+)", t, re.I)
    c = _avg([_one_cpu(p) for p in _split(m.group(1))]) if m else None
    if c:
        out["cpu"] = round(c, 1)
    else:
        est = True
    size = _num(r"(?:storage|hard drive|disk space|hdd|available space)[^:\n]*:\s*(\d+(?:\.\d+)?)\s*(gb|mb|tb)", t)
    dx = re.search(r"directx[^:\n]*:\s*(?:version\s*)?(\d+)", t, re.I)
    return out, {"size": size, "ssd": "ssd" in t.lower(), "dx": int(dx.group(1)) if dx else 11, "estimated": est}


class Ambiguous(LookupError):
    """أكتر من لعبة محتملة: لازم المستخدم يختار."""
    def __init__(self, choices):
        super().__init__("ambiguous")
        self.choices = choices


_BAD = re.compile(r"soundtrack|\bost\b|\bdlc\b|\bdemo\b|beta|playtest|dedicated server|\bsdk\b|\btools?\b|artbook|season pass|expansion pass|bundle|\bpack\b|upgrade|supporter", re.I)


def _tok(s):
    return re.findall(r"\w+", (s or "").lower())


def _score(q, title):
    a, b = " ".join(_tok(q)), " ".join(_tok(title))
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ta, tb = set(a.split()), set(b.split())
    r = difflib.SequenceMatcher(None, a, b).ratio()
    if ta <= tb:
        r = max(r, 0.4 + 0.5 * len(ta) / len(tb))
    return r


def _pick(query, titles):
    """بيرجع index أنسب عنوان، أو يرمي LookupError (مش لاقي) / Ambiguous (اختار إنت)."""
    allow_bad = bool(_BAD.search(query))
    sc = sorted(((_score(query, t), i) for i, t in enumerate(titles) if allow_bad or not _BAD.search(t or "")), reverse=True)
    if not sc or sc[0][0] < 0.62:
        raise LookupError("not found")
    best, second = sc[0], (sc[1][0] if len(sc) > 1 else 0)
    sub = set(_tok(query)) <= set(_tok(titles[best[1]]))
    if best[0] >= 0.99 or (best[0] >= 0.85 and second <= best[0] - 0.05) or (sub and second <= best[0] - 0.15):
        return best[1]
    raise Ambiguous([titles[i] for sc_, i in sc[:5] if sc_ >= 0.5])


# ---------- البحث في Steam ----------
def fetch_steam(query):
    q = urllib.parse.quote(query)
    res = _get(f"https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=us")
    items = res.get("items") or []
    if not items:
        raise LookupError("not found")
    items = [i for i in items if i.get("type", "app") == "app"] or items
    best = items[_pick(query, [i["name"] for i in items])]
    det = _get(f"https://store.steampowered.com/api/appdetails?appids={best['id']}&l=english")
    data = (det.get(str(best["id"])) or {}).get("data") or {}
    req = data.get("pc_requirements")
    if not isinstance(req, dict) or not req.get("minimum"):
        raise LookupError("no requirements")
    mn, mi = parse_requirements(req.get("minimum"), {"ram": 4, "gpu": 25, "cpu": 8})
    rc, ri = parse_requirements(req.get("recommended") or req["minimum"],
                                {"ram": max(8, mn["ram"]), "gpu": max(70, mn["gpu"] * 1.8), "cpu": max(14, mn["cpu"] * 1.4)})
    if not req.get("recommended"):  # مفيش Recommended: نقدّر من الـ Minimum
        rc = {"ram": max(8, mn["ram"] * 2 if mn["ram"] < 8 else mn["ram"]), "gpu": round(mn["gpu"] * 1.8),
              "cpu": round(mn["cpu"] * 1.4, 1)}
        ri["estimated"] = True
    cats = " ".join(c.get("description", "") for c in data.get("categories", []))
    return {
        "name": data.get("name", best["name"]), "min": mn, "rec": rc,
        "size": mi["size"] or ri["size"] or 30, "ssd": mi["ssd"] or ri["ssd"],
        "online": bool(re.search(r"online|mmo", cats, re.I)), "dx": max(mi["dx"], ri["dx"]),
        "fps": 60, "source": "steam", "v": 2, "estimated": mi["estimated"] or ri["estimated"],
    }


# ---------- مصادر تانية غير Steam ----------
D_MIN = {"ram": 4, "gpu": 25, "cpu": 8}


def _build(name, mn_txt, rc_txt, source, size=None, ssd=False, online=False):
    """بيبني لعبة من نص متطلبات (من أي مصدر) بنفس شكل قاعدة البيانات."""
    mn, mi = parse_requirements(mn_txt, D_MIN)
    if rc_txt:
        rc, ri = parse_requirements(rc_txt, {"ram": max(8, mn["ram"]), "gpu": max(70, mn["gpu"] * 1.8), "cpu": max(14, mn["cpu"] * 1.4)})
    else:
        rc = {"ram": max(8, mn["ram"] * 2 if mn["ram"] < 8 else mn["ram"]), "gpu": round(mn["gpu"] * 1.8), "cpu": round(mn["cpu"] * 1.4, 1)}
        ri = {"size": None, "ssd": False, "dx": 11, "estimated": True}
    return {"name": name, "min": mn, "rec": rc, "size": size or mi["size"] or ri["size"] or 30,
            "ssd": ssd or mi["ssd"] or ri["ssd"], "online": online, "dx": max(mi["dx"], ri["dx"]), "fps": 60,
            "source": source, "v": 2, "estimated": mi["estimated"] or ri["estimated"]}


def split_blocks(text):
    """بيفصل نص فيه Minimum وRecommended مع بعض."""
    t = text or ""
    m = re.search(r"recommended|الموصى|المطلوب للأداء", t, re.I)
    return (t[:m.start()], t[m.start():]) if m else (t, "")


def from_pasted(name, text, rec_text="", size=None, ssd=False, online=False):
    mn_txt, rc_txt = (text, rec_text) if rec_text else split_blocks(text)
    if not re.search(r"(memory|ram|graphics|processor|cpu|video)", mn_txt, re.I):
        raise LookupError("no requirements")
    return _build(name, mn_txt, rc_txt, "paste", size, ssd, online)


def fetch_gog(query):
    """GOG (أفضل جهد: شكل الـ API ممكن يتغير)."""
    q = urllib.parse.quote(query)
    cat = _get(f"https://catalog.gog.com/v1/catalog?limit=5&query=like%3A{q}&productType=in%3Agame")
    items = cat.get("products") or []
    if not items:
        raise LookupError("not found")
    best = items[_pick(query, [i.get("title") or "" for i in items])]
    det = _get(f"https://api.gog.com/v2/games/{best['id']}?locale=en-US")
    texts = {}
    for osr in (det.get("_embedded") or {}).get("supportedOperatingSystems") or []:
        if "windows" not in json.dumps(osr.get("operatingSystem") or {}).lower():
            continue
        for sr in osr.get("systemRequirements") or []:
            lines = [f"{r.get('name', '')}: {r.get('description', '')}" for r in sr.get("requirements") or []]
            texts[str(sr.get("type", "")).lower()] = "\n".join(lines)
    mn = texts.get("minimum")
    if not mn:
        raise LookupError("no requirements")
    return _build(best.get("title") or query, mn, texts.get("recommended"), "gog")


def fetch_rawg(query, key):
    """RAWG (بيحتاج مفتاح مجاني من rawg.io/apidocs)."""
    q = urllib.parse.quote(query)
    res = _get(f"https://api.rawg.io/api/games?key={key}&search={q}&page_size=5")
    items = res.get("results") or []
    if not items:
        raise LookupError("not found")
    best = items[_pick(query, [i["name"] for i in items])]
    det = _get(f"https://api.rawg.io/api/games/{best['id']}?key={key}")
    for pl in det.get("platforms") or []:
        if (pl.get("platform") or {}).get("slug") == "pc" and (pl.get("requirements") or {}).get("minimum"):
            rq = pl["requirements"]
            return _build(det.get("name", best["name"]), rq["minimum"], rq.get("recommended"), "rawg")
    raise LookupError("no requirements")


def resolve_game(query, rawg_key=""):
    """محلي ← كاش ← Steam ← GOG ← RAWG. بيرجع (game, مصدر) أو يرمي LookupError فيها الأخطاء."""
    g = find_local(query)
    if g:
        return g, "local"
    g = cache_get(query)
    if g and g.get("v") == 2:  # كاش قديم (مطابقة غلط) بيتتجاهل
        return g, g.get("source", "cache")
    srcs = [("steam", fetch_steam), ("gog", fetch_gog)]
    if rawg_key:
        srcs.append(("rawg", lambda q: fetch_rawg(q, rawg_key)))
    errs = []
    for name, fn in srcs:
        try:
            g = fn(query)
            cache_set(query, g)
            return g, name
        except Ambiguous:
            raise
        except (LookupError, OnlineError) as e:
            errs.append(f"{name}: {e}")
    raise LookupError(" | ".join(errs))
