"""قاعدة بيانات محلية لأشهر الألعاب. (رامات GB, درجة الكارت, قوة المعالج)"""
import difflib
import re

GAMES = {}


def _g(name, mn, rc, size, ssd=False, online=False, dx=11, fps=60):
    GAMES[name] = {
        "name": name, "min": dict(zip(("ram", "gpu", "cpu"), mn)),
        "rec": dict(zip(("ram", "gpu", "cpu"), rc)), "size": size,
        "ssd": ssd, "online": online, "dx": dx, "fps": fps, "source": "local",
    }


_g("Fortnite", (8, 30, 9), (16, 95, 16), 40, online=True)
_g("Roblox", (4, 8, 5), (8, 28, 9), 2, online=True)
_g("Minecraft", (4, 15, 6), (8, 45, 11), 2, online=True, fps=90)
_g("Valorant", (4, 10, 6), (8, 40, 11), 30, online=True, fps=144)
_g("League of Legends", (4, 10, 6), (8, 30, 10), 16, online=True, fps=100)
_g("Counter-Strike 2", (8, 35, 10), (16, 85, 15), 40, online=True, fps=100)
_g("Dota 2", (4, 20, 8), (8, 50, 12), 40, online=True, fps=100)
_g("PUBG: Battlegrounds", (8, 55, 10), (16, 100, 16), 40, online=True)
_g("Call of Duty: Warzone", (8, 60, 12), (16, 125, 18), 100, ssd=True, online=True)
_g("Apex Legends", (6, 38, 10), (16, 90, 15), 75, online=True, fps=90)
_g("Overwatch 2", (6, 40, 10), (8, 75, 13), 50, online=True, fps=100)
_g("Rainbow Six Siege", (8, 40, 11), (16, 90, 16), 100, online=True, fps=100)
_g("Rocket League", (4, 20, 8), (8, 55, 12), 20, online=True, fps=100)
_g("Fall Guys", (8, 40, 10), (16, 60, 14), 15, online=True)
_g("Among Us", (4, 5, 5), (4, 8, 6), 1, online=True, fps=144)
_g("Genshin Impact", (8, 35, 10), (16, 85, 15), 70, online=True)
_g("EA Sports FC", (8, 62, 12), (12, 100, 16), 100, online=True)
_g("GTA V", (4, 40, 10), (8, 70, 14), 95)
_g("Red Dead Redemption 2", (8, 55, 12), (12, 100, 16), 150)
_g("Cyberpunk 2077", (12, 75, 12), (16, 125, 17), 70, ssd=True, dx=12)
_g("The Witcher 3", (6, 45, 10), (8, 70, 13), 50)
_g("Elden Ring", (12, 75, 12), (16, 125, 16), 60, dx=12)
_g("Hogwarts Legacy", (16, 85, 14), (16, 125, 17), 85, ssd=True, dx=12)
_g("Baldur's Gate 3", (8, 70, 12), (16, 120, 17), 150, ssd=True)
_g("Forza Horizon 5", (8, 70, 12), (16, 130, 18), 110, dx=12)
_g("Resident Evil 4 Remake", (8, 70, 12), (16, 105, 16), 60, dx=12)
_g("God of War", (8, 62, 12), (8, 100, 15), 70, ssd=True)
_g("Black Myth: Wukong", (16, 95, 15), (16, 150, 20), 130, ssd=True, dx=12)
_g("Stardew Valley", (2, 5, 4), (4, 8, 5), 1)

ALIASES = {
    "ببجي": "PUBG: Battlegrounds", "pubg": "PUBG: Battlegrounds", "فورتنايت": "Fortnite",
    "فورت نايت": "Fortnite", "روبلوكس": "Roblox", "روبلكس": "Roblox", "ماينكرافت": "Minecraft",
    "ماين كرافت": "Minecraft", "فالورانت": "Valorant", "جي تي ايه": "GTA V", "جتا": "GTA V",
    "gta": "GTA V", "gta 5": "GTA V", "gta5": "GTA V", "سي اس": "Counter-Strike 2",
    "cs2": "Counter-Strike 2", "csgo": "Counter-Strike 2", "cs go": "Counter-Strike 2",
    "ليج": "League of Legends", "lol": "League of Legends", "وارزون": "Call of Duty: Warzone",
    "warzone": "Call of Duty: Warzone", "كول اوف ديوتي": "Call of Duty: Warzone",
    "فيفا": "EA Sports FC", "fifa": "EA Sports FC", "fc 24": "EA Sports FC", "fc 25": "EA Sports FC",
    "ويتشر": "The Witcher 3", "witcher": "The Witcher 3", "ريد ديد": "Red Dead Redemption 2",
    "rdr2": "Red Dead Redemption 2", "سايبربانك": "Cyberpunk 2077", "ايلدن رينج": "Elden Ring",
    "جينشن": "Genshin Impact", "أبيكس": "Apex Legends", "ابيكس": "Apex Legends",
    "اوفرواتش": "Overwatch 2", "روكيت ليج": "Rocket League", "امونج اس": "Among Us",
}


def names():
    return list(GAMES)


def _norm(s):
    return re.sub(r"[^\w\u0600-\u06FF]+", " ", s.lower()).strip()


def find_local(query):
    q = _norm(query)
    if not q:
        return None
    for key, target in ALIASES.items():
        if _norm(key) == q:
            return GAMES[target]
    table = {_norm(n): n for n in GAMES}
    if q in table:
        return GAMES[table[q]]
    for n, orig in table.items():
        if len(q) >= 4 and q in n and len(q) / len(n) >= 0.6:
            return GAMES[orig]
    close = difflib.get_close_matches(q, table, n=1, cutoff=0.9)
    return GAMES[table[close[0]]] if close else None
