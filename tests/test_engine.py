import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from canitrun import games_db
from canitrun.engine import evaluate
from canitrun.gpu_db import gpu_score, is_integrated
from canitrun.online import Ambiguous, _pick, from_pasted, parse_requirements, split_blocks


def hw(**kw):
    base = dict(device="Test PC", os="Windows 11", cpu_name="Intel Core i5-12400", cores=6, threads=12, cpu_ghz=2.5,
                cpu_power=20, ram_total=16, ram_avail=10, gpu_name="RTX 3060", gpu_score=160, gpu_vram=12,
                gpu_integrated=False, gpu_driver_date="2099-01-01", disk_free=500, disk_total=1000,
                disk_type="SSD", is_laptop=False)
    base.update(kw)
    return base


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

    def test_not_supported(self):
        r = evaluate(hw(gpu_score=5, ram_total=4, cpu_power=5), games_db.GAMES["Cyberpunk 2077"])
        self.assertEqual(r["status"], "no")
        self.assertIsNone(r["fps"])

    def test_flags(self):
        r = evaluate(hw(is_laptop=True, ram_total=12, ram_avail=5, disk_type="HDD", disk_free=20,
                        gpu_score=90), games_db.GAMES["Hogwarts Legacy"])
        keys = {f["key"] for f in r["flags"]}
        self.assertTrue({"ram", "storage"} <= keys)
        self.assertIn("online", {f["key"] for f in evaluate(hw(), games_db.GAMES["Valorant"])["flags"]})

    def test_aliases(self):
        self.assertEqual(games_db.find_local("ببجي")["name"], "PUBG: Battlegrounds")
        self.assertEqual(games_db.find_local("gta 5")["name"], "GTA V")
        self.assertIsNone(games_db.find_local("لعبة مش موجودة خالص"))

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


    def test_pasted_requirements_any_store(self):
        txt = ("Minimum:\nOS: Windows 10\nProcessor: Intel Core i5-8400\nMemory: 8 GB RAM\nGraphics: NVIDIA GeForce GTX 1060\nStorage: 60 GB\n"
               "Recommended:\nProcessor: Intel Core i7-9700\nMemory: 16 GB RAM\nGraphics: NVIDIA GeForce RTX 2070\nStorage: 60 GB SSD")
        mn, rc = split_blocks(txt)
        self.assertIn("i5-8400", mn)
        self.assertIn("i7-9700", rc)
        g = from_pasted("Test Game", txt)
        self.assertEqual(g["min"]["ram"], 8)
        self.assertEqual(g["rec"]["ram"], 16)
        self.assertEqual(g["size"], 60)
        self.assertGreater(g["rec"]["gpu"], g["min"]["gpu"])
        self.assertEqual(evaluate(hw(), g)["status"], "smooth")
        with self.assertRaises(LookupError):
            from_pasted("X", "hello world")

    def test_no_wrong_game_matches(self):
        self.assertIsNone(games_db.find_local("Minecraft Dungeons"))
        self.assertIsNotNone(games_db.find_local("minecraft"))
        t = ["Cyberpunk 2077", "Cyberpunk 2077 Soundtrack", "Cyberpunk 2077: Phantom Liberty"]
        self.assertEqual(_pick("cyberpunk 2077", t), 0)
        self.assertEqual(_pick("Cyberpunk 2077: Phantom Liberty", t), 2)
        with self.assertRaises(LookupError):
            _pick("Elden Ring", ["Rings of Power", "Ring Fit"])
        with self.assertRaises(Ambiguous):
            _pick("battlefield", ["Battlefield 1", "Battlefield V"])

if __name__ == "__main__":
    unittest.main()
