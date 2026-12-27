"""Hai điều Sếp chốt 27/12/2026: ảnh thật được có bàn tay hoặc người không rõ mặt (rõ mặt vẫn cấm, ảnh AI không vẽ tay); bố cục to là mặc định của tập Cú Diễn mới."""
import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import doan_phim as DP  # noqa: E402
import gen_image  # noqa: E402
import image_check as IC  # noqa: E402
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import pixabay_media as PM  # noqa: E402
import vh_paths  # noqa: E402

TOT = dict(main_subject=True, matches=True, people=False, text=False, forbidden=False, map=False, old=False, why="ổn", _model="thu")
LUAT_CU = ["người", "bàn tay", "khuôn mặt", "chữ tiếng Anh"]


class NguoiTrongAnh(unittest.TestCase):
    def nhin(self, v, **spec):
        """vision_ok với phán quyết giả của máy nhìn -> (nhận?, câu hỏi đã gửi)"""
        with mock.patch.object(PM.DM, "nhin", return_value={**TOT, **v}) as m:
            ok, vi = PM.vision_ok(None, dict(subject="laptop", meaning="gõ máy", **spec))
        return ok, vi, m.call_args.args[0]

    def test_ro_mat_thi_chan_moi_kieu_cham(self):
        for cham in ({"cham": "mat_thuong"}, {}):
            for fb in (LUAT_CU, ["chữ tiếng Anh"], []):  # tập không khai gì vẫn cấm rõ mặt
                ok, vi, _ = self.nhin({"people": True}, forbid=fb, **cham)
                self.assertFalse(ok)
                self.assertIn("rõ mặt", vi)

    def test_ban_tay_lung_nguoi_thi_qua(self):
        for cham in ({"cham": "mat_thuong"}, {}):
            ok, _, hoi = self.nhin({}, forbid=LUAT_CU, **cham)
            self.assertTrue(ok)
            cam = next(x for x in hoi.splitlines() if x.startswith("Điều cấm"))
            self.assertIn(PM.CAM_MAT, cam)
            self.assertIn("chữ tiếng Anh", cam)
            self.assertNotIn("bàn tay", cam)  # tập khai theo luật cũ: không để máy loại ảnh vì có tay
            for x in ("bàn tay", "sau lưng", "cắt trên vai"):
                self.assertIn(x, hoi)

    def test_anh_ai_van_cam_tay(self):
        ok, vi, hoi = self.nhin({"people": True}, forbid=["chữ tiếng Anh"], cham="mat_thuong", ai=True)
        self.assertFalse(ok)
        self.assertIn("tay", vi)
        self.assertIn("Điều cấm: người, bàn tay", hoi)
        self.assertIn("NO hands", gen_image.STYLE)

    def test_loc_theo_tag(self):
        cam = PM.cam_nguoi(LUAT_CU)
        for tags in ("hands, typing, laptop", "woman, back, street", "man, office, computer", "finger, phone"):
            self.assertIsNone(PM.banned({"id": 1, "tags": tags}, cam), tags)
        for tags in ("woman, portrait, beauty", "face, man", "girl, smiling"):
            self.assertEqual(PM.banned({"id": 1, "tags": tags}, cam), "people", tags)

    def test_anh_de_lo_mat_xep_sau(self):
        self.assertTrue(PM.de_lo_mat({"tags": "woman, office"}))
        for tags in ("woman, hands, laptop", "man, from behind", "laptop, desk"):
            self.assertFalse(PM.de_lo_mat({"tags": tags}), tags)

    def test_doan_phim(self):
        for loai in ("man_hinh", "phim"):
            cam = DP._cam({"loai": loai, "cam": ["bàn tay", "thú cưng"]}, [])
            self.assertEqual(cam, [PM.CAM_MAT, "thú cưng"])

    def test_kiem_anh_trong_o(self):
        tay, mat = {"co_nguoi_hoac_tay": True, "co_nguoi_ro_mat": False}, {"co_nguoi_hoac_tay": True, "co_nguoi_ro_mat": True}
        self.assertFalse(IC.nguoi_bi_cam(tay, ai=False))
        self.assertTrue(IC.nguoi_bi_cam(tay, ai=True))
        self.assertTrue(IC.nguoi_bi_cam(mat, ai=False))

    def test_de_giao_moi_khuon(self):
        for ten in ("WRITER_HEAD", "WRITER_HEAD_V6", "WRITER_HEAD_CU_GA", "WRITER_HEAD_CU_KE"):
            de = getattr(ME, ten)
            self.assertIn(ME.DAN_NGUOI, de, ten)
            self.assertNotIn("dan_nguoi", de)


class BoCucMacDinh(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        p = mock.patch.object(vh_paths, "out_root", return_value=self.d / "outputs")
        p.start()
        self.addCleanup(p.stop)
        goc = ROOT / "examples" / "mau_v6_dong_goi"
        self.ep = json.loads((goc / "episode.json").read_text(encoding="utf-8"))
        self.C = json.loads((goc / "canh.json").read_text(encoding="utf-8"))
        self.C.pop("bo_cuc")
        self.f = self.d / "episode.json"
        self.ghi()

    def ghi(self):
        self.f.write_text(json.dumps(self.ep, ensure_ascii=False), encoding="utf-8")
        (self.d / "canh.json").write_text(json.dumps(self.C, ensure_ascii=False), encoding="utf-8")

    def canh(self):
        return json.loads((self.d / "canh.json").read_text(encoding="utf-8"))

    def khong_dung(self):
        truoc = (self.d / "canh.json").read_bytes()
        self.assertIsNone(K.dat_bo_cuc(self.f))
        self.assertEqual((self.d / "canh.json").read_bytes(), truoc)

    def test_tap_moi(self):
        self.assertEqual(K.dat_bo_cuc(self.f), "lon")
        C = self.canh()
        self.assertEqual(C, {**self.C, "bo_cuc": "lon"})
        self.assertEqual(K.ghep(self.ep, C, K._caps_gia(self.ep, C), dang_ao=C.get("dang_moi"))[0]["boCuc"], "lon")

    def test_tap_da_khoa_asset_de_nguyen(self):
        (self.d / "asset.lock.json").write_text("{}")
        self.khong_dung()

    def test_tap_da_co_final_de_nguyen(self):
        o = self.d / "outputs" / self.ep["id"]
        o.mkdir(parents=True)
        (o / f"{self.ep['id']}-FINAL.mp4").write_bytes(b"")
        self.khong_dung()

    def test_bua_cuoi_va_khuon_khac_de_nguyen(self):
        goc = copy.deepcopy(self.ep)
        self.ep["segments"][-1]["phrases"][0]["goBua"] = True
        self.ghi()
        self.khong_dung()
        self.ep = {**goc, "khuon": "cu_ke"}
        self.ghi()
        self.khong_dung()

    def test_khai_san_thi_giu(self):
        self.C["bo_cuc"] = "goc"
        self.ghi()
        self.assertEqual(K.dat_bo_cuc(self.f), "goc")
        self.assertEqual(self.canh()["bo_cuc"], "goc")

    def test_nguoi_viet_lo_bo_thi_tra_lai(self):
        (self.d / "asset.lock.json").write_text("{}")
        self.assertEqual(K.dat_bo_cuc(self.f, "lon"), "lon")
        self.assertEqual(self.canh()["bo_cuc"], "lon")

    def test_bai_mau_va_de_giao(self):
        self.assertIn('"bo_cuc": "lon"', ME.WRITER_HEAD_V6)


if __name__ == "__main__":
    unittest.main()
