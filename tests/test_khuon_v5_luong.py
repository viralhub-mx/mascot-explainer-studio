"""Cú Soi Ảnh (khuôn v5) đi luồng một lệnh với búa mở màn, và soát khung tĩnh trước khi dựng (27/12/2026). Dữ liệu trong file này là bịa."""
import copy
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import active  # noqa: E402
import dung_v6  # noqa: E402
import khuon  # noqa: E402
import make_episode as ME  # noqa: E402
import slots  # noqa: E402
import soat_khung as SK  # noqa: E402
from bang_so import BS, bua_dau_v5  # noqa: E402

MAU = ROOT / "examples/mau_v5_xep_ke/episode.json"
B = BS["cu"]["bua_dau"]


def mau() -> dict:
    return json.loads(MAU.read_text(encoding="utf-8"))


def ghep(ep: dict) -> dict:
    """ghép cảnh theo giọng ước lượng, ảnh chưa cần có thật"""
    ep = copy.deepcopy(ep)

    def di(o):
        if isinstance(o, dict):
            if "pixabay" in o:
                o["src"] = "episodes/khong_co/a.jpg"
            for v in o.values():
                di(v)
        elif isinstance(o, list):
            for v in o:
                di(v)
    di(ep)
    return slots.compose_estimated(ep)


class BuaMoMan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = ghep(mau())

    def test_nhip_theo_luat_chung(self):
        b = self.scene["buaDau"]
        self.assertEqual((b["go"], b["ra"], b["cau_1"]), (B["go"], B["ra"], B["cau_1"]))
        self.assertLess(b["ra"], b["cau_1"])
        self.assertLessEqual(b["cau_1"], B["cau_1_toi_da"])
        self.assertEqual(b["k6"]["bua"]["ban"], "ngan")  # bàn thấp, không chạm vùng đáy sạch
        self.assertTrue({"bua_go", "bua_cao"} <= set(b["k6"]["cu"]))

    def test_truoc_cau_1_chi_co_tieng_bua(self):
        self.assertTrue(self.scene["sfx"])
        self.assertGreaterEqual(min(x["t"] for x in self.scene["sfx"]), B["cau_1"] - 0.05)
        m = khuon.mix_bua(self.scene)
        self.assertEqual([c["n"] for c in m["cues"]], ["GÕ BÚA"])
        self.assertTrue(m["bua_dau"])
        self.assertEqual(m["music_cut"][0][0], 0.0)
        self.assertGreater(m["music_cut"][0][1], b := self.scene["buaDau"]["ra"], b)

    def test_tap_cu_khong_doi(self):
        ep = mau()
        del ep["buaDau"]
        self.assertFalse(bua_dau_v5(ep))
        self.assertFalse(bua_dau_v5({"khuon": "v6", "buaDau": True}))
        s = ghep(ep)
        self.assertNotIn("buaDau", s)
        self.assertEqual(khuon.cat_nhac(s), [])
        self.assertLess(s["beats"][0]["caption"]["start"], B["cau_1"])

    def test_bua_chi_mot_phat(self):
        bs = copy.deepcopy(self.scene["beats"])
        bs[-1]["cards"][-1]["kieu"] = "go_bua"
        with self.assertRaisesRegex(khuon.KhuonError, "go_bua"):
            khuon.bua_dau(mau(), bs)

    def test_vao_loi_tre_thi_bao(self):
        bs = copy.deepcopy(self.scene["beats"])
        bs[0]["caption"]["start"] = B["cau_1_toi_da"] + 0.1
        with self.assertRaises(khuon.KhuonError):
            khuon.bua_dau(mau(), bs)

    def test_bo_ve_nhan_du_lieu_bua(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            with mock.patch.object(active, "src_dir", return_value=d):
                (d / "scene.json").write_text(json.dumps(self.scene), encoding="utf-8")
                self.assertIn("k6", json.loads(active.props_file("x").read_text(encoding="utf-8")))
                (d / "scene.json").write_text(json.dumps({**self.scene, "buaDau": None}), encoding="utf-8")
                self.assertNotIn("k6", json.loads(active.props_file("x").read_text(encoding="utf-8")))


class LuongMotLenh(unittest.TestCase):
    def test_hai_lenh_nhan_khuon(self):
        for f in ("make_episode.py", "make_batch.py"):
            o = subprocess.run([sys.executable, ROOT / "scripts" / f, "--help"], capture_output=True, text=True).stdout
            self.assertIn("cu_ke,the_ke,v5}", o, f)

    def test_mau_qua_kiem(self):
        p = subprocess.run([sys.executable, ROOT / "scripts/make_episode.py", "--validate", MAU], capture_output=True, text=True, env={**os.environ, "VH_MODE": "edit"})
        self.assertEqual(p.returncode, 0, p.stdout[-800:] + p.stderr[-800:])

    def test_loi_dan_nguoi_viet(self):
        t = ME.writer_system_file(v5=True).read_text(encoding="utf-8")
        for x in ('"khuon": "v5"', '"buaDau": true', "go_bua", "hienThi", "khungCuoi"):
            self.assertIn(x, t)
        self.assertNotIn("<<", t.split("# KHUÔN v5")[1][:3000])
        self.assertNotIn("# KHUÔN v5 (Cú Soi Ảnh)", ME.writer_system_file().read_text(encoding="utf-8"))
        self.assertIn('"khuon": "v5"', ME.SCRIPT_TASK_V5)

    def _tap(self, d: Path, ep: dict, khuon_s: str | None) -> types.SimpleNamespace:
        (d / "episode.json").write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
        return types.SimpleNamespace(ep_json=d / "episode.json", ep_dir=d, out=d, s={"khuon": khuon_s, "bua_dau": True} if khuon_s else {}, id=ep["id"])

    def test_may_tu_ghi_khuon_va_bua(self):
        with tempfile.TemporaryDirectory() as d:
            ep = mau()
            del ep["khuon"], ep["buaDau"]
            r = self._tap(Path(d), ep, "v5")
            ME.bo_bua_cuoi(r)
            self.assertTrue(bua_dau_v5(json.loads(r.ep_json.read_text(encoding="utf-8"))))

    def test_dan_nguoi_cham(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("MỞ MÀN", ME.ghi_chu_bua(self._tap(Path(d), mau(), "v5")))
            ep = mau()
            del ep["buaDau"]
            self.assertEqual(ME.ghi_chu_bua(self._tap(Path(d), ep, None)), "")


def ket_qua(**dat) -> dict:
    return {"cong": {k: {"ten": k, "dat": v, "chan": True, "chi_tiet": "chi tiết"} for k, v in dat.items()}}


class SoatKhung(unittest.TestCase):
    HINH = {"pass": True, "chi_tiet": "4 hình thật"}

    def test_chi_chan_loi_hinh(self):
        r = SK.ket(ket_qua(S1=True, S4b=False, S6=True), self.HINH)
        self.assertFalse(r["dat"])
        self.assertEqual(list(r["gates"]), ["S4b_safe"])
        self.assertTrue(SK.ket(ket_qua(S1=True, S8=False, S9=False, S11=False), self.HINH)["dat"])  # độ dài, chống lặp để cổng máy lo
        self.assertTrue(SK.ket(ket_qua(S5=None), self.HINH)["dat"])

    def test_khuon_cu_chi_nhac(self):
        r = SK.ket(ket_qua(S6b=False), self.HINH, chan=False)
        self.assertTrue(r["dat"])
        self.assertEqual((r["loi"], len(r["nhac"])), ([], 1))

    def test_chu_nho_va_thieu_hinh_that_thi_nhac(self):
        k = ket_qua(S5=True)
        k["cong"]["S5"]["nhac"] = [(11.2, 3.0, "chữ ví dụ")]
        r = SK.ket(k, {"pass": False, "chi_tiet": "NHẮC: nên có từ 4 hình thật"})
        self.assertTrue(r["dat"])
        self.assertIn("«chữ ví dụ» 11.2 px", r["nhac"][0])
        self.assertEqual(len(r["nhac"]), 2)
        self.assertEqual((BS["chu"]["nho_nhat_px_390"], BS["chu"]["nhac_duoi_px_390"]), (10, 12))

    def test_chi_soat_truoc_khi_con_luot_sua(self):
        def lenh(**s):
            with tempfile.TemporaryDirectory() as d, mock.patch.object(ME, "sh", return_value=0) as sh:
                d = Path(d)
                r = types.SimpleNamespace(mk=d, out=d, ep_json=d / "e.json", v6=True, no_fix=s.pop("no_fix", False), s={"steps": [], **s}, save=lambda: None)
                try:
                    ME.build(r, s.pop("mode", "render"))
                except Exception:  # noqa: BLE001  phần đọc báo cáo sau khi dựng không thuộc bài thử này
                    pass
                return "--soat-khung" in [str(x) for x in sh.call_args[0][0]]
        self.assertTrue(lenh())
        self.assertFalse(lenh(khung_fixes=ME.CAP_KHUNG))
        self.assertTrue(lenh(gate_fixes=ME.CAP_GATE_FIX))  # lượt sửa sau cổng máy đếm riêng
        self.assertFalse(lenh(no_fix=True))

    def test_nho_con_loi_thi_khong_dung_ca_bai(self):
        src = Path(dung_v6.__file__).read_text(encoding="utf-8")
        self.assertLess(src.index("return soat_khung.TRUOT"), src.index('with slot("render"):'))
        self.assertEqual(SK.TRUOT, 10)


if __name__ == "__main__":
    unittest.main()
