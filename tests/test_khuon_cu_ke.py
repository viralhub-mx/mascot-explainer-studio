"""Khuôn cu_ke (docs/KHUON_CU_KE.md, Sếp chốt 25/12/2026): một mình cú luật sư kể chuyện, dùng chung bộ dựng với cu_ga.
Chạy: .venv/bin/python -m unittest tests.test_khuon_cu_ke      (không mạng, không render, không gọi máy viết)"""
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

import anti_repeat as AR  # noqa: E402
import asset_tap  # noqa: E402
import bang_so  # noqa: E402
import khuon6  # noqa: E402
import khuon_cu_ga as CG  # noqa: E402
import make_episode as ME  # noqa: E402
import qa_safe  # noqa: E402
import viet_loi as VL  # noqa: E402
import qa_v6  # noqa: E402

MAU = ROOT / "examples" / "mau_cu_ke_quay_banh"


def mau():
    return tuple(json.loads((MAU / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


def ghep(ep, C):
    return khuon6.ghep(ep, C, khuon6._caps_gia(ep, C))


def nang(ep, C):
    return [x for x in khuon6.soat(*ghep(ep, C)) if not x.startswith("(nhắc)")]


def canh(C, i):
    return next(c for c in C["canh"] if c["id"] == i)


class ViDu(unittest.TestCase):
    def test_vi_du_sach(self):
        ep, C = mau()
        k6, mix = ghep(ep, C)
        self.assertEqual((nang(ep, C), khuon6.so_la(ep, k6)), ([], []))
        self.assertEqual(k6["khuon"], "cu_ke")
        self.assertEqual(sum(c["n"] == "GÕ BÚA" for c in mix["cues"]), 1)

    def test_khong_ga_khong_chu_ky(self):
        ep, C = mau()
        k6, mix = ghep(ep, C)
        self.assertFalse([h for h in k6["hinh"] if h.startswith("ga:")])
        self.assertEqual(k6["canh"][-1]["kieu"], "moi_nhom")
        self.assertNotIn("ban", k6["canh"][0])
        self.assertFalse([c for c in mix["cues"] if "coc.wav" in c["sfx"] or "quac" in c["sfx"]])

    def test_cu_doi_cam_xuc(self):
        ep, C = mau()
        self.assertFalse([x for x in khuon6.soat(*ghep(ep, C)) if "cảm xúc" in x])
        for c in C["canh"]:
            for l in c.get("lop", []):
                if "cu" in l:
                    l["cu"] = "book"
        self.assertTrue([x for x in khuon6.soat(*ghep(ep, C)) if x.startswith("(nhắc)") and "cảm xúc" in x])


class Luat(unittest.TestCase):
    def bat(self, sua, chu):
        ep, C = mau()
        sua(ep, C)
        try:
            loi = " | ".join(nang(ep, C))
        except khuon6.LoiCanh as e:
            loi = str(e)
        self.assertIn(chu, loi)

    def test_khong_nhan_ga(self):
        self.bat(lambda e, C: canh(C, "tap")["lop"].append({"ga": "vui"}), "không có tên lớp")
        self.bat(lambda e, C: canh(C, "tap").update(kieu="vat_long"), "không có kiểu")
        self.bat(lambda e, C: canh(C, "tap")["lop"].append({"do": "nam_long"}), "nam_long")
        self.bat(lambda e, C: C.update(dan={"chinh": "ga"}), "một mình cú")

    def test_vai_phu_khong_la_cu(self):
        self.bat(lambda e, C: C["vai"]["meo"].update(mo_ta="con cú nhỏ áo cam"), "chỉ có một con cú")

    def test_ket_bang_loi_moi(self):
        def bo(e, C):
            C["canh"][-1] = {"id": "moi", "cau": 19, "lop": [{"cu": "chi"}]}
        self.bat(bo, "cảnh cuối phải là")

    def test_khong_dung_cau_chu_ky(self):
        self.bat(lambda e, C: e["segments"][-1]["phrases"][-1].update(text="Đúng là gà, có thế cũng không biết!"), "Đúng là gà")


class Kho(unittest.TestCase):
    def test_du_file_va_nhe(self):
        K = CG.kho("cu_ke")
        for n in CG.doc_kho("cu_ke")["cu"]:
            for mo in (False, True):
                self.assertTrue(CG.file_cu(K["cu"][n], mo).is_file(), n)
        for n in CG.doc_kho("cu_ke")["do"]:
            self.assertTrue((CG.PUB / "cu_ke" / "do" / f"{n}.webp").is_file(), n)
        self.assertLess(sum(f.stat().st_size for f in (CG.PUB / "cu_ke").rglob("*") if f.is_file()), 3e6)

    def test_bang_cam_xuc_dung_dang_co_that(self):
        kho = CG.kho_cu("cu_ke")
        ds = [d for v in CG.kho("cu_ke")["cam_xuc"].values() for d in v]
        self.assertEqual(len(ds), len(set(ds)))
        self.assertLessEqual(set(ds), {k for k, v in kho.items() if not v.get("danh_rieng")})  # dáng mới của khuôn khác chưa xếp cảm xúc thì không hỏng
        self.assertLessEqual(set(CG.doc_kho("cu_ke")["cu"]), set(ds))

    def test_cu_ga_khong_doi(self):
        """phần riêng của cu_ke không lọt sang cu_ga"""
        self.assertFalse({"hoang", "vo_le", "ngoi_buon", "bung_khay"} & set(CG.kho_cu()))
        self.assertNotIn("quay", CG.kho()["do"])
        self.assertNotIn("bung_khay", CG.bang_kieu())

    def test_ten_hien_thi_mot_cho(self):
        ten = CG.ten_hien_thi("cu_ke")
        co = subprocess.run(["git", "grep", "-lF", "--untracked", ten, "--", "*.py", "*.ts", "*.tsx", "*.json"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        self.assertEqual(co, ["assets/kho/cu_ke.json"])

    def test_vai_co_nguon(self):
        cr = {x["src"]: x for x in json.loads((MAU / "credits.json").read_text(encoding="utf-8"))["images"]}
        self.assertEqual(CG.loi_vai(mau()[1], cr), [])


class Cong(unittest.TestCase):
    def scene(self, **sua):
        ep, C = mau()
        C["canh"][-1].update(sua)
        k6, mix = ghep(ep, C)
        return ep, k6, khuon6.ban_do(ep, k6, mix)

    def test_scene_va_cap_mo(self):
        ep, k6, sc = self.scene()
        self.assertTrue(all(b["cards"] for b in sc["beats"]))
        self.assertTrue(sc["v6"]["vung"]["cu_dan"])
        self.assertTrue(CG.cong_nguon_hinh(k6, {})["pass"])
        with mock.patch("mascot_pair_qc.check_pair", return_value=({}, None)):
            self.assertGreater(qa_v6.cap_mo(k6)["dang"], 10)

    def test_khung_ket_van_phai_khac(self):
        """R8 không được miễn: cảnh mời giống tập trước thì chặn, đổi dáng cú thì qua"""
        with mock.patch.object(AR, "thieu_kho", return_value=(False, [])):
            ep, _, sc = self.scene()
            cu = {**AR.fingerprint_from(ep, sc), "id": "tap_truoc", "made_at": "2026-01-01T00:00"}
            moi = {**AR.fingerprint_from(ep, sc), "id": "tap_nay", "made_at": "2026-01-02T00:00"}
            self.assertIn("R8_end_frame", AR.check(moi, [cu])["fails"])
            ep, _, sc = self.scene(cu="choc")
            moi = {**AR.fingerprint_from(ep, sc), "id": "tap_nay", "made_at": "2026-01-02T00:00"}
            self.assertNotIn("R8_end_frame", AR.check(moi, [cu])["fails"])

    def test_bang_asset(self):
        ep, C = mau()
        B = asset_tap.lap(ep, C)
        self.assertEqual(len(B["cau"]), 19)
        self.assertNotIn("cốc", B["bua"])


class NoiLuong(unittest.TestCase):
    def test_ho_v6(self):
        self.assertTrue(bang_so.ho_v6({"khuon": "cu_ke"}) and bang_so.ke_chuyen({"khuon": "cu_ke"}))
        self.assertFalse(bang_so.ke_chuyen({"khuon": "v6"}))
        self.assertFalse(bang_so.la_khuon_moi({"khuon": "cu_ke"}))

    def test_loi_nhac(self):
        t = VL.de_viet(Path("/khong-co"), "x", "cu_ke")
        self.assertIn('xưng "mình"', t)
        self.assertNotIn(CG.chu_ky_mac_dinh(), t)
        w = ME.writer_system_file(True, cu_ke=True).read_text(encoding="utf-8")
        for x in ("BẢNG TRA KHUÔN cu_ke", "mau_cu_ke_quay_banh", "bung_khay", "ngoi_buon"):
            self.assertIn(x, w)
        for x in ("vat_long", "Dáng gà", "mau_cu_ga_gio_qua"):
            self.assertNotIn(x, w)
        self.assertIn('"khuon": "cu_ke"', ME.SCRIPT_TASK_CU_KE)
        self.assertNotIn("chữ ký", ME.SCRIPT_TASK_CU_KE)

    def test_khong_gan_chu_ky(self):
        nar = {"parts": [{"part": "cta", "cau": ["Vào nhóm nhé."]}]}
        r = types.SimpleNamespace(cu_ga=False, cu_ke=True, s={}, ep_dir=Path("/khong-co"))
        self.assertIs(ME.dat_chu_ky(r, nar), nar)

    def test_validate_ca_tap(self):
        ep, C = mau()
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, VH_FP_DIR=t, VH_MODE="edit"), \
                mock.patch.object(AR, "all_fingerprints", return_value=[]):
            d = Path(t) / ep["id"]
            d.mkdir()
            for f in ("episode.json", "canh.json", "credits.json"):
                (d / f).write_text((MAU / f).read_text(encoding="utf-8"), encoding="utf-8")
            (d / "research.json").write_text('{"facts": []}', encoding="utf-8")
            self.assertEqual([x for x in ME.validate(d / "episode.json") if not x.startswith("cảnh báo")], [])

    def test_lenh_nhan_khuon(self):
        for f in ("make_episode.py", "make_batch.py"):
            o = subprocess.run([sys.executable, str(ROOT / "scripts" / f), "--help"], capture_output=True, text=True).stdout
            self.assertIn("{v6,cu_ga,cu_ke", o)


if __name__ == "__main__":
    unittest.main()
