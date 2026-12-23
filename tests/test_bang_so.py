"""Một bảng số duy nhất: tài liệu, giọng, kiểm phải khớp config/bang_so.json."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from bang_so import BS, la_khuon_moi, nhip_moi, so_tieng  # noqa: E402


class BangSo(unittest.TestCase):
    def test_day_sach(self):
        """không bố cục nào cho cú / phụ đề / thẻ xuống dưới y = 1574, và 1574 đúng là 18 % đáy"""
        d = BS["khung"]["day_sach_tu_y"]
        self.assertAlmostEqual(d / 1920, 0.82, places=2)
        for k in "ABC":
            L = BS["bo_cuc"][k]
            for r in ("the", "phu_de"):
                self.assertLessEqual(L[r]["y"] + L[r]["h"], d, (k, r))
            self.assertLessEqual(L["cu"]["chan"], d)
            self.assertGreaterEqual(L["the"]["y"], BS["khung"]["dau_khong_chu_den_y"])

    def test_cu_khong_de_phu_de(self):
        for k in "ABC":
            L = BS["bo_cuc"][k]
            c, p = L["cu"], L["phu_de"]
            nua = min(c["cao"], 408) / 2
            trong_x = c["cx"] - nua < p["x"] + p["w"] and c["cx"] + nua > p["x"]
            trong_y = c["chan"] - c["cao"] < p["y"] + p["h"] and c["chan"] > p["y"]
            self.assertFalse(trong_x and trong_y, k)

    def test_giong_khop(self):
        prof = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))
        self.assertEqual(prof["words_per_sec"], BS["giong"]["dich_tieng_giay"])
        self.assertNotIn("voice_tempo_default", prof)
        self.assertLessEqual(BS["giong"]["dich_tieng_giay"], BS["giong"]["tran_tieng_giay"])

    def test_tai_lieu_khong_con_so_cu(self):
        """các tài liệu luật phải trỏ về bảng số và nêu đúng 45–60 giây"""
        for f in ("DNA.md", "PRODUCTION_RULES.md", "QUY_TRINH_CHUAN.md", "RUBRIC_CHECKER.md"):
            t = (ROOT / "docs" / f).read_text(encoding="utf-8")
            self.assertIn("bang_so.json", t, f)
            self.assertTrue(re.search(r"45\s*[–-]\s*60", t), f)
            self.assertFalse(re.search(r"45\s*[–-]\s*55\s*(s|giây)", t), f)

    def test_so_tieng(self):
        self.assertEqual(so_tieng("Bình bán 25 đô, gói xong còn tầm 21 đô."), 14)

    def test_bat_khuon(self):
        self.assertTrue(la_khuon_moi({"khuon": "v5"}))
        self.assertFalse(la_khuon_moi({}))
        self.assertFalse(nhip_moi({"voiceTempo": 1.1}))
        self.assertTrue(nhip_moi({"voiceTempo": 1.1, "khuon": "v5"}))


if __name__ == "__main__":
    unittest.main()
