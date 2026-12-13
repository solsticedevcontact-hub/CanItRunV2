"""إعدادات وكاش محلي في ~/.canitrun"""
import json
import time
from pathlib import Path

DIR = Path.home() / ".canitrun"
SETTINGS = DIR / "settings.json"
CACHE = DIR / "cache.json"
TTL = 30 * 24 * 3600  # الكاش صالح 30 يوم


def _load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(path, data):
    try:
        DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def get_setting(key, default=""):
    return _load(SETTINGS).get(key, default)


def set_setting(key, value):
    d = _load(SETTINGS)
    d[key] = value
    _save(SETTINGS, d)


def cache_get(query):
    item = _load(CACHE).get(query.strip().lower())
    if item and time.time() - item.get("ts", 0) < TTL:
        return item["game"]
    return None


def cache_set(query, game):
    d = _load(CACHE)
    d[query.strip().lower()] = {"ts": time.time(), "game": game}
    _save(CACHE, d)
