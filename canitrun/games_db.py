"""قاعدة بيانات محلية لأشهر الألعاب. (رامات GB, درجة الكارت, قوة المعالج)"""
import difflib
import re

from . import storage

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

_g("Helldivers 2", (8, 62, 13), (16, 140, 16), 100, ssd=True, online=True, dx=12)
_g("Palworld", (16, 62, 12), (16, 110, 14), 40, online=True)
_g("Lethal Company", (4, 10, 6), (8, 25, 9), 1, online=True)
_g("Terraria", (2, 5, 4), (4, 10, 6), 1, online=True, fps=144)
_g("Hades", (4, 15, 6), (8, 30, 9), 15)
_g("Hollow Knight", (4, 10, 5), (4, 15, 7), 9, fps=90)
_g("Skyrim Special Edition", (4, 40, 9), (8, 70, 12), 12)
_g("Fallout 4", (8, 50, 10), (8, 80, 13), 30)
_g("Starfield", (16, 110, 13), (16, 175, 18), 140, ssd=True, dx=12)
_g("Diablo IV", (8, 62, 11), (16, 100, 15), 90, ssd=True, online=True)
_g("Lost Ark", (8, 60, 11), (16, 100, 15), 90, online=True)
_g("Rust", (8, 70, 12), (16, 100, 16), 25, online=True, fps=90)
_g("Valheim", (8, 60, 11), (16, 90, 15), 2, online=True)
_g("Sea of Thieves", (8, 62, 10), (16, 100, 14), 40, online=True)
_g("Destiny 2", (6, 40, 10), (16, 110, 15), 105, online=True)
_g("Warframe", (4, 25, 8), (8, 55, 12), 60, online=True)
_g("Marvel Rivals", (16, 75, 12), (16, 125, 16), 90, ssd=True, online=True, dx=12)
_g("Wuthering Waves", (16, 70, 12), (16, 110, 15), 40, online=True)
_g("Honkai: Star Rail", (4, 35, 9), (8, 70, 12), 20, online=True)
_g("Mortal Kombat 1", (8, 75, 12), (16, 110, 15), 100, online=True, dx=12)
_g("Tekken 8", (16, 85, 13), (16, 130, 16), 100, ssd=True, online=True, dx=12)
_g("Street Fighter 6", (8, 62, 12), (16, 100, 15), 60, online=True)
_g("Marvel's Spider-Man Remastered", (8, 62, 11), (16, 110, 15), 75, ssd=True, dx=12)
_g("The Last of Us Part I", (16, 100, 15), (16, 160, 18), 100, ssd=True, dx=12)
_g("Alan Wake 2", (16, 130, 15), (16, 200, 19), 90, ssd=True, dx=12)
_g("Assassin's Creed Mirage", (8, 70, 12), (16, 110, 15), 40, ssd=True)
_g("Escape from Tarkov", (16, 60, 13), (32, 110, 17), 40, online=True, fps=90)
_g("Monster Hunter Wilds", (16, 110, 15), (16, 175, 18), 75, ssd=True, online=True, dx=12)
_g("Ghost of Tsushima", (8, 75, 12), (16, 110, 15), 75, ssd=True)
_g("Dying Light 2", (8, 75, 12), (16, 140, 16), 60, ssd=True, dx=12)
_g("Euro Truck Simulator 2", (4, 15, 7), (8, 45, 11), 20)
_g("Phasmophobia", (8, 40, 10), (16, 70, 13), 25, online=True)
_g("Dead by Daylight", (8, 60, 11), (16, 100, 15), 60, online=True)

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
    "هيلدايفرز": "Helldivers 2", "helldivers": "Helldivers 2", "بالورلد": "Palworld",
    "ديابلو": "Diablo IV", "diablo 4": "Diablo IV", "ستارفيلد": "Starfield", "رست": "Rust",
    "تاركوف": "Escape from Tarkov", "tarkov": "Escape from Tarkov", "ديستني": "Destiny 2",
    "سبايدرمان": "Marvel's Spider-Man Remastered", "spiderman": "Marvel's Spider-Man Remastered",
    "اخر منا": "The Last of Us Part I", "last of us": "The Last of Us Part I",
    "مونستر هنتر": "Monster Hunter Wilds", "تيكن": "Tekken 8", "tekken": "Tekken 8",
    "ستريت فايتر": "Street Fighter 6", "mk1": "Mortal Kombat 1", "skyrim": "Skyrim Special Edition",
    "سكايريم": "Skyrim Special Edition", "فولاوت": "Fallout 4", "fallout": "Fallout 4",
    "ماركفل رايفلز": "Marvel Rivals", "marvel rivals": "Marvel Rivals", "هوكاي": "Honkai: Star Rail",
}


def all_games():
    """الألعاب الجاهزة + اللي المستخدم ضافها بإيده."""
    d = dict(GAMES)
    d.update(storage.custom_all())
    return d


def add_custom(game):
    game = dict(game)
    game["source"] = "custom"
    storage.custom_add(game)
    return game


def names():
    return list(all_games())


def _norm(s):
    return re.sub(r"[^\w\u0600-\u06FF]+", " ", s.lower()).strip()


def find_local(query):
    q = _norm(query)
    if not q:
        return None
    games = all_games()
    for key, target in ALIASES.items():
        if _norm(key) == q and target in games:
            return games[target]
    table = {_norm(n): n for n in games}
    if q in table:
        return games[table[q]]
    # تطابق جزئي بس لو النتيجة واحدة بس (عشان "Hades 2" ميرجعش "Hades" بالغلط)
    if len(q) >= 4:
        hits = [o for n, o in table.items() if n.startswith(q) or q in n.split()]
        if len(hits) == 1:
            return games[hits[0]]
    digits = lambda x: re.findall(r"\d+", x)  # noqa: E731
    for c in difflib.get_close_matches(q, table, n=3, cutoff=0.82):
        if digits(c) == digits(q):  # "hades 2" مش "hades"
            return games[table[c]]
    return None
