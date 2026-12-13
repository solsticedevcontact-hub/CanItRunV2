"""إعدادات وكاش وسجل وألعاب مخصصة في ~/.canitrun"""
import json
import time
from pathlib import Path

DIR = Path.home() / ".canitrun"
SETTINGS = DIR / "settings.json"
CACHE = DIR / "cache.json"
CUSTOM = DIR / "custom_games.json"
HISTORY = DIR / "history.json"
TTL = 30 * 24 * 3600  # الكاش صالح 30 يوم


def _load(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save(path, data):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def get_setting(key, default=""):
    return _load(SETTINGS).get(key, default)


def set_setting(key, value):
    d = _load(SETTINGS)
    d[key] = value
    _save(SETTINGS, d)


# ---------- كاش البحث الأونلاين ----------
def cache_get(query):
    item = _load(CACHE).get(query.strip().lower())
    if item and time.time() - item.get("ts", 0) < TTL:
        return item["game"]
    return None


def cache_set(query, game):
    d = _load(CACHE)
    d[query.strip().lower()] = {"ts": time.time(), "game": game}
    _save(CACHE, d)


# ---------- آخر الألعاب اللي اتفحصت ----------
def history_get():
    items = _load(HISTORY).get("items", [])
    return items if isinstance(items, list) else []


def history_add(name, limit=12):
    items = [n for n in history_get() if n != name]
    items.insert(0, name)
    _save(HISTORY, {"items": items[:limit]})


# ---------- ألعاب المستخدم ----------
def custom_all():
    return _load(CUSTOM)


def custom_add(game):
    d = custom_all()
    d[game["name"]] = game
    _save(CUSTOM, d)


def custom_remove(name):
    d = custom_all()
    if d.pop(name, None) is not None:
        _save(CUSTOM, d)
