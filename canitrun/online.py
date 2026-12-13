"""مصادر متطلبات الألعاب: Steam + PCGamingWiki (بيغطي Epic / GOG / Battle.net وألعاب برا Steam) + لصق نص + كاش."""
import difflib
import html
import json
import re
import urllib.parse
import urllib.request

from .games_db import find_local
from .gpu_db import gpu_score
from .storage import cache_get, cache_set

UA = {"User-Agent": "Mozilla/5.0 CanItRun/2.0"}
PCGW_API = "https://www.pcgamingwiki.com/w/api.php"
DEF_MIN = {"ram": 4, "gpu": 25, "cpu": 8}


class OnlineError(Exception):
    """مشكلة اتصال (النت فاصل أو المصدر مش بيرد)."""


def _get(url, timeout=8):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        raise OnlineError(str(e)) from e


def fetch_image(url):
    """بيجيب صورة الغلاف (bytes) أو None."""
    if not url:
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=8) as r:
            return r.read(3_000_000)
    except Exception:
        return None


# ---------- تحليل نص المتطلبات ----------
def _text(raw):
    raw = re.sub(r"<br\s*/?>|</li>|</p>|</tr>", "\n", raw or "", flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", "", raw))


def _num(pattern, text):
    m = re.search(pattern, text, re.I | re.M)
    if not m:
        return None
    v = float(m.group(1))
    unit = m.group(2).lower()
    return v / 1024 if unit == "mb" else v * 1024 if unit == "tb" else v


def _split(s):
    return [p for p in re.split(r"\s+or\s+|/|,|\||;|\sأو\s", s, flags=re.I) if p.strip()]


def _vram(s):
    m = (re.search(r"(\d+(?:\.\d+)?)\s*gb\s*(?:of\s*)?(?:v?ram|video|dedicated)", s, re.I)
         or re.search(r"v?ram[^0-9\n]{0,12}(\d+(?:\.\d+)?)\s*gb", s, re.I))
    return float(m.group(1)) if m else None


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


_L = r"^[\s\-•*·]*"  # بداية السطر (مع احتمال علامة نقطة)


def parse_requirements(raw, default):
    """بيحوّل نص/HTML المتطلبات لـ {ram, gpu, cpu} + معلومات إضافية. default للقيم الناقصة."""
    t = _text(raw)
    out = dict(default)
    est = False
    ram = _num(_L + r"(?:system\s+|physical\s+)?(?:memory|ram)[^:\n]*:\s*(\d+(?:\.\d+)?)\s*(gb|mb)", t)
    if ram:
        out["ram"] = ram
    else:
        est = True
    m = re.search(_L + r"(?:graphics(?:\s+card)?|video\s+card|gpu|graphics\s+processor)[^:\n]*:\s*(.+)", t, re.I | re.M)
    g = _avg([gpu_score(p) for p in _split(m.group(1))]) if m else None
    vram = _vram(m.group(1)) if m else None
    if g is None and m:
        vm = re.search(r"(\d+)\s*gb", m.group(1), re.I)  # مثال: "2 GB VRAM"
        g = min(60, int(vm.group(1)) * 18) if vm else None
    if g:
        out["gpu"] = round(g)
    else:
        est = True
    m = re.search(_L + r"(?:processor|cpu)[^:\n]*:\s*(.+)", t, re.I | re.M)
    c = _avg([_one_cpu(p) for p in _split(m.group(1))]) if m else None
    if c:
        out["cpu"] = round(c, 1)
    else:
        est = True
    size = _num(_L + r"(?:storage|hard\s+drive|hard\s+disk|disk\s+space|hdd|ssd|available\s+space|free\s+space|install(?:ed|ation)?\s+size)[^:\n]*:\s*(\d+(?:\.\d+)?)\s*(gb|mb|tb)", t)
    dx = re.search(r"directx[^:\n]*:\s*(?:version\s*)?(\d+)", t, re.I)
    return out, {"size": size, "ssd": "ssd" in t.lower(), "dx": int(dx.group(1)) if dx else 11,
                 "estimated": est, "vram": vram}


def _assemble(name, mn_raw, rc_raw, source, online=False, image=None):
    """بيبني قاموس اللعبة من نص الحد الأدنى والموصى به (الموصى ممكن يكون ناقص)."""
    mn, mi = parse_requirements(mn_raw, DEF_MIN)
    if rc_raw and rc_raw.strip():
        rc, ri = parse_requirements(rc_raw, {"ram": max(8, mn["ram"]), "gpu": max(70, mn["gpu"] * 1.8),
                                             "cpu": max(14, mn["cpu"] * 1.4)})
    else:  # مفيش Recommended: نقدّر من الـ Minimum
        rc = {"ram": max(8, mn["ram"] * 2 if mn["ram"] < 8 else mn["ram"]), "gpu": round(mn["gpu"] * 1.8),
              "cpu": round(mn["cpu"] * 1.4, 1)}
        ri = {"size": None, "ssd": False, "dx": 11, "estimated": True, "vram": None}
    for k in rc:  # الموصى به مينفعش يكون أقل من الأدنى
        rc[k] = max(rc[k], mn[k])
    return {
        "name": name, "min": mn, "rec": rc, "size": mi["size"] or ri["size"] or 30,
        "ssd": mi["ssd"] or ri["ssd"], "online": online, "dx": max(mi["dx"], ri["dx"]), "fps": 60,
        "source": source, "estimated": mi["estimated"] or ri["estimated"],
        "vram": ri.get("vram") or mi.get("vram"), "image": image,
    }


def parse_pasted(name, text):
    """متطلبات منسوخة بإيدك من أي موقع (Epic, GOG, Ubisoft, الموقع الرسمي...)."""
    if not (name or "").strip() or not (text or "").strip():
        raise ValueError("الاسم والمتطلبات مطلوبين")
    t = _text(text)
    marks = list(re.finditer(r"^[^\w\n]*(minimum|recommended)\b", t, re.I | re.M))
    mn_t, rc_t = t, ""
    kinds = [(m.group(1).lower(), m.start()) for m in marks]
    if kinds:
        bounds = [p for _, p in kinds] + [len(t)]
        parts = {}
        for i, (kind, _) in enumerate(kinds):
            parts.setdefault(kind, t[bounds[i]:bounds[i + 1]])
        mn_t, rc_t = parts.get("minimum", ""), parts.get("recommended", "")
        if not mn_t:  # فيه Recommended بس
            mn_t, rc_t = rc_t, ""
    g = _assemble(name.strip(), mn_t, rc_t, "custom", online=bool(re.search(r"online|multiplayer", t, re.I)))
    return g


# ---------- Steam ----------
_JUNK_NAME = re.compile(r"soundtrack|\bost\b|\bdlc\b|art\s*book|dedicated server|\bdemo\b|playtest|season pass|"
                        r"expansion pass|bundle|upgrade|artbook", re.I)


def _steam_appid(query):
    m = re.search(r"store\.steampowered\.com/app/(\d+)", query) or re.match(r"\s*appid\s*[:=]?\s*(\d+)\s*$", query, re.I)
    return int(m.group(1)) if m else None


def steam_candidates(query):
    q = urllib.parse.quote(query)
    res = _get(f"https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=us")
    items = [i for i in (res.get("items") or []) if i.get("type", "app") == "app"]
    if not _JUNK_NAME.search(query):
        items = [i for i in items if not _JUNK_NAME.search(i.get("name", ""))] or items

    def score(i):
        n = i["name"].lower()
        return difflib.SequenceMatcher(None, query.lower(), n).ratio() + (0.15 if n.startswith(query.lower()) else 0)
    return sorted(items, key=score, reverse=True)


def _steam_details(appid, fallback_name=""):
    det = _get(f"https://store.steampowered.com/api/appdetails?appids={appid}&l=english")
    data = (det.get(str(appid)) or {}).get("data") or {}
    req = data.get("pc_requirements")
    if not isinstance(req, dict) or not req.get("minimum"):
        return None
    cats = " ".join(c.get("description", "") for c in data.get("categories", []))
    g = _assemble(data.get("name", fallback_name), req.get("minimum"), req.get("recommended"), "steam",
                  online=bool(re.search(r"online|mmo", cats, re.I)), image=data.get("header_image"))
    return g


def fetch_steam(query):
    appid = _steam_appid(query)
    if appid:
        g = _steam_details(appid)
        if g:
            return g
        raise LookupError("no requirements")
    for item in steam_candidates(query)[:3]:  # لو الأولى DLC أو من غير متطلبات نجرّب اللي بعدها
        g = _steam_details(item["id"], item["name"])
        if g:
            return g
    raise LookupError("not found")


# ---------- PCGamingWiki (ألعاب برا Steam) ----------
def _template_blocks(wt, name="system requirements"):
    out, low, i = [], wt.lower(), 0
    key = "{{" + name
    while True:
        i = low.find(key, i)
        if i < 0:
            break
        depth, j = 0, i
        while j < len(wt) - 1:
            two = wt[j:j + 2]
            if two == "{{":
                depth += 1
                j += 2
            elif two == "}}":
                depth -= 1
                j += 2
                if depth == 0:
                    break
            else:
                j += 1
        if depth != 0:
            break
        out.append(wt[i + 2:j - 2])
        i = j
    return out


def _wiki_clean(v):
    v = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", v, flags=re.S | re.I)
    v = re.sub(r"<br\s*/?>", " / ", v, flags=re.I)
    for _ in range(3):
        v = re.sub(r"\{\{[^{}]*\}\}", "", v)
    v = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", v)
    v = re.sub(r"<[^>]+>|'''?", "", v)
    return re.sub(r"\s+", " ", html.unescape(v)).strip()


def _params(block):
    parts, depth, cur, i = [], 0, "", 0
    while i < len(block):
        two = block[i:i + 2]
        if two in ("{{", "[["):
            depth += 1
            cur += two
            i += 2
            continue
        if two in ("}}", "]]"):
            depth -= 1
            cur += two
            i += 2
            continue
        if block[i] == "|" and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += block[i]
        i += 1
    parts.append(cur)
    d = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            d[k.strip().lower()] = _wiki_clean(v)
    return d


def _bare_unit(v):
    return v + " GB" if re.fullmatch(r"\d+(?:\.\d+)?", v or "") else v


def _pcgw_text(d, pre):
    """بيحوّل حقول قالب PCGamingWiki لنص بنفس شكل Steam عشان نستخدم نفس المحلل."""
    L = []
    if d.get(pre + "ram"):
        L.append(f"Memory: {_bare_unit(d[pre + 'ram'])}")
    cpus = [d.get(pre + k) for k in ("cpu", "cpu2") if d.get(pre + k)]
    if cpus:
        L.append("Processor: " + " / ".join(cpus))
    gpus = [d.get(pre + k) for k in ("gpu", "gpu2", "gpu3") if d.get(pre + k)]
    if gpus:
        g = "Graphics: " + " / ".join(gpus)
        if d.get(pre + "vram"):
            g += f" ({_bare_unit(d[pre + 'vram'])} VRAM)"
        L.append(g)
    if d.get(pre + "hd"):
        L.append(f"Storage: {_bare_unit(d[pre + 'hd'])}")
    if d.get(pre + "other"):
        L.append(f"Additional Notes: {d[pre + 'other']}")
    if d.get(pre + "dx"):
        L.append(f"DirectX: Version {d[pre + 'dx']}")
    return "\n".join(L)


def parse_pcgw_wikitext(title, wt):
    """بيرجع لعبة من wikitext صفحة PCGamingWiki أو None لو مفيش متطلبات."""
    blocks = [_params(b) for b in _template_blocks(wt)]
    blocks = [b for b in blocks if b.get("minram") or b.get("mincpu") or b.get("mingpu")]
    if not blocks:
        return None
    d = next((b for b in blocks if "windows" in b.get("osfamily", "windows").lower()), blocks[0])
    mn, rc = _pcgw_text(d, "min"), _pcgw_text(d, "rec")
    return _assemble(title, mn, rc, "pcgw", online=bool(re.search(r"online|multiplayer", wt[:6000], re.I)))


def fetch_pcgw(query):
    q = urllib.parse.quote(query)
    res = _get(f"{PCGW_API}?action=query&list=search&srsearch={q}&srlimit=6&srnamespace=0&format=json")
    titles = [h["title"] for h in (res.get("query", {}).get("search") or [])]
    titles.sort(key=lambda t: -difflib.SequenceMatcher(None, query.lower(), t.lower()).ratio())
    for title in titles[:3]:
        if difflib.SequenceMatcher(None, query.lower(), title.lower()).ratio() < 0.4:
            continue
        page = _get(f"{PCGW_API}?action=parse&page={urllib.parse.quote(title)}&prop=wikitext&redirects=1&format=json")
        wt = ((page.get("parse") or {}).get("wikitext") or {}).get("*", "")
        g = parse_pcgw_wikitext((page.get("parse") or {}).get("title", title), wt)
        if g:
            return g
    raise LookupError("not found")


# ---------- التجميع ----------
def resolve_game(query):
    """محلي ← كاش ← Steam ← PCGamingWiki. بيرجع (game, مصدر)."""
    g = find_local(query)
    if g:
        return g, "local"
    g = cache_get(query)
    if g:
        return g, "cache"
    sources = (fetch_steam,) if _steam_appid(query) else (fetch_steam, fetch_pcgw)
    net_err = None
    for fn in sources:
        try:
            g = fn(query)
        except LookupError:
            continue
        except OnlineError as e:
            net_err = e
            continue
        cache_set(query, g)
        return g, g["source"]
    if net_err:
        raise net_err
    raise LookupError("not found")
