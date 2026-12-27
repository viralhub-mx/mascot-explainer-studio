"""Luật độ dài và lời người viết tay (Sếp chốt 23 và 26/12/2026). Không mạng, không gọi model. Cách viết lời và chia câu dài: test_viet_loi.py."""
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import ngoai_le as NL  # noqa: E402
from bang_so import BS  # noqa: E402

LY_DO = {"thoiLuong": [45, 120], "lyDo": "Cắt bước ba thì người xem nộp thiếu mẫu"}
VUA = "Bạn mở kênh rồi đăng một video cho người xem."  # 10 từ


def loi(cau, **kw):
    return {"parts": [{"part": "hook", "cau": cau[:2]}, {"part": "than", "cau": cau[2:-2]}, {"part": "cta", "cau": cau[-2:]}], **kw}


def lint(nar, v6=True):
    with tempfile.TemporaryDirectory() as d:
        return ME.narration_lint(types.SimpleNamespace(id="zz", v6=v6, ep_dir=Path(d), ep_json=Path(d) / "episode.json", s={}), nar)


def nang(ds):
    return [e for e in ds if not e.startswith("cảnh báo")]


class DoDai(unittest.TestCase):
    def test_so_o_mot_noi(self):
        self.assertEqual(NL.CU, ((BS["video"]["dai_min"], BS["video"]["dai_tran"]), False))
        self.assertEqual((NL.UU_TIEN, NL.TRAN), ((45, 60), 120))
        self.assertEqual(ME.CAP_USD, float(os.environ.get("VH_CAP_USD") or "inf"))

    def test_dai_hon_60_giay_chi_nhac_toi_tran(self):
        for v6 in (True, False):
            e = lint(loi([VUA] * 40), v6)                                                  # ước ~104 s
            self.assertEqual(nang(e), [])
            self.assertTrue(any("dài hơn mức ưu tiên 45–60 s" in x for x in e))
        self.assertTrue(any("sát trần 120 s" in x for x in lint(loi([VUA] * 45))))        # ước ~117 s: nhắc, không chặn
        self.assertEqual(nang(lint(loi([VUA] * 45))), [])
        self.assertIn("ngoài khung từ 45 tới dưới 120 s", " | ".join(nang(lint(loi([VUA] * 47)))))

    def test_khai_kieu_cu_van_doc_duoc_va_theo_luat_chung(self):
        for x in (LY_DO, {"lyDo": "x"}, {**LY_DO, "thoiLuong": [45, 90]}, {**LY_DO, "soCau": [10, 60]}):
            d = {"khuon": "v6", "ngoaiLe": x}
            self.assertEqual(NL.khoang(d), NL.CU, x)
            self.assertIn("không còn cần", NL.nhac(d)[0])
        self.assertIn("dưới 120", " | ".join(nang(lint(loi([VUA] * 47, ngoaiLe={**LY_DO, "thoiLuong": [45, 130]})))))  # không có choPhep thì không vượt trần được

    def test_cho_phep_rieng_van_dung(self):
        cp = {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "được"}
        k = NL.khoang({"khuon": "v6", "ngoaiLe": {"thoiLuong": [45, 125], "tiengMoiCau": [5, 25], "soCau": [30, 30], "choPhep": cp}})  # hai khoá cũ: đọc được, không còn tác dụng
        self.assertEqual(k, ((45, 125), True))
        self.assertEqual([NL.trong(x, k.dai) for x in (120, 125, 125.1)], [True, True, False])
        self.assertEqual(NL.khoang({"khuon": "v6", "ngoaiLe": {"thoiLuong": [45, 90], "choPhep": cp}}).dai, (45, 120))

    def test_narration_md(self):
        md = nr.to_md({"id": "zz", **loi([VUA] * 40)}, {"v6": True, "est_sec": 104.0})
        for x in ("Dài hơn mức ưu tiên 45–60 s", "104.0 s", "dưới 120 s"):
            self.assertIn(x, md)
        md = lambda s: nr.to_md({"id": "zz", **loi([VUA] * 18)}, {"v6": True, "est_sec": s})  # noqa: E731
        self.assertIn("Dễ bị ngắn quá", md(46.0))  # sát sàn: chỉ nhắc
        self.assertNotIn("Dễ bị ngắn quá", md(50.0))
        self.assertNotIn("Dài hơn mức", nr.to_md({"id": "zz", **loi([VUA] * 18)}, {"v6": True, "est_sec": 50.0}))


class LoiSepDuyet(unittest.TestCase):
    def test_cau_da_duyet(self):
        cau = [f"Câu số {i} của bài này." for i in range(9)]
        with tempfile.TemporaryDirectory() as d:
            nar = loi(cau)
            self.assertEqual(nr.da_duyet(Path(d), nar), [])
            (Path(d) / "narration.lock.void-20261223-100000.json").write_text(json.dumps({"cau": cau[:3]}), encoding="utf-8")
            self.assertEqual(nr.da_duyet(Path(d), nar), [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
