"""الواجهة (Dark Mode) بالمصري - customtkinter."""
import io
import os
import queue
import threading
import webbrowser
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from . import APP_NAME_AR, DISCORD_URL, __version__, boost, games_db, hardware, storage
from .engine import PRESET_ORDER, RANK, RES_ORDER, evaluate, report_text
from .online import OnlineError, fetch_image, parse_pasted, resolve_game
from .share import make_card

FONT = "Segoe UI"
BG, CARD, TILE, MUTED = "#0f1115", "#181b22", "#1f232c", "#8b93a7"
LEVEL = {"ok": "#22c55e", "warn": "#eab308", "bad": "#ef4444"}
SOURCE_TXT = {
    "local": "قاعدة البيانات المحلية", "cache": "الكاش المحلي (من بحث سابق)",
    "steam": "Steam (بحث أونلاين)", "pcgw": "PCGamingWiki (بحث أونلاين — بيغطي Epic وGOG وألعاب برا Steam)",
    "custom": "لعبة أضفتها بإيدك",
}
TAB_CHECK, TAB_LIB = "🔍 افحص لعبة", "🏆 أنسب الألعاب لجهازك"
FPS_VALUES = ["30", "60", "120", "144"]
FILTERS = {"الكل": None, "🟢": "smooth", "🟡": "low", "🟠": "tweakable", "🔴": "no"}


def f(size, bold=False):
    return ctk.CTkFont(family=FONT, size=size, weight="bold" if bold else "normal")


def clear(widget):
    for c in widget.winfo_children():
        c.destroy()


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title(f"{APP_NAME_AR}  •  CanItRun v{__version__}")
        self.geometry("1000x820")
        self.minsize(820, 620)
        self.configure(fg_color=BG)
        self.hw = None
        self.last = None          # (game, result, source)
        self.lib_rows = []
        self._drives = {}
        self._img = None
        self.q = queue.Queue()
        self._build()
        self._bg(hardware.scan, self._scan_done)
        self.after(100, self._poll)

    # ---------- شغل الخلفية بدون تهنيج ----------
    def _bg(self, fn, done):
        def run():
            try:
                res = ("ok", fn())
            except Exception as e:  # noqa
                res = ("err", e)
            self.q.put((done, res))
        threading.Thread(target=run, daemon=True).start()

    def _poll(self):
        try:
            while True:
                done, res = self.q.get_nowait()
                done(*res)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    # ---------- بناء الواجهة ----------
    def _card(self, parent):
        c = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16)
        c.pack(fill="x", padx=18, pady=8)
        return c

    def _lbl(self, parent, size, bold=False, color=None):
        lb = ctk.CTkLabel(parent, text="", font=f(size, bold), anchor="e", justify="right", wraplength=900,
                          text_color=color)
        lb.pack(fill="x", padx=16, pady=2)
        return lb

    def _build(self):
        root = ctk.CTkScrollableFrame(self, fg_color=BG)
        root.pack(fill="both", expand=True)

        head = ctk.CTkFrame(root, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(14, 4))
        ctk.CTkButton(head, text="سيرفر الديسكورد 💬", width=150, fg_color="#5865f2", hover_color="#4752c4",
                      font=f(14, True), command=lambda: webbrowser.open(DISCORD_URL)).pack(side="left")
        box = ctk.CTkFrame(head, fg_color="transparent")
        box.pack(side="right")
        ctk.CTkLabel(box, text=f"🎮 {APP_NAME_AR}", font=f(30, True), anchor="e").pack(anchor="e")
        ctk.CTkLabel(box, text="اعرف جهازك يشغّل أي لعبة ولا لأ، من غير وجع دماغ", font=f(14), text_color=MUTED,
                     anchor="e").pack(anchor="e")

        # --- لوحة الجهاز ---
        dev = self._card(root)
        ctk.CTkLabel(dev, text="جهازك", font=f(18, True), anchor="e").pack(fill="x", padx=16, pady=(12, 0))
        grid = ctk.CTkFrame(dev, fg_color="transparent")
        grid.pack(fill="x", padx=12, pady=8)
        grid.grid_columnconfigure((0, 1), weight=1)
        self.tiles = {}
        for i, (key, title) in enumerate((("device", "🖥️ الجهاز"), ("os", "🪟 النظام"), ("cpu", "🧠 المعالج"),
                                          ("ram", "🧮 الرامات"), ("gpu", "🎮 كارت الشاشة"), ("disk", "💾 التخزين"))):
            t = ctk.CTkFrame(grid, fg_color=TILE, corner_radius=12)
            t.grid(row=i // 2, column=1 - i % 2, sticky="nsew", padx=5, pady=5)
            ctk.CTkLabel(t, text=title, font=f(12), text_color=MUTED, anchor="e").pack(fill="x", padx=12, pady=(8, 0))
            v = ctk.CTkLabel(t, text="⏳ بفحص الجهاز...", font=f(14, True), anchor="e", justify="right", wraplength=400)
            v.pack(fill="x", padx=12, pady=(0, 8))
            self.tiles[key] = v

        # --- التبويبات ---
        self.seg = ctk.CTkSegmentedButton(root, values=[TAB_LIB, TAB_CHECK], command=self._switch, font=f(14, True))
        self.seg.pack(padx=18, pady=(6, 2))
        self.body = ctk.CTkFrame(root, fg_color="transparent")
        self.body.pack(fill="x")
        self._build_check_page()
        self._build_lib_page()
        self.seg.set(TAB_CHECK)
        self._switch(TAB_CHECK)

    def _switch(self, v):
        self.page_check.pack_forget()
        self.page_lib.pack_forget()
        (self.page_check if v == TAB_CHECK else self.page_lib).pack(fill="x")

    # ---------- صفحة فحص لعبة ----------
    def _build_check_page(self):
        p = self.page_check = ctk.CTkFrame(self.body, fg_color="transparent")

        pick = self._card(p)
        ctk.CTkLabel(pick, text="عايز تلعب إيه؟", font=f(18, True), anchor="e").pack(fill="x", padx=16, pady=(12, 4))
        row = ctk.CTkFrame(pick, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 6))
        self.btn = ctk.CTkButton(row, text="افحص 🔍", width=120, height=38, font=f(15, True), command=self.check)
        self.btn.pack(side="left", padx=4)
        self.entry = ctk.CTkEntry(row, placeholder_text="اسم أي لعبة (Steam / Epic / GOG...) أو رابط Steam",
                                  height=38, font=f(14), justify="right")
        self.entry.pack(side="left", fill="x", expand=True, padx=4)
        self.entry.bind("<Return>", lambda e: self.check())
        self.combo = ctk.CTkComboBox(row, values=games_db.names(), width=230, height=38, font=f(14), justify="right",
                                     command=lambda v: self.check(v))
        self.combo.set("اختيار سريع من القايمة")
        self.combo.pack(side="left", padx=4)

        opts = ctk.CTkFrame(pick, fg_color="transparent")
        opts.pack(fill="x", padx=12, pady=(0, 6))
        self.opt_res = ctk.CTkOptionMenu(opts, values=list(RES_ORDER), width=90, command=self._on_target)
        self.opt_res.set(storage.get_setting("res", "1080p"))
        self.opt_fps = ctk.CTkOptionMenu(opts, values=FPS_VALUES, width=80, command=self._on_target)
        self.opt_fps.set(str(storage.get_setting("fps", "60")))
        self.opt_drive = ctk.CTkOptionMenu(opts, values=["⏳"], width=190, command=self._on_drive)
        for w, txt in ((self.opt_res, "الدقة المطلوبة"), (self.opt_fps, "الفريمات المطلوبة"),
                       (self.opt_drive, "هتتسطب على")):
            ctk.CTkLabel(opts, text=txt, font=f(12), text_color=MUTED).pack(side="right", padx=(10, 2))
            w.pack(side="right", padx=(2, 10))

        opts2 = ctk.CTkFrame(pick, fg_color="transparent")
        opts2.pack(fill="x", padx=12, pady=(0, 12))
        ctk.CTkButton(opts2, text="➕ أضف لعبة بإيدك (الصق المتطلبات)", height=32, fg_color=TILE,
                      hover_color="#2a2f3a", font=f(13), command=self.add_game_dialog).pack(side="right", padx=4)
        self.recent = ctk.CTkOptionMenu(opts2, values=["—"], width=170, height=32, command=self._recent_pick)
        self.recent.set("🕘 آخر اللي فحصته")
        self.recent.pack(side="right", padx=4)
        self._refresh_recent()

        # --- النتيجة ---
        self.res = ctk.CTkFrame(p, fg_color=CARD, corner_radius=16, border_width=2, border_color=CARD)
        self.res.pack(fill="x", padx=18, pady=8)
        self.r_title = ctk.CTkLabel(self.res, text="اختار لعبة واضغط افحص 👆", font=f(24, True), anchor="e")
        self.r_title.pack(fill="x", padx=16, pady=(14, 4))
        self.img_box = ctk.CTkFrame(self.res, fg_color="transparent")
        self.img_box.pack(fill="x", padx=16)
        self.r_msg = self._lbl(self.res, 15)
        self.r_fps = self._lbl(self.res, 17, True)
        self.r_tg = self._lbl(self.res, 14)
        self.r_bn = self._lbl(self.res, 14)
        self.r_set = self._lbl(self.res, 14, color=MUTED)
        self.r_src = self._lbl(self.res, 12, color=MUTED)

        self.meters = ctk.CTkFrame(self.res, fg_color=TILE, corner_radius=12)
        self.tbl_box = ctk.CTkFrame(self.res, fg_color=TILE, corner_radius=12)
        self.upg_box = ctk.CTkFrame(self.res, fg_color="transparent")
        self.flags = ctk.CTkFrame(self.res, fg_color="transparent")
        for w in (self.meters, self.tbl_box, self.upg_box, self.flags):
            w.pack(fill="x", padx=12, pady=(4, 6))

        # --- أزرار ---
        act = self._card(p)
        r = ctk.CTkFrame(act, fg_color="transparent")
        r.pack(fill="x", padx=12, pady=12)
        ctk.CTkButton(r, text="⚡ جهّز الجهاز للعبة", height=38, font=f(14, True), fg_color="#16a34a",
                      hover_color="#15803d", command=self.boost).pack(side="right", padx=4)
        ctk.CTkButton(r, text="🖼️ كارت المشاركة", height=38, font=f(14, True), command=self.share).pack(side="right", padx=4)
        ctk.CTkButton(r, text="📋 انسخ التقرير", height=38, font=f(14, True), fg_color=TILE, hover_color="#2a2f3a",
                      command=self.copy_report).pack(side="right", padx=4)
        self.channel = ctk.CTkEntry(r, placeholder_text="اسم قناتك (للكارت)", width=180, height=38, justify="right")
        self.channel.pack(side="right", padx=4)
        saved = storage.get_setting("channel")
        if saved:
            self.channel.insert(0, saved)

    # ---------- صفحة أنسب الألعاب ----------
    def _build_lib_page(self):
        p = self.page_lib = ctk.CTkFrame(self.body, fg_color="transparent")
        top = self._card(p)
        ctk.CTkLabel(top, text="كل الألعاب مترتبة حسب مناسبتها لجهازك", font=f(18, True), anchor="e").pack(
            fill="x", padx=16, pady=(12, 0))
        self.lib_sum = ctk.CTkLabel(top, text="⏳ استنى فحص الجهاز...", font=f(13), text_color=MUTED, anchor="e")
        self.lib_sum.pack(fill="x", padx=16, pady=(2, 6))
        row = ctk.CTkFrame(top, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 12))
        self.lib_filter = ctk.CTkSegmentedButton(row, values=list(FILTERS), command=lambda v: self._draw_library())
        self.lib_filter.set("الكل")
        self.lib_filter.pack(side="left", padx=4)
        self.lib_q = ctk.CTkEntry(row, placeholder_text="ابحث في القايمة...", height=32, justify="right")
        self.lib_q.pack(side="right", fill="x", expand=True, padx=4)
        self.lib_q.bind("<KeyRelease>", lambda e: self._draw_library())
        self.lib_list = ctk.CTkFrame(p, fg_color="transparent")
        self.lib_list.pack(fill="x", padx=18)

    def _refresh_library(self):
        if not self.hw:
            return
        rows = []
        for g in games_db.all_games().values():
            rows.append((g, evaluate(self.hw, g, self.target_res(), self.target_fps(), advice=False)))
        rows.sort(key=lambda x: (-RANK[x[1]["status"]], -x[1]["bench"]))
        self.lib_rows = rows
        cnt = {k: sum(1 for _, r in rows if r["status"] == k) for k in RANK}
        self.lib_sum.configure(text=f"🟢 {cnt['smooth']} زي الفل  •  🟡 {cnt['low']} بالعافية  •  "
                                    f"🟠 {cnt['tweakable']} فيها أمل  •  🔴 {cnt['no']} انسى  "
                                    f"(بدقة {self.target_res()} و{self.target_fps()} فريم)")
        self._draw_library()

    def _draw_library(self):
        clear(self.lib_list)
        want = FILTERS.get(self.lib_filter.get())
        q = self.lib_q.get().strip().lower()
        shown = 0
        for g, r in self.lib_rows:
            if (want and r["status"] != want) or (q and q not in g["name"].lower()):
                continue
            fps = f"{r['fps']} FPS" if r["fps"] else "مش هتشتغل"
            ctk.CTkButton(self.lib_list, text=f"{r['emoji']}   {g['name']}    •    {fps}", anchor="e", height=36,
                          fg_color=CARD, hover_color="#2a2f3a", font=f(14),
                          command=lambda n=g["name"]: self._lib_pick(n)).pack(fill="x", pady=2)
            shown += 1
        if not shown:
            ctk.CTkLabel(self.lib_list, text="مفيش نتايج 🤷", text_color=MUTED, font=f(14)).pack(pady=20)

    def _lib_pick(self, name):
        self.seg.set(TAB_CHECK)
        self._switch(TAB_CHECK)
        self.entry.delete(0, "end")
        self.entry.insert(0, name)
        self.check(name)

    # ---------- إعدادات الهدف والدرايف ----------
    def target_res(self):
        return self.opt_res.get()

    def target_fps(self):
        try:
            return int(self.opt_fps.get())
        except ValueError:
            return 60

    def _on_target(self, _=None):
        storage.set_setting("res", self.target_res())
        storage.set_setting("fps", self.target_fps())
        if self.hw:
            self._refresh_library()
            if self.last:
                self._render(self.last[0], self.last[2])

    def _on_drive(self, label):
        if self.hw and label in self._drives:
            hardware.set_install_drive(self.hw, self._drives[label])
            self._disk_tile()
            self._on_target()

    def _refresh_recent(self):
        items = storage.history_get()
        self.recent.configure(values=items or ["—"])

    def _recent_pick(self, v):
        self.recent.set("🕘 آخر اللي فحصته")
        if v != "—":
            self.entry.delete(0, "end")
            self.entry.insert(0, v)
            self.check(v)

    # ---------- فحص الجهاز ----------
    def _scan_done(self, status, hw):
        if status == "err":
            for t in self.tiles.values():
                t.configure(text="مقدرتش أفحص الجهاز 😕")
            return
        self.hw = hw
        vram = f" • {hw['gpu_vram']:g} GB" if hw["gpu_vram"] and not hw["gpu_integrated"] else " • مدمج (بيشارك الرامات)" if hw["gpu_integrated"] else ""
        self.tiles["device"].configure(text=hw["device"] + (" (لابتوب)" if hw["is_laptop"] else ""))
        self.tiles["os"].configure(text=hw["os"])
        self.tiles["cpu"].configure(text=f"{hw['cpu_name']}\n{hw['cores']} أنوية / {hw['threads']} خيوط")
        self.tiles["gpu"].configure(text=f"{hw['gpu_name']}{vram}")
        self._ram_tile()
        self._disk_tile()
        self._drives = {f"{d['mount']}  (فاضل {d['free']} GB)": d["mount"] for d in hw.get("drives", [])}
        if self._drives:
            self.opt_drive.configure(values=list(self._drives))
            cur = next((k for k, m in self._drives.items() if m.lower() == hw["install_drive"].lower()),
                       next(iter(self._drives)))
            self.opt_drive.set(cur)
        self._refresh_library()

    def _ram_tile(self):
        self.tiles["ram"].configure(text=f"{self.hw['ram_total']:g} GB (المتاح دلوقتي {self.hw['ram_avail']:g} GB)")

    def _disk_tile(self):
        hw = self.hw
        self.tiles["disk"].configure(text=f"{hw['disk_type']} • فاضل {hw['disk_free']} GB من {hw['disk_total']} GB ({hw['install_drive']})")

    # ---------- فحص لعبة ----------
    def check(self, name=None):
        if not self.hw:
            messagebox.showinfo(APP_NAME_AR, "استنى ثواني لحد ما أخلص فحص الجهاز ⏳")
            return
        name = (name or self.entry.get()).strip()
        if not name:
            c = self.combo.get().strip()
            name = c if c in games_db.names() else ""
        if not name:
            messagebox.showinfo(APP_NAME_AR, "اختار لعبة من القايمة أو اكتب اسمها الأول 🎮")
            return
        self.btn.configure(state="disabled", text="بدوّر... ⏳")
        self._show_msg("بدوّر على متطلبات اللعبة (Steam ثم PCGamingWiki)... ⏳", MUTED)
        self._bg(lambda: resolve_game(name), self._check_done)

    def _show_msg(self, text, color):
        self.r_title.configure(text=text, text_color=color)
        self.res.configure(border_color=CARD)
        for w in (self.r_msg, self.r_fps, self.r_tg, self.r_bn, self.r_set, self.r_src):
            w.configure(text="")
        for w in (self.img_box, self.meters, self.tbl_box, self.upg_box, self.flags):
            clear(w)

    def _check_done(self, status, payload):
        self.btn.configure(state="normal", text="افحص 🔍")
        if status == "err":
            if isinstance(payload, OnlineError):
                self._show_msg("📡 النت فاصل أو المصدر مش بيرد", "#f97316")
                self.r_msg.configure(text="مقدرتش أوصل لمتطلبات اللعبة دلوقتي. شيك على الاتصال وجرّب تاني، "
                                          "أو اختار لعبة من القايمة المحلية.")
            elif isinstance(payload, LookupError):
                self._show_msg("🤷 ملقيتش متطلبات واضحة للعبة دي", "#f97316")
                self.r_msg.configure(text="جرّب تكتب الاسم بالإنجليزي، أو الصق رابط Steam، أو دوس "
                                          "«➕ أضف لعبة بإيدك» وانسخ متطلباتها من أي موقع (Epic, GOG, الموقع الرسمي).")
            else:
                self._show_msg("حصلت مشكلة غير متوقعة 😕", "#ef4444")
                self.r_msg.configure(text=str(payload))
            return
        game, src = payload
        storage.history_add(game["name"])
        self._refresh_recent()
        self._render(game, "custom" if game.get("source") == "custom" else src, fetch_img=True)

    def _render(self, game, src, fetch_img=False):
        res = evaluate(self.hw, game, self.target_res(), self.target_fps())
        self.last = (game, res, src)
        self.res.configure(border_color=res["color"])
        self.r_title.configure(text=f"{res['title']}  —  {game['name']}", text_color=res["color"])
        self.r_msg.configure(text=res["message"])
        self.r_fps.configure(text=f"🎯 الفريمات المتوقعة: {res['fps']} FPS  ({res['res']} • {res['preset']})" if res["fps"] else "")
        self.r_tg.configure(text=res["target_note"])
        self.r_bn.configure(text=f"🔎 {res['bottleneck']}")
        self.r_set.configure(text=f"⚙️ أفضل إعدادات: {res['settings']}")
        note = f"المصدر: {SOURCE_TXT.get(src, src)}"
        if game.get("estimated"):
            note += "  •  ⚠️ بعض المتطلبات اتقدّرت لأن المصدر مكانش واضح، اعتبر النتيجة تقريبية"
        if self.hw and not self.hw.get("gpu_known", True):
            note += "  •  ⚠️ كارت الشاشة مش معروف عندي، قدّرت أداءه بشكل متحفّظ"
        self.r_src.configure(text=note)
        self._draw_meters(res)
        self._draw_table(res)
        self._draw_upgrades(res)
        self._draw_flags(res)
        if fetch_img:
            clear(self.img_box)
            url = game.get("image")
            if url:
                self._bg(lambda: fetch_image(url), lambda s, d, n=game["name"]: self._img_done(s, d, n))

    def _img_done(self, status, data, name):
        if status != "ok" or not data or not self.last or self.last[0]["name"] != name:
            return
        try:
            im = Image.open(io.BytesIO(data)).convert("RGB")
            w = 300
            self._img = ctk.CTkImage(light_image=im, dark_image=im, size=(w, int(w * im.height / im.width)))
            clear(self.img_box)
            ctk.CTkLabel(self.img_box, text="", image=self._img).pack(pady=(4, 6))
        except Exception:  # noqa
            pass

    def _draw_meters(self, res):
        clear(self.meters)
        ctk.CTkLabel(self.meters, text="📏 جهازك قصاد المتطلبات", font=f(15, True), anchor="e").pack(
            fill="x", padx=14, pady=(10, 2))
        for m in res["meters"]:
            u = f" {m['unit']}" if m["unit"] else ""
            parts = [f"عندك {m['have']:g}{u}"]
            if m["min"] is not None:
                parts.append(f"الأدنى {m['min']:g}")
            parts.append(f"{'المطلوب' if m['min'] is None else 'الموصى'} {m['rec']:g}{u}")
            row = ctk.CTkFrame(self.meters, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=3)
            ctk.CTkLabel(row, text=m["name"], width=100, anchor="e", font=f(13, True)).pack(side="right")
            ctk.CTkLabel(row, text="  •  ".join(parts), width=330, anchor="w", font=f(12),
                         text_color=MUTED).pack(side="left")
            bar = ctk.CTkProgressBar(row, height=10, progress_color=LEVEL[m["level"]])
            bar.set(max(0.03, min(m["rrec"] / 1.5, 1.0)))
            bar.pack(side="right", fill="x", expand=True, padx=10)
        ctk.CTkFrame(self.meters, height=6, fg_color="transparent").pack()

    def _draw_table(self, res):
        clear(self.tbl_box)
        ctk.CTkLabel(self.tbl_box, text="📊 الفريمات المتوقعة حسب الدقة والإعدادات", font=f(15, True),
                     anchor="e").pack(fill="x", padx=14, pady=(10, 4))
        if not res["table"]:
            ctk.CTkLabel(self.tbl_box, text="مفيش جدول لأن الجهاز مش هيشغّل اللعبة دي.", font=f(13),
                         text_color=MUTED, anchor="e").pack(fill="x", padx=14, pady=(0, 10))
            return
        g = ctk.CTkFrame(self.tbl_box, fg_color="transparent")
        g.pack(fill="x", padx=10, pady=(0, 10))
        g.grid_columnconfigure(tuple(range(5)), weight=1)
        for c, p in enumerate(PRESET_ORDER, start=1):
            ctk.CTkLabel(g, text=p, font=f(12, True), text_color=MUTED).grid(row=0, column=c, padx=2, pady=2)
        for r, rn in enumerate(RES_ORDER, start=1):
            ctk.CTkLabel(g, text=rn, font=f(13, True)).grid(row=r, column=0, padx=4, pady=2)
            for c, p in enumerate(PRESET_ORDER, start=1):
                v = res["table"][rn][p]
                col = "#22c55e" if v >= 60 else "#eab308" if v >= 30 else "#ef4444"
                star = " ★" if (rn, p) == (res["res"], res["preset"]) else ""
                ctk.CTkLabel(g, text=f"{v}{star}", fg_color=col, text_color="#0f1115", corner_radius=8,
                             font=f(13, True), height=28).grid(row=r, column=c, sticky="nsew", padx=2, pady=2)
        ctk.CTkLabel(self.tbl_box, text="★ = الإعداد اللي بنرشحهولك حسب هدفك", font=f(11), text_color=MUTED,
                     anchor="e").pack(fill="x", padx=14, pady=(0, 8))

    def _draw_upgrades(self, res):
        clear(self.upg_box)
        if not res["upgrades"]:
            return
        ctk.CTkLabel(self.upg_box, text="🛠️ إيه اللي يرفع الأداء فعلاً؟", font=f(15, True), anchor="e").pack(
            fill="x", padx=4, pady=(4, 0))
        for u in res["upgrades"]:
            b = ctk.CTkFrame(self.upg_box, fg_color=TILE, corner_radius=12)
            b.pack(fill="x", pady=4)
            ctk.CTkLabel(b, text=u["title"], font=f(14, True), anchor="e").pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(b, text=u["text"], font=f(13), anchor="e", justify="right", wraplength=860,
                         text_color="#cbd5e1").pack(fill="x", padx=12, pady=(0, 8))

    def _draw_flags(self, res):
        clear(self.flags)
        for fl in res["flags"]:
            box = ctk.CTkFrame(self.flags, fg_color=TILE, corner_radius=12)
            box.pack(fill="x", pady=4)
            ctk.CTkLabel(box, text=f"{fl['emoji']} {fl['title']}", font=f(14, True), anchor="e").pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(box, text=fl["text"], font=f(13), anchor="e", justify="right", wraplength=860,
                         text_color="#cbd5e1").pack(fill="x", padx=12, pady=(0, 8))

    # ---------- إضافة لعبة بإيدك ----------
    def add_game_dialog(self):
        dlg = ctk.CTkToplevel(self)
        dlg.title("➕ أضف لعبة بإيدك")
        dlg.geometry("640x580")
        dlg.configure(fg_color=BG)
        dlg.transient(self)
        ctk.CTkLabel(dlg, text="اسم اللعبة", font=f(14, True), anchor="e").pack(fill="x", padx=18, pady=(16, 2))
        name = ctk.CTkEntry(dlg, height=36, justify="right", font=f(14))
        name.pack(fill="x", padx=18)
        ctk.CTkLabel(dlg, text="انسخ المتطلبات من أي موقع (Epic, GOG, Battle.net, الموقع الرسمي...) والصقها هنا زي ما هي. "
                               "لو فيها Minimum و Recommended هتتفصل لوحدها.",
                     font=f(12), text_color=MUTED, wraplength=600, justify="right", anchor="e").pack(
            fill="x", padx=18, pady=(12, 4))
        box = ctk.CTkTextbox(dlg, height=280, font=("Consolas", 13))
        box.pack(fill="x", padx=18)
        msg = ctk.CTkLabel(dlg, text="", font=f(13), text_color="#f97316", wraplength=600, justify="right", anchor="e")
        msg.pack(fill="x", padx=18, pady=6)

        def save():
            try:
                game = parse_pasted(name.get(), box.get("1.0", "end"))
            except ValueError as e:
                msg.configure(text=str(e))
                return
            game = games_db.add_custom(game)
            self.combo.configure(values=games_db.names())
            dlg.destroy()
            self._refresh_library()
            self.entry.delete(0, "end")
            self.entry.insert(0, game["name"])
            self.check(game["name"])

        ctk.CTkButton(dlg, text="حلّل واحفظ ✅", height=40, font=f(15, True), command=save).pack(pady=8)
        dlg.after(250, dlg.focus_force)

    # ---------- تجهيز الجهاز ----------
    def boost(self):
        apps = boost.find_background()
        close = False
        if apps:
            lst = "\n".join(f"• {n} (حوالي {mb} MB)" for n, mb, _ in apps)
            ans = messagebox.askyesnocancel(
                APP_NAME_AR, f"لقيت البرامج دي شغالة في الخلفية:\n\n{lst}\n\nأقفلهم؟\n\n"
                             "نعم = أقفلهم وأفضّي الرامات\nلا = أفضّي الرامات بس\nإلغاء = سيبني")
            if ans is None:
                return
            close = ans

        def work():
            closed = boost.close_apps(apps) if close else 0
            freed = boost.trim_memory()
            return closed, freed, boost.set_high_performance()

        self._bg(work, lambda s, r: self._boost_done(s, r))

    def _boost_done(self, status, res):
        if status == "err":
            messagebox.showerror(APP_NAME_AR, "معرفتش أجهّز الجهاز 😕")
            return
        closed, freed, perf = res
        if self.hw:
            hardware.refresh_ram(self.hw)
            self._ram_tile()
        messagebox.showinfo(APP_NAME_AR, f"تمام يا بطل ✅\n\n• برامج اتقفلت: {closed}\n• رامات اتفضّت: حوالي {freed} MB\n"
                                          f"• وضع الأداء العالي: {'اتفعّل' if perf else 'معرفتش أفعّله (جرّبه من إعدادات الطاقة)'}")

    # ---------- مشاركة ونسخ ----------
    def share(self):
        if not (self.hw and self.last):
            messagebox.showinfo(APP_NAME_AR, "افحص لعبة الأول وبعدين اعمل الكارت 🖼️")
            return
        ch = self.channel.get().strip()
        storage.set_setting("channel", ch)
        game, res, _ = self.last
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"CanItRun-{game['name']}.png".replace(":", ""),
                                            filetypes=[("PNG", "*.png")])
        if not path:
            return
        try:
            make_card(self.hw, game, res, ch, path)
            messagebox.showinfo(APP_NAME_AR, "الكارت جاهز ✅ ارفعه على ديسكورد أو الجروبات.")
            if os.name == "nt":
                os.startfile(os.path.dirname(path))  # noqa
        except Exception as e:  # noqa
            messagebox.showerror(APP_NAME_AR, f"معرفتش أعمل الكارت: {e}")

    def copy_report(self):
        if not (self.hw and self.last):
            messagebox.showinfo(APP_NAME_AR, "افحص لعبة الأول وبعدين انسخ التقرير 📋")
            return
        game, res, _ = self.last
        self.clipboard_clear()
        self.clipboard_append(report_text(self.hw, game, res))
        messagebox.showinfo(APP_NAME_AR, "التقرير اتنسخ ✅ الصقه في أي مكان.")
