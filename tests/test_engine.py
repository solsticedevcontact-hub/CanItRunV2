import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from canitrun import games_db, storage
from canitrun.engine import PRESET_ORDER, RES_ORDER, evaluate, fps_table, report_text
from canitrun.gpu_db import gpu_score, is_integrated
from canitrun.online import _template_blocks, parse_pasted, parse_pcgw_wikitext, parse_requirements


def hw(**kw):
    base = dict(device="Test PC", os="Windows 11", cpu_name="Intel Core i5-12400", cores=6, threads=12, cpu_ghz=2.5,
                cpu_power=20, ram_total=16, ram_avail=10, gpu_name="RTX 3060", gpu_score=160, gpu_vram=12,
                gpu_integrated=False, gpu_driver_date="2099-01-01", disk_free=500, disk_total=1000,
                disk_type="SSD", is_laptop=False)
    base.update(kw)
    return base


PCGW_SAMPLE = """
Intro text {{Infobox game|x=1}}
{{System requirements
|OSfamily = Windows
|minOS = 10
|minCPU = Intel Core i5-2500K
|minCPU2 = [[AMD]] FX-6300 {{hint|x}}
|minRAM = 8 GB
|minHD = 50 GB
|minGPU = Nvidia GeForce GTX 660
|minGPU2 = AMD Radeon HD 7870
|minVRAM = 2 GB
|recOS = 11
|recCPU = Intel Core i7-4770K
|recRAM = 16
|recHD = 50 GB
|recGPU = Nvidia GeForce GTX 1060
|recVRAM = 6 GB
}}
{{System requirements
|OSfamily = Linux
|minRAM = 4 GB
}}
"""

PASTED = """MINIMUM:
OS: Windows 10 64-bit
Processor: Intel Core i5-8400 or AMD Ryzen 5 2600
Memory: 8 GB RAM
Graphics: NVIDIA GeForce GTX 1050 Ti 4GB
Storage: 60 GB available space

RECOMMENDED:
Processor: Intel Core i7-9700K
Memory: 16 GB RAM
Graphics: NVIDIA GeForce RTX 2060
Storage: 60 GB SSD
"""


class T(unittest.TestCase):
    def test_gpu_scores(self):
        self.assertEqual(gpu_score("NVIDIA GeForce GTX 1060 6GB"), 95)
        self.assertGreater(gpu_score("NVIDIA GeForce RTX 4070 Ti"), gpu_score("NVIDIA GeForce RTX 4070"))
        self.assertEqual(gpu_score("Intel(R) UHD Graphics 620"), 17)
        self.assertTrue(is_integrated("Intel(R) UHD Graphics 620"))
        self.assertFalse(is_integrated("NVIDIA GeForce MX350"))
        self.assertIsNone(gpu_score("Unknown Card"))

    def test_smooth(self):
        r = evaluate(hw(), games_db.GAMES["Fortnite"])
        self.assertEqual(r["status"], "smooth")
        self.assertTrue(r["fps"])

    def test_not_supported(self):
        r = evaluate(hw(gpu_score=5, ram_total=4, cpu_power=5), games_db.GAMES["Cyberpunk 2077"])
        self.assertEqual(r["status"], "no")
        self.assertIsNone(r["fps"])
        self.assertIsNone(r["table"])

    def test_flags(self):
        r = evaluate(hw(is_laptop=True, ram_total=12, ram_avail=5, disk_type="HDD", disk_free=20,
                        gpu_score=90), games_db.GAMES["Hogwarts Legacy"])
        keys = {f["key"] for f in r["flags"]}
        self.assertTrue({"ram", "storage"} <= keys)
        self.assertIn("online", {f["key"] for f in evaluate(hw(), games_db.GAMES["Valorant"])["flags"]})

    def test_vram_flag(self):
        r = evaluate(hw(gpu_score=110, gpu_vram=4), games_db.GAMES["Starfield"])
        self.assertIn("vram", {f["key"] for f in r["flags"]})

    def test_aliases(self):
        self.assertEqual(games_db.find_local("ببجي")["name"], "PUBG: Battlegrounds")
        self.assertEqual(games_db.find_local("gta 5")["name"], "GTA V")
        self.assertIsNone(games_db.find_local("لعبة مش موجودة خالص"))
        self.assertIsNone(games_db.find_local("hades 2"))  # مش Hades
        self.assertEqual(games_db.find_local("cyberpunk")["name"], "Cyberpunk 2077")

    def test_fps_table_monotonic(self):
        t = fps_table(hw(), games_db.GAMES["Red Dead Redemption 2"])
        for r in RES_ORDER:
            row = [t[r][p] for p in PRESET_ORDER]
            self.assertEqual(row, sorted(row, reverse=True))
        for p in PRESET_ORDER:
            col = [t[r][p] for r in RES_ORDER]
            self.assertEqual(col, sorted(col, reverse=True))

    def test_target(self):
        g = games_db.GAMES["Fortnite"]
        easy = evaluate(hw(), g, "1080p", 30)
        self.assertEqual(easy["res"], "1080p")
        self.assertIn("✅", easy["target_note"])
        hard = evaluate(hw(), g, "4K", 144)
        self.assertIn("🎯", hard["target_note"])
        self.assertNotIn("✅", hard["target_note"])

    def test_upgrades(self):
        r = evaluate(hw(ram_total=8, ram_avail=4), games_db.GAMES["Hogwarts Legacy"])
        self.assertEqual(r["status"], "no")
        self.assertIn("ram", [u["key"] for u in r["upgrades"]])
        self.assertEqual(evaluate(hw(), games_db.GAMES["Fortnite"])["upgrades"], [])

    def test_report(self):
        g = games_db.GAMES["Fortnite"]
        self.assertIn("Fortnite", report_text(hw(), g, evaluate(hw(), g)))

    def test_parse_steam(self):
        raw = ("<ul><li><strong>Minimum:</strong><br></li><li>Memory: 8 GB RAM</li>"
               "<li>Graphics: NVIDIA GeForce GTX 960 or AMD Radeon R9 380</li>"
               "<li>Processor: Intel Core i5-6600K</li><li>Storage: 50 GB available space</li>"
               "<li>DirectX: Version 12</li></ul>")
        req, extra = parse_requirements(raw, {"ram": 4, "gpu": 25, "cpu": 8})
        self.assertEqual(req["ram"], 8)
        self.assertEqual(req["gpu"], round((55 + 75) / 2))
        self.assertEqual(extra["size"], 50)
        self.assertEqual(extra["dx"], 12)
        self.assertFalse(extra["estimated"])

    def test_parse_pcgw(self):
        self.assertEqual(len(_template_blocks(PCGW_SAMPLE)), 2)
        g = parse_pcgw_wikitext("Some Epic Game", PCGW_SAMPLE)
        self.assertEqual(g["source"], "pcgw")
        self.assertEqual(g["min"]["ram"], 8)
        self.assertEqual(g["min"]["gpu"], 35)
        self.assertEqual(g["rec"]["ram"], 16)
        self.assertEqual(g["rec"]["gpu"], 95)
        self.assertEqual(g["vram"], 6)
        self.assertEqual(g["size"], 50)
        self.assertIsNone(parse_pcgw_wikitext("X", "no templates here"))

    def test_parse_pasted(self):
        g = parse_pasted("My Epic Game", PASTED)
        self.assertEqual((g["min"]["ram"], g["rec"]["ram"]), (8, 16))
        self.assertEqual(g["min"]["gpu"], 62)
        self.assertEqual(g["rec"]["gpu"], 140)
        self.assertTrue(g["ssd"])
        self.assertEqual(g["size"], 60)
        with self.assertRaises(ValueError):
            parse_pasted("", "x")
        # لعبة من غير Recommended: بتتقدّر وبتتعلّم تقريبية
        only_min = parse_pasted("Tiny", "Memory: 4 GB RAM\nGraphics: GTX 750 Ti\nProcessor: Core i3-4130")
        self.assertTrue(only_min["estimated"])
        self.assertGreaterEqual(only_min["rec"]["ram"], 8)

    def test_custom_storage(self):
        old = (storage.DIR, storage.CUSTOM, storage.HISTORY)
        with tempfile.TemporaryDirectory() as d:
            storage.DIR = Path(d)
            storage.CUSTOM = Path(d) / "c.json"
            storage.HISTORY = Path(d) / "h.json"
            try:
                games_db.add_custom(parse_pasted("Zed Quest", PASTED))
                self.assertEqual(games_db.find_local("zed quest")["name"], "Zed Quest")
                self.assertIn("Zed Quest", games_db.names())
                storage.history_add("A")
                storage.history_add("B")
                storage.history_add("A")
                self.assertEqual(storage.history_get(), ["A", "B"])
            finally:
                storage.DIR, storage.CUSTOM, storage.HISTORY = old


if __name__ == "__main__":
    unittest.main()
