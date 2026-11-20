"""الواجهة (Dark Mode) بالمصري - customtkinter."""
import os
import queue
import threading
import webbrowser
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import APP_NAME_AR, DISCORD_URL, __version__, boost, games_db, hardware, storage
from .engine import evaluate
from .online import OnlineError, resolve_game
from .share import make_card

FONT = "Segoe UI"
BG, CARD, MUTED = "#0f1115", "#181b22", "#8b93a7"
SOURCE_TXT = {"local": "قاعدة البيانات المحلية", "cache": "الكاش المحلي (من بحث سابق)", "online": "Steam (بحث أونلاين)"}


def f(size, bold=False):
    return ctk.CTkFont(family=FONT, size=size, weight="bold" if bold else "normal")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title(f"{APP_NAME_AR}  •  CanItRun v{__version__}")
        self.geometry("1000x780")
        self.minsize(820, 620)
        self.configure(fg_color=BG)
        self.hw = None
        self.last = None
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
            t = ctk.CTkFrame(grid, fg_color="#1f232c", corner_radius=12)
            t.grid(row=i // 2, column=1 - i % 2, sticky="nsew", padx=5, pady=5)
            ctk.CTkLabel(t, text=title, font=f(12), text_color=MUTED, anchor="e").pack(fill="x", padx=12, pady=(8, 0))
            v = ctk.CTkLabel(t, text="⏳ بفحص الجهاز...", font=f(14, True), anchor="e", justify="right", wraplength=400)
            v.pack(fill="x", padx=12, pady=(0, 8))
            self.tiles[key] = v

        # --- اختيار اللعبة ---
        pick = self._card(root)
        ctk.CTkLabel(pick, text="عايز تلعب إيه؟", font=f(18, True), anchor="e").pack(fill="x", padx=16, pady=(12, 4))
        row = ctk.CTkFrame(pick, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 14))
        self.btn = ctk.CTkButton(row, text="افحص 🔍", width=120, height=38, font=f(15, True), command=self.check)
        self.btn.pack(side="left", padx=4)
        self.entry = ctk.CTkEntry(row, placeholder_text="أو اكتب اسم أي لعبة هنا...", height=38, font=f(14), justify="right")
        self.entry.pack(side="left", fill="x", expand=True, padx=4)
        self.entry.bind("<Return>", lambda e: self.check())
        self.combo = ctk.CTkComboBox(row, values=games_db.names(), width=230, height=38, font=f(14), justify="right")
        self.combo.set("اختيار سريع من القايمة")
        self.combo.pack(side="left", padx=4)

        # --- النتيجة ---
        self.res = ctk.CTkFrame(root, fg_color=CARD, corner_radius=16, border_width=2, border_color=CARD)
        self.res.pack(fill="x", padx=18, pady=8)
        self.r_title = ctk.CTkLabel(self.res, text="اختار لعبة واضغط افحص 👆", font=f(24, True), anchor="e")
        self.r_title.pack(fill="x", padx=16, pady=(14, 4))
        self.r_msg = self._lbl(self.res, 15)
        self.r_fps = self._lbl(self.res, 17, True)
        self.r_bn = self._lbl(self.res, 14)
        self.r_set = self._lbl(self.res, 14, color=MUTED)
        self.r_src = self._lbl(self.res, 12, color=MUTED)
        self.flags = ctk.CTkFrame(self.res, fg_color="transparent")
        self.flags.pack(fill="x", padx=12, pady=(4, 12))

        # --- أزرار ---
        act = self._card(root)
        r = ctk.CTkFrame(act, fg_color="transparent")
        r.pack(fill="x", padx=12, pady=12)
        ctk.CTkButton(r, text="⚡ جهّز الجهاز للعبة", height=38, font=f(14, True), fg_color="#16a34a",
                      hover_color="#15803d", command=self.boost).pack(side="right", padx=4)
        ctk.CTkButton(r, text="🖼️ كارت المشاركة", height=38, font=f(14, True), command=self.share).pack(side="right", padx=4)
        self.channel = ctk.CTkEntry(r, placeholder_text="اسم قناتك (للكارت)", width=200, height=38, justify="right")
        self.channel.pack(side="right", padx=4)
        saved = storage.get_setting("channel")
        if saved:
            self.channel.insert(0, saved)

    def _lbl(self, parent, size, bold=False, color=None):
        lb = ctk.CTkLabel(parent, text="", font=f(size, bold), anchor="e", justify="right", wraplength=900,
                          text_color=color)
        lb.pack(fill="x", padx=16, pady=2)
        return lb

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
        self.tiles["disk"].configure(text=f"{hw['disk_type']} • فاضل {hw['disk_free']} GB من {hw['disk_total']} GB")

    def _ram_tile(self):
        self.tiles["ram"].configure(text=f"{self.hw['ram_total']:g} GB (المتاح دلوقتي {self.hw['ram_avail']:g} GB)")

    # ---------- فحص لعبة ----------
    def check(self):
        if not self.hw:
            messagebox.showinfo(APP_NAME_AR, "استنى ثواني لحد ما أخلص فحص الجهاز ⏳")
            return
        name = self.entry.get().strip()
        if not name:
            c = self.combo.get().strip()
            name = c if c in games_db.GAMES else ""
        if not name:
            messagebox.showinfo(APP_NAME_AR, "اختار لعبة من القايمة أو اكتب اسمها الأول 🎮")
            return
        self.btn.configure(state="disabled", text="بدوّر... ⏳")
        self._show_msg("بدوّر على متطلبات اللعبة... ⏳", MUTED)
        self._bg(lambda: (lambda gs: (gs[0], gs[1], evaluate(self.hw, gs[0])))(resolve_game(name)), self._check_done)

    def _show_msg(self, text, color):
        self.r_title.configure(text=text, text_color=color)
        self.res.configure(border_color=CARD)
        for w in (self.r_msg, self.r_fps, self.r_bn, self.r_set, self.r_src):
            w.configure(text="")
        for w in self.flags.winfo_children():
            w.destroy()

    def _check_done(self, status, payload):
        self.btn.configure(state="normal", text="افحص 🔍")
        if status == "err":
            if isinstance(payload, OnlineError):
                self._show_msg("📡 النت فاصل أو المصدر مش بيرد", "#f97316")
                self.r_msg.configure(text="مقدرتش أوصل لمتطلبات اللعبة دلوقتي. شيك على الاتصال وجرّب تاني، "
                                          "أو اختار لعبة من القايمة المحلية.")
            elif isinstance(payload, LookupError):
                self._show_msg("🤷 ملقيتش متطلبات واضحة للعبة دي", "#f97316")
                self.r_msg.configure(text="جرّب تكتب الاسم بالإنجليزي زي ما هو على Steam، "
                                          "أو اختار لعبة تانية من القايمة.")
            else:
                self._show_msg("حصلت مشكلة غير متوقعة 😕", "#ef4444")
                self.r_msg.configure(text=str(payload))
            return
        game, src, res = payload
        self.last = (game, res)
        self.res.configure(border_color=res["color"])
        self.r_title.configure(text=f"{res['title']}  —  {game['name']}", text_color=res["color"])
        self.r_msg.configure(text=res["message"])
        self.r_fps.configure(text=f"🎯 الفريمات المتوقعة: {res['fps']} FPS" if res["fps"] else "")
        self.r_bn.configure(text=f"🔎 {res['bottleneck']}")
        self.r_set.configure(text=f"⚙️ أفضل إعدادات: {res['settings']}")
        note = f"المصدر: {SOURCE_TXT[src]}"
        if game.get("estimated"):
            note += "  •  ⚠️ بعض المتطلبات اتقدّرت لأن المصدر مكانش واضح، اعتبر النتيجة تقريبية"
        if self.hw and not self.hw.get("gpu_known", True):
            note += "  •  ⚠️ كارت الشاشة مش معروف عندي، قدّرت أداءه بشكل متحفّظ"
        self.r_src.configure(text=note)
        for w in self.flags.winfo_children():
            w.destroy()
        for fl in res["flags"]:
            box = ctk.CTkFrame(self.flags, fg_color="#1f232c", corner_radius=12)
            box.pack(fill="x", pady=4)
            ctk.CTkLabel(box, text=f"{fl['emoji']} {fl['title']}", font=f(14, True), anchor="e").pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(box, text=fl["text"], font=f(13), anchor="e", justify="right", wraplength=860,
                         text_color="#cbd5e1").pack(fill="x", padx=12, pady=(0, 8))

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

    # ---------- كارت المشاركة ----------
    def share(self):
        if not (self.hw and self.last):
            messagebox.showinfo(APP_NAME_AR, "افحص لعبة الأول وبعدين اعمل الكارت 🖼️")
            return
        ch = self.channel.get().strip()
        storage.set_setting("channel", ch)
        game, res = self.last
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"CanItRun-{game['name']}.png",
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
