"""Phần thống nhất khi ghép các đợt 27/12/2026: một chỗ khai kênh, một cách khai ảnh màn hình, cảnh mời xoay vòng, khuôn mặc định v6, v5 chưa chiếu đoạn phim.
Chạy: .venv/bin/python -m unittest tests.test_ghep_2712      (không mạng, không render)"""
import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import asset_tap as AT  # noqa: E402
import canh_man_hinh as MH  # noqa: E402
import doan_phim as DP  # noqa: E402
import kenh  # noqa: E402
import khuon  # noqa: E402
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import pixabay_media as PM  # noqa: E402


def mau(m):
    return tuple(json.loads((ROOT / "examples" / m / f"{f}.json").read_text(encoding="utf-8")) for f in ("episode", "canh"))


def ghep(ep, C):
    return K.ghep(ep, C, K._caps_gia(ep, C))


class DemHinh(unittest.TestCase):
    def test_nhan_canh_khong_phai_la_hinh(self):
        import dem_hinh
        sc = {"beats": [{"start": 0, "end": 3, "cards": [{"kieu": "trang_web+cu:may_tinh+trang.png", "src": "episodes/thu/trang.png"}]}]}
        self.assertEqual([m["src"] for m in dem_hinh._muc_scene(sc)], ["episodes/thu/trang.png"])


class Kenh(unittest.TestCase):
    def test_moi_khuon_doc_mot_cho(self):
        for m, kieu in (("mau_v6_chup_anh", "ghim_nhom"), ("mau_cu_ke_anh_mien_phi", "moi_nhom")):
            with mock.patch.object(kenh, "nhom", return_value={"ten": "Nhóm Thử Của Bạn", "link": ""}):
                s = json.dumps(next(c for c in ghep(*mau(m))[0]["canh"] if c["kieu"] == kieu or c.get("id") == "moi"), ensure_ascii=False)
            self.assertIn("Thử", s)
            self.assertNotRegex(s, r"https?:|www\.")

    def test_ten_dang_dung_vua_ca_hai_the_moi(self):
        self.assertTrue(kenh.nhom()["ten"])
        for m in ("mau_v6_chup_anh", "mau_cu_ke_anh_mien_phi", "mau_cu_ga_gio_qua"):
            ghep(*mau(m))

    def test_chia_hai_dong(self):
        self.assertEqual(kenh.hai_dong("Một Hai Ba Bốn"), ["Một Hai", "Ba Bốn"])
        self.assertEqual(" ".join(kenh.hai_dong()), kenh.nhom()["ten"])


class CanhMoiXoayVong(unittest.TestCase):
    def ket(self, ep, C):
        return K.ban_do(ep, *ghep(ep, C))["v6"]["ket"]

    def test_moi_bien_the_mot_khung_ket(self):
        ep, C = mau("mau_v6_chup_anh")
        o = next(c for c in C["canh"] if c["kieu"] == "ghim_nhom")
        self.assertEqual(self.ket(ep, C), "ghim_nhom")  # mặc định không đổi: tập đã dựng giữ nguyên dấu vân tay
        ra = set()
        for d in K.DANG_GHIM:
            for b in ("phai", "trai"):
                o.update(dang=d, ben=b)
                ra.add(self.ket(ep, C))
        self.assertEqual(len(ra), 6)

    def thu(self, m, trung):
        """trung lần đầu bị báo trùng khung kết -> (có đổi, dữ liệu)"""
        ep, C = mau(m)
        kq = [{"rules": {"R8_end_frame": {"pass": i >= trung}}} for i in range(20)]
        with mock.patch.object(AT.AR, "check", side_effect=kq):
            return AT.xoay_canh_moi(ep, C), C

    def test_trung_thi_doi_het_thi_giu(self):
        for m in ("mau_v6_chup_anh", "mau_cu_ke_anh_mien_phi"):
            goc = mau(m)[1]
            self.assertEqual(self.thu(m, 0), (False, goc))
            doi, C = self.thu(m, 1)
            self.assertTrue(doi)
            self.assertNotEqual(C, goc)
            self.assertEqual(self.thu(m, 20), (False, goc))  # hết biến thể: để cổng chống lặp báo, không nới luật


class AnhManHinh(unittest.TestCase):
    ANH = "episodes/thu/trang.png"

    def C(self, **k):
        return {"anh": {self.ANH: dict(dict(cau=1, vat="help page", loai="man_hinh"), **k)}}

    def test_chi_mot_cach_khai(self):
        self.assertEqual(AT.loi_khai_anh(self.C(web={"page": "https://example.com/a", "license": "trang công khai"})), [])
        for sai, bao in ((dict(man_hinh="https://example.com/a"), "bỏ trường"), (dict(web={"page": "https://example.com/a"}), "license"),
                         (dict(web={"license": "x"}), "link thẳng"), (dict(loai="anh", web={"page": "https://example.com/a", "license": "x"}), "link thẳng")):
            self.assertTrue(any(bao in x for x in AT.loi_khai_anh(self.C(**sai))), sai)

    def chay(self, chup, web, nhin=(True, "")):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            ep = {"id": "thu", "segments": [{"phrases": [{"text": "Mở trang trợ giúp ra đọc."}]}]}
            with mock.patch.object(AT, "PUB", t / "pub"), mock.patch.object(DP, "chup", chup), mock.patch.object(PM, "vision_ok", return_value=nhin):
                (t / "canh.json").write_text(json.dumps(self.C(web=web)))
                ma = AT._chup_man_hinh(t / "episode.json", ep, self.C(web=web)["anh"], t / "od")
            cr = t / "credits.json"
            return ma, (t / "pub" / self.ANH).exists(), cr.read_text(encoding="utf-8") if cr.exists() else ""

    @staticmethod
    def chup(url, ra, ti_le, den, an):
        from PIL import Image
        ra.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (900, 600), "white").save(ra)
        return dict(chup_luc="2026-01-01 00:00", tieu_de="Trang thử")

    def test_tu_chup_va_ghi_nguon(self):
        w = {"page": "https://example.com/a", "license": "trang công khai"}
        ma, co, cr = self.chay(self.chup, w)
        self.assertEqual((ma, co), (0, True))
        self.assertIn("https://example.com/a", cr)
        self.assertIn("trang công khai", cr)

    def test_khong_lay_duoc_thi_dung(self):
        w = {"page": "https://example.com/a", "license": "x"}
        self.assertEqual(self.chay(mock.Mock(side_effect=DP.LoiQuay("trang bắt đăng nhập")), w)[:2], (3, False))
        self.assertEqual(self.chay(self.chup, w, (False, "chữ quảng cáo che trang"))[:2], (3, False))
        self.assertEqual(self.chay(self.chup, w, (False, PM.CHUA_CHAM))[:2], (AT.MAY_NHIN_LOI, False))

    def test_anh_dung_lai_bao_truoc_khi_co_file(self):
        B = {"cau": [{"cau": 1, "anh": ["a.jpg", "a.jpg"]}, {"cau": 1, "anh": ["a.jpg"]}, {"cau": 8, "anh": ["a.jpg", "b.jpg"]}]}
        self.assertEqual([x[:31] for x in AT.anh_lap(B)], ["ảnh a.jpg dùng 2 lần (câu 1 và "])
        ep, C = mau("mau_cu_ke_anh_mien_phi")
        self.assertEqual(AT.anh_lap(AT.lap(ep, C)), [])

    def sua(self, ma):
        """chạy asset_step với mã trả về lần lượt `ma` -> (mã dừng, các lời giao sửa)"""
        with tempfile.TemporaryDirectory() as t:
            t, ds, giao = Path(t), list(ma), []
            (t / "asset.log").write_text("[ASSET] LỖI chuyện lượt trước\n", encoding="utf-8")

            def sh(cmd, log):
                with log.open("a", encoding="utf-8") as f:
                    f.write("[ASSET] LỖI ảnh màn hình x bị máy nhìn loại: không thấy đoạn cần\n")
                return ds.pop(0)
            r = mock.Mock(ep_json=t / "episode.json", no_fix=False, s={}, mk=t, out=t)
            with mock.patch.object(AT, "da_khoa", return_value=(False, "")), mock.patch.object(AT, "kiem", return_value=["thiếu ảnh x"]), mock.patch.object(ME, "sh", sh), \
                    mock.patch.object(ME, "het_may_ve", return_value=[]), mock.patch.object(ME, "writer", lambda r, v, ten, **k: giao.append((ten, v))), \
                    mock.patch.object(ME, "stop", side_effect=lambda r, m, *a: sys.exit(m)):
                try:
                    ME.asset_step(r)
                except SystemExit as x:
                    return x.code, giao
            return None, giao

    def test_sua_hai_luot_kem_ly_do_may_nhin(self):
        ma, giao = self.sua([3, 3, 0])
        self.assertEqual((ma, [g[0] for g in giao]), (None, ["asset_fix", "asset_fix2"]))
        self.assertIn("không thấy đoạn cần", giao[0][1])
        self.assertIn("thiếu ảnh x", giao[0][1])
        self.assertIn("bỏ đoạn phim", giao[0][1])
        self.assertNotIn("chuyện lượt trước", giao[0][1])
        self.assertEqual(self.sua([3, 3, 3])[0], 7)

    def test_cau_doc_nhanh_them_dau_phay_khong_doi_chu(self):
        so = " bước 11: «Pha trà thế này.» đọc nhanh 6.1 tiếng/giây, trần 5.2 · «Rót ra chén.» đọc nhanh 5.6 tiếng/giây"
        for tra, doi, con in (({"Pha trà thế này.": "Pha trà, thế này."}, True, ["Pha trà, thế này."]), ({"Pha trà thế này.": "Pha trà như thế này."}, False, []), ({}, False, [])):
            with tempfile.TemporaryDirectory() as t:
                f = Path(t) / "episode.json"
                f.write_text(json.dumps({"segments": [{"phrases": [{"text": "Pha trà thế này."}, {"text": "Rót ra chén."}]}]}), encoding="utf-8")

                def viet(r, v, ten, tra=tra):
                    self.assertIn("Rót ra chén.", v)
                    ep = json.loads(f.read_text(encoding="utf-8"))
                    for p in ep["segments"][0]["phrases"]:
                        p.update({"ttsEleven": tra[p["text"]]} if p["text"] in tra else {})
                    f.write_text(json.dumps(ep), encoding="utf-8")
                r = mock.Mock(ep_json=f, no_fix=False, s={})
                with mock.patch.object(ME, "writer", viet):
                    self.assertEqual(ME.sua_doc_nhanh(r, so), doi)
                self.assertEqual([p["ttsEleven"] for p in json.loads(f.read_text(encoding="utf-8"))["segments"][0]["phrases"] if "ttsEleven" in p], con)
        r = mock.Mock(no_fix=False, s={"doc_nhanh_fixes": ME.GH["sua_doc_nhanh"]})
        self.assertFalse(ME.sua_doc_nhanh(r, so))
        self.assertFalse(ME.sua_doc_nhanh(mock.Mock(no_fix=False, s={}), "«Rót ra chén.» sai rót"))

    def test_anh_man_hinh_khong_phong_toi_cat_chu(self):
        c = self.C(web={"page": "https://example.com/a", "license": "x"})
        for them, n in (({}, 0), ({"soi": {"x": 50, "y": 50, "to": 1.1}}, 0), ({"soi": {"x": 50, "y": 50, "to": 1.75}}, 1), ({"phong": [["1:a", 0.05, 0.4, 0.9, 0.1]]}, 0), ({"phong": [["1:a", 0.05, 0.4, 0.4, 0.1]]}, 1)):
            self.assertEqual(len(AT.loi_cat_chu({**c, "canh": [{"id": "x", "anh": self.ANH, **them}]})), n, them)

    def test_chup_truoc_khi_tim_kho(self):
        """ảnh màn hình chụp trước; hỏng thì vẫn làm nốt ảnh khác nhưng cả lượt vẫn trượt"""
        m = (ROOT / "scripts" / "asset_tap.py").read_text(encoding="utf-8")
        self.assertLess(m.index("hong = _chup_man_hinh("), m.index("_tim_kho(v, ep"))

    def test_khai_o_canh_ma_thieu_loai(self):
        ep, C = mau("mau_v6_chup_anh")
        C = copy.deepcopy(C)
        c = next(c for c in C["canh"] if c["kieu"] == "anh_lon" and C["anh"][c["anh"]].get("loai") != "man_hinh")
        c["man_hinh"] = True
        with self.assertRaises(K.LoiCanh):
            ghep(ep, C)


class KhuonMacDinh(unittest.TestCase):
    def chon(self, co, khai=None, khuon_cu=None):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "episode.json"
            if co:
                f.write_text(json.dumps({"id": "x", **({"khuon": khuon_cu} if khuon_cu else {})}), encoding="utf-8")
            r = NS(id="x", ep_json=f, s={})
            ME.chon_khuon(r, khai)
            return r.s.get("khuon")

    def test_tap_moi_la_v6_tap_cu_giu_nguyen(self):
        self.assertEqual(self.chon(False), "v6")
        self.assertEqual(self.chon(False, "cu_ke"), "cu_ke")
        self.assertIsNone(self.chon(True))
        self.assertIsNone(self.chon(True, None, "cu_ga"))
        with self.assertRaises(SystemExit):
            self.chon(True, "v6")


class V5ChuaCoDoanPhim(unittest.TestCase):
    def test_bao_loi_de_hieu(self):
        ep = json.loads((ROOT / "examples" / "mau_v5_xep_ke" / "episode.json").read_text(encoding="utf-8"))
        the = next(c for s in ep["segments"] for p in s["phrases"] for c in p.get("cards", []) if c.get("type") == "hienThi")
        khuon.soat_the(the, "thẻ")
        for them in ({"doan": "trang"}, {"image": {**the["image"], "src": "episodes/x/trang.mp4"}}):
            with self.assertRaisesRegex(khuon.KhuonError, "chưa chiếu được đoạn phim"):
                khuon.soat_the({**the, **them}, "thẻ")


if __name__ == "__main__":
    unittest.main()
