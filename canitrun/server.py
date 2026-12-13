"""واجهة ويب محلية: سيرفر على 127.0.0.1 + نافذة تطبيق (Edge/Chrome)."""
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import boost, hardware, online
from .engine import evaluate
from .games_db import names
from .storage import cache_set, get_setting, set_setting

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
TOKEN = secrets.token_urlsafe(18)
ST = {"hw": None, "scanning": False, "ping": 0.0, "err": ""}
LOCK = threading.Lock()


def scan_bg():
    def w():
        ST["scanning"], ST["err"] = True, ""
        try:
            ST["hw"] = hardware.scan()
        except Exception as e:  # noqa: BLE001
            ST["err"] = str(e)
        ST["scanning"] = False
    threading.Thread(target=w, daemon=True).start()


def api_check(b):
    q = (b.get("query") or "").strip()
    if not ST["hw"]:
        raise ValueError("الجهاز لسه بيتفحص، استنى ثواني")
    if not q:
        raise ValueError("اكتب اسم اللعبة")
    try:
        game, src = online.resolve_game(q, get_setting("rawg_key", ""))
    except online.Ambiguous as e:
        return 409, {"error": "قصدك أنهي لعبة؟", "choices": e.choices}
    except LookupError as e:
        return 404, {"error": "مش لاقي متطلبات اللعبة دي في المصادر المتاحة", "detail": str(e), "paste": True}
    hardware.refresh_ram(ST["hw"])
    return 200, {"game": game, "source": src, "result": evaluate(ST["hw"], game), "hw": ST["hw"]}


def api_paste(b):
    try:
        g = online.from_pasted((b.get("name") or "").strip() or "لعبة مخصصة", b.get("text") or "", "",
                               b.get("size") or None, bool(b.get("ssd")), bool(b.get("online")))
    except LookupError:
        raise ValueError("النص مفيهوش متطلبات واضحة (Processor / Memory / Graphics)") from None
    cache_set(g["name"], g)
    return 200, {"game": g, "source": "paste", "result": evaluate(ST["hw"], g), "hw": ST["hw"]} if ST["hw"] else (400, {"error": "الجهاز لسه بيتفحص"})


def api_boost(b):
    apps = boost.find_background()
    closed = boost.close_apps(apps) if b.get("close") else 0
    perf = boost.set_high_performance()
    if ST["hw"]:
        hardware.refresh_ram(ST["hw"])
    return 200, {"closed": closed, "perf": perf, "hw": ST["hw"]}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj=None, raw=None, ctype="application/json; charset=utf-8"):
        body = raw if raw is not None else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def do_GET(self):
        if not self._ok():
            return self._send(403, {"error": "host"})
        path = self.path.split("?")[0]
        if path == "/":
            f = ROOT / "web" / "index.html"
            if not f.exists():
                return self._send(500, {"error": "web/index.html مش موجود"})
            return self._send(200, raw=f.read_bytes(), ctype="text/html; charset=utf-8")
        if self.headers.get("X-Token") != TOKEN:
            return self._send(403, {"error": "token"})
        if path == "/api/state":
            ST["ping"] = time.time()
            return self._send(200, {"hw": ST["hw"], "scanning": ST["scanning"], "err": ST["err"], "games": names(),
                                    "rawg": bool(get_setting("rawg_key", "")), "bg": [[n, mb] for n, mb, _ in boost.find_background()]})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self._ok() or self.headers.get("X-Token") != TOKEN:
            return self._send(403, {"error": "forbidden"})
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 200_000)
            b = json.loads(self.rfile.read(n) or b"{}")
            p = self.path.split("?")[0]
            if p == "/api/check":
                code, out = api_check(b)
            elif p == "/api/paste":
                code, out = api_paste(b)
            elif p == "/api/boost":
                code, out = api_boost(b)
            elif p == "/api/rescan":
                scan_bg()
                code, out = 200, {"ok": True}
            elif p == "/api/settings":
                set_setting("rawg_key", str(b.get("rawg_key", "")).strip()[:64])
                code, out = 200, {"ok": True}
            elif p == "/api/quit":
                threading.Thread(target=lambda: os._exit(0), daemon=True).start()
                code, out = 200, {"ok": True}
            else:
                code, out = 404, {"error": "not found"}
            self._send(code, out)
        except ValueError as e:
            self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            self._send(500, {"error": f"خطأ غير متوقع: {e}"})


def _open_window(url):
    pf = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    for sub in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for base in pf:
            exe = os.path.join(base, sub) if base else ""
            if exe and os.path.exists(exe):
                subprocess.Popen([exe, f"--app={url}", "--window-size=1180,820"])
                return
    webbrowser.open(url)


def run():
    srv = None
    for port in (47770, 0):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), H)
            break
        except OSError:
            continue
    scan_bg()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={TOKEN}"

    def watchdog():  # بيقفل البرنامج لما النافذة تتقفل
        t0 = time.time()
        while True:
            time.sleep(3)
            if ST["ping"] and time.time() - ST["ping"] > 25 or not ST["ping"] and time.time() - t0 > 90:
                os._exit(0)
    threading.Thread(target=watchdog, daemon=True).start()
    _open_window(url)
    srv.serve_forever()
