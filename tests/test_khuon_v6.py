"""Khuôn v6: mốc neo chữ, luật cú, chống lặp 3 tập, máy khoá asset, kho dùng chung, luồng một lệnh không dừng ở asset."""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import anti_repeat as AR  # noqa: E402
import asset_tap  # noqa: E402
import khuon6 as K  # noqa: E402
from bang_so import BS  # noqa: E402

PUB = ROOT / "remotion-app" / "public"
MAU = [ROOT / "examples" / x for x in ("mau_v6_chup_anh", "mau_v6_dong_goi")]


def mau(i):
    return tuple(json.loads((MAU[i] / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


def ghep(ep, C):
    return K.ghep(ep, C, K._caps_gia(ep))


class Moc(unittest.TestCase):
    def setUp(self):
        self.m = K.Moc([{"text": "tám nghìn tám", "start": 1.0, "end": 2.0, "words": [{"w": "tám", "start": 1.0, "end": 1.2}, {"w": "nghìn", "start": 1.3, "end": 1.5}, {"w": "tám.", "start": 1.6, "end": 2.0}]}])

    def test_neo_chu(self):
        self.assertAlmostEqual(self.m("1:tám-0.5"), 0.5)
        self.assertAlmostEqual(self.m("1:tám#2"), 1.6)
        self.assertAlmostEqual(self.m("E1+0.2"), 2.2)
        self.assertEqual(self.m(["S1", 3]), [1.0, 3.0])

    def test_sai_thi_noi_ro(self):
        for x in ("1:chín", "2:tám", "S9", "@la.x", "abc"):
            with self.assertRaises(K.LoiCanh):
                self.m(x)


class Luat(unittest.TestCase):
    def test_hai_mau_dat_luat(self):
        for i in (0, 1):
            k6, mix = ghep(*mau(i))
            self.assertEqual([x for x in K.soat(k6, mix) if not x.startswith("(nhắc)") and not x.startswith("video ")], [], MAU[i].name)
            self.assertEqual(K.so_la(mau(i)[0], k6), [])

    def sai(self, sua):
        ep, C = mau(1)
        sua(C)
        return " | ".join(K.soat(*ghep(ep, C)))

    def test_bat_loi(self):
        self.assertIn("phải 6–8", self.sai(lambda C: C.update(tro=C["tro"][:3])))
        self.assertIn("không hợp thẻ", self.sai(lambda C: C["tro"][1].update(ten="go_bang")))
        self.assertIn("trong 3 s đầu", self.sai(lambda C: C.update(tro=C["tro"][1:])))

    def test_bua_phai_dung_thu_tu_va_truoc_loi_moi(self):
        ep, C = mau(1)
        a = copy.deepcopy(C)
        a["bua"]["dat"], a["bua"]["gio"] = a["bua"]["gio"], a["bua"]["dat"]
        with self.assertRaises(K.LoiCanh):
            ghep(ep, a)
        C["bua"]["cau"] = 17
        with self.assertRaises(K.LoiCanh):
            ghep(ep, C)

    def test_dang_kho_nguyen_con(self):
        for k, d in K.doc_kho("dang")["dang"].items():
            if not d.get("an"):
                self.assertIsNone(asset_tap._cu_nguyen_con(d), k)

    def test_de_go_cho_ban_dung_yen(self):
        ep, C = mau(1)
        C["bua"]["dat"] = f"S{C['bua']['cau']}"
        b = ghep(ep, C)[0]["bua"]
        self.assertGreaterEqual(b["dat"], b["s"] + 0.35 - 1e-6)

    def test_tro_tu_rut_ngan_khi_the_sap_doi(self):
        ep, C = mau(1)
        k6, _ = ghep(ep, C)
        t = next(c["t"] for c in k6["canh"] if c["t"] > k6["tro"][1]["luc"])
        i = next(i for i, x in enumerate(C["tro"]) if x["ten"] == k6["tro"][1]["ten"])
        C["tro"][i]["giu"] = t - k6["tro"][1]["luc"] + 0.1  # dài quá lúc đổi thẻ 0,1 s
        k6, mix = ghep(ep, C)
        self.assertFalse([x for x in K.soat(k6, mix) if "thẻ đổi trong lúc" in x])

    def test_so_la(self):
        ep, C = mau(1)
        ep["validNumbers"] = [x for x in ep["validNumbers"] if x != "1.000"]
        self.assertTrue(any("1.000" in x for x in K.so_la(ep, ghep(ep, C)[0])))

    def test_bua_mac_dinh_ban_lien(self):
        self.assertEqual(ghep(*mau(1))[0]["bua"]["ban"], "lien")


class ChongLap(unittest.TestCase):
    def fp(self, i):
        ep, C = mau(i)
        return AR.fingerprint_from(ep, K.ban_do(ep, *ghep(ep, C)), hook_type=ep.get("hookType"))

    def test_hai_mau_khac_nhau_that(self):
        a, b = self.fp(0), self.fp(1)
        self.assertNotEqual((a["mo_dau"], a["ket"], a["bgm"]), (b["mo_dau"], b["ket"], b["bgm"]))
        self.assertFalse(set(a["tro"]) & set(b["tro"]))

    def test_3_tap_gan_nhat_chan(self):
        fp = self.fp(1)
        cu = {**fp, "id": "cu"}
        khac = {**fp, "id": "k", "mo_dau": "xe_giay", "end_frame": "v6:nhom", "bgm": "x.mp3", "tro": ["a", "b"]}
        r = AR.luat_v6(fp, [khac, khac, cu])
        self.assertEqual({k for k, v in r.items() if not v["pass"]} >= {"R2_bgm", "R8_end_frame", "R11_tro"}, True)
        self.assertNotIn("R10_mo_dau", r)  # Sếp bỏ luật kiểu mở đầu 24/12/2026
        r = AR.luat_v6(fp, [khac, khac, khac, cu])  # tập thứ 4 thì được
        self.assertEqual([k for k, v in r.items() if not v["pass"]], [])

    def test_du_kieu_cho_3_tap(self):
        self.assertGreaterEqual(len(K.MO_DAU), 4)
        self.assertGreaterEqual(len(K.KET), 4)
        self.assertGreaterEqual(len(K.doc_kho("nhac")["bai"]), 4)


class Kho(unittest.TestCase):
    def test_dang_tro_tieng_du_file(self):
        dang, tro = K.doc_kho("dang")["dang"], K.doc_kho("tro")["tro"]
        for n, d in dang.items():
            for m in ("closed", "open") if d.get("mo_mo") else ("closed",):
                self.assertTrue((PUB / f"{d['src']}_{m}.png").exists(), (n, m))
        for n, t in tro.items():
            self.assertIn(t["dang"], dang, n)
            self.assertTrue(set(t["the"]) <= set(K.KIEU), (n, t["the"]))
            for x in t.get("tieng", []):
                self.assertTrue((PUB / K.SFX / f"{x[0]}.wav").exists(), (n, x[0]))

    def test_nhac_giay_phep(self):
        for b in K.doc_kho("nhac")["bai"]:
            self.assertTrue((PUB / b["file"]).exists(), b["file"])
            self.assertIn(b["giay_phep"], ("CC0", "Pixabay Content License"))
            self.assertFalse(any(x in b["file"] for x in ("_o3", "_o4")), "nhạc giấy phép chưa rõ")
        self.assertEqual({b["khong_khi"] for b in K.doc_kho("nhac")["bai"]}, set(K.doc_kho("nhac")["khong_khi"]))

    def test_moi_kieu_the_deu_co_trong_ma_ve(self):
        ma = "".join((ROOT / "remotion-app" / "src" / "khuon6" / f).read_text(encoding="utf-8") for f in ("Khuon6.tsx", "the_moi.tsx"))
        for k in K.KIEU:
            self.assertRegex(ma, rf"\b{k}:", k)


class DeMuc(unittest.TestCase):
    def test_hinh_de_muc_la_thi_bao_truoc_khi_render(self):
        import re
        tsx = (ROOT / "remotion-app" / "src" / "khuon6" / "Khuon6.tsx").read_text(encoding="utf-8")
        self.assertEqual(set(K.HINH_MUC), set(re.findall(r"^  ([a-z]+): \[\[", tsx, re.M)))
        ep, C = mau(1)
        next(c for c in C["canh"] if isinstance(c.get("muc"), dict))["muc"]["hinh"] = "box"
        with self.assertRaises(K.LoiCanh):
            ghep(ep, C)


class Asset(unittest.TestCase):
    def tap(self, d):
        p = Path(d) / "zz_x"
        p.mkdir()
        ep, C = mau(1)
        (p / "episode.json").write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
        (p / "canh.json").write_text(json.dumps(C, ensure_ascii=False), encoding="utf-8")
        return p / "episode.json"

    def test_khoa_mat_hieu_luc_khi_doi(self):
        with tempfile.TemporaryDirectory() as d:
            e = self.tap(d)
            self.assertFalse(asset_tap.da_khoa(e)[0])
            (e.parent / "asset.json").write_text("{}", encoding="utf-8")
            self.assertFalse(asset_tap.da_khoa(e)[0])
            (e.parent / "asset.lock.json").write_text(json.dumps({"by": "Sếp", "dau": asset_tap.dau(e)}), encoding="utf-8")
            self.assertTrue(asset_tap.da_khoa(e)[0])
            C = json.loads((e.parent / "canh.json").read_text(encoding="utf-8"))
            C["dang"][2]["p"] = "sad"
            (e.parent / "canh.json").write_text(json.dumps(C), encoding="utf-8")
            self.assertFalse(asset_tap.da_khoa(e)[0])

    def test_thieu_anh_thi_khong_khoa(self):
        with tempfile.TemporaryDirectory() as d:
            e = self.tap(d)
            C = (e.parent / "canh.json").read_text(encoding="utf-8").replace("episodes/mau_v6_dong_goi/", "episodes/khong_co/")
            (e.parent / "canh.json").write_text(C, encoding="utf-8")
            (e.parent / "asset.json").write_text("{}", encoding="utf-8")
            self.assertTrue(any("thiếu ảnh" in x for x in asset_tap.kiem(e)))
            self.assertEqual(asset_tap.duyet(e, "Sếp"), 3)
            self.assertFalse((e.parent / "asset.lock.json").exists())

    def test_tap_cu_dung_o_ma_12_chay_tiep(self):
        """có asset.json, chưa có khoá: --resume tự kiểm, đạt thì khoá và đi tiếp; trượt thì chặn; không cần --approve-asset"""
        with tempfile.TemporaryDirectory() as d:
            e = self.tap(d)
            self.assertFalse(asset_tap.tu_khoa(e)[0])  # chưa làm bước asset
            (e.parent / "asset.json").write_text('{"chi_phi_usd": 0.4}', encoding="utf-8")
            with mock.patch.object(asset_tap, "cat_kho", return_value=0) as cat, mock.patch.object(asset_tap, "ghi_to", return_value=({}, ["ảnh lệch câu"])):
                self.assertEqual(asset_tap.tu_khoa(e), (False, ["ảnh lệch câu"]))
                self.assertFalse((e.parent / "asset.lock.json").exists())
                cat.assert_not_called()
            with mock.patch.object(asset_tap, "cat_kho", return_value=0), mock.patch.object(asset_tap, "ghi_to", return_value=({}, [])) as g:
                self.assertEqual(asset_tap.tu_khoa(e), (True, []))
                self.assertEqual(g.call_args[0][1], 0.4)  # giữ tiền đã tiêu
            self.assertEqual(json.loads((e.parent / "asset.lock.json").read_text(encoding="utf-8"))["by"], asset_tap.MAY_KHOA)
            self.assertTrue(asset_tap.da_khoa(e)[0])

    def test_khoa_lai_giu_ten_thu_nghiem(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(asset_tap, "cat_kho", return_value=0):
            e = self.tap(d)
            asset_tap.khoa(e, "THU NGHIEM a")
            asset_tap.khoa(e)
            self.assertTrue(asset_tap.thu_nghiem(e))
            asset_tap.khoa(e, "Sếp")
            asset_tap.khoa(e)
            self.assertFalse(asset_tap.thu_nghiem(e))

    def test_dung_khong_chay_khi_asset_truot(self):
        """build v6 (không phải --thu): asset trượt máy tự kiểm thì thoát 3, chưa soát lời, chưa đọc giọng, chưa dựng"""
        import argparse
        import build_episode as BE
        import dung_v6 as D
        with tempfile.TemporaryDirectory() as d:
            e, t = self.tap(d), Path(d)
            with mock.patch.object(D.active, "use"), mock.patch.object(D.active, "src_dir", return_value=t / "s"), mock.patch.object(D.active, "pub_dir", return_value=t / "p"), \
                    mock.patch.object(D.vh_paths, "out_root", return_value=t / "o"), mock.patch.object(asset_tap, "tu_khoa", return_value=(False, ["ảnh lệch câu"])), \
                    mock.patch.object(BE, "script_review_check") as c0, mock.patch.object(BE, "build_audio_pack") as giong:
                self.assertEqual(D.dung(e, argparse.Namespace(thu=False)), D.ASSET_TRUOT)
            c0.assert_not_called()
            giong.assert_not_called()

    def test_lam_tran_tien_cong_don_va_kiem_truot_khong_khoa(self):
        """không còn người xem giữa các lượt nên trần tính dồn cả tập; máy tự kiểm trượt thì mã 3, không khoá; đạt thì khoá, mã 0"""
        import build_episode as BE
        import pixabay_media as PM
        with tempfile.TemporaryDirectory() as d:
            e = self.tap(d)
            C = (e.parent / "canh.json").read_text(encoding="utf-8").replace("episodes/mau_v6_dong_goi/", "episodes/khong_co/")
            (e.parent / "canh.json").write_text(C, encoding="utf-8")
            (e.parent / "asset.json").write_text('{"chi_phi_usd": 1.99}', encoding="utf-8")
            khoa = e.parent / "asset.lock.json"
            with mock.patch.object(asset_tap.vh_paths, "out_root", return_value=Path(d) / "o"), mock.patch.object(asset_tap, "_tim_kho", return_value=None), \
                    mock.patch.object(BE, "ensure_nr_key"), mock.patch.object(PM, "resolve", return_value={"loi_nhin": []}), mock.patch.object(asset_tap, "_ep_anh", return_value=e), \
                    mock.patch.object(asset_tap.subprocess, "run") as ve:
                self.assertEqual(asset_tap.lam(e, 2.0), 5)
                ve.assert_not_called()
                self.assertFalse(khoa.exists())
                with mock.patch.object(asset_tap, "cat_kho", return_value=0):
                    with mock.patch.object(asset_tap, "ghi_to", return_value=(dict(tro=[], dang=[], dang_moi=[]), ["thiếu nguồn"])):
                        self.assertEqual(asset_tap.lam(e, 99.0), 3)
                    self.assertFalse(khoa.exists())
                    with mock.patch.object(asset_tap, "ghi_to", return_value=(dict(tro=[], dang=[], dang_moi=[]), [])):
                        self.assertEqual(asset_tap.lam(e, 99.0), 0)
                    self.assertTrue(khoa.exists())

    def test_final_can_loi_sep_khoa(self):
        import narration as nr
        with tempfile.TemporaryDirectory() as d:
            e = self.tap(d)
            cau = [p["text"] for s in mau(1)[0]["segments"] for p in s["phrases"]]
            for khoa, chu in ((None, "chưa được Sếp duyệt"), ({"cau": cau[:-1] + ["Khác."]}, "lệch lời"), ({"cau": cau}, None)):
                with mock.patch.object(nr, "lock_valid", return_value=khoa):
                    vi = asset_tap.khong_final(e)
                self.assertIn(chu, vi) if chu else self.assertIsNone(vi)

    def test_nhac_khac_3_tap_gan(self):
        ep, C = mau(1)
        het = [b["file"] for b in K.doc_kho("nhac")["bai"] if b["khong_khi"] == C["khong_khi"]]
        with mock.patch.object(AR, "previous", return_value=[{"id": "a", "bgm": f} for f in het][:3]):
            self.assertNotIn(asset_tap.chon_nhac(ep, C)["file"], het)

    def test_kho_khong_lay_anh_3_tap_gan(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.jpg").write_bytes(b"x")
            m = dict(loai="anh", ma="m1", file="a.jpg", vat="receipt", tu_khoa=["receipt"], tap=["gan"], _goc=d)
            with mock.patch.object(asset_tap, "kho_doc", return_value=[m]):
                with mock.patch.object(asset_tap, "_gan_day", return_value=[{"id": "gan"}]):
                    self.assertIsNone(asset_tap._tim_kho({"vat": "receipt"}, "moi", set()))
                with mock.patch.object(asset_tap, "_gan_day", return_value=[{"id": "khac"}]):
                    self.assertEqual(asset_tap._tim_kho({"vat": "receipt"}, "moi", set())["ma"], "m1")


class AnhCam(unittest.TestCase):
    """3 ảnh từng lọt qua máy lọc: quả địa cầu có chữ và Biển Đông, lịch 2016, logo Twitter chim xanh. Không cất ảnh trong git:
    kiểm bằng mã ảnh, tags thật và phán quyết thật của máy nhìn ghi lại 22/12/2026."""
    GLOBE = dict(id=7510104, provider="pixabay", tags="globe, map, world map")
    LICH = dict(id=1867752, provider="pixabay", tags="workspace, desk, tablet, calendar, keyboard, smartphone, notebook, pen, office, planner, schedule")
    CHIM = dict(id=292988, provider="pixabay", tags="social media, connection, icons, internet, online, communication, concept, network, networking")

    def test_loai_dich_danh(self):
        import pixabay_media as PM
        for h in (self.GLOBE, self.LICH, self.CHIM):
            self.assertEqual(PM.banned(dict(h, tags="x"), []), "loai")

    def test_loai_theo_tags_du_ma_khac(self):
        import pixabay_media as PM
        self.assertEqual(PM.banned(dict(self.GLOBE, id=1), []), "map")
        for h in (self.LICH, self.CHIM):  # tags thật của hai ảnh này không lộ gì: phải nhờ máy nhìn (test_nhin_that) hoặc mã ảnh
            self.assertIsNone(PM.banned(dict(h, id=1), [], "mat_thuong"))
        for tg in ("calendar, 2016, date", "twitter, phone"):
            self.assertEqual(PM.banned(dict(id=1, tags=tg), [], "mat_thuong"), "old")
        self.assertIsNone(PM.banned(dict(id=2, tags="receipt, grocery, shopping"), [], "mat_thuong"))
        self.assertEqual(PM.banned(dict(id=8932545, tags="ai generated, living room"), [], "mat_thuong"), "ai")
        self.assertIsNone(PM.cam_ban_do("bordeaux", "flagship store", "roadmap"))  # chỉ bắt trọn từ

    def test_may_nhin_co_truong_rieng(self):
        import pixabay_media as PM
        tot = dict(main_subject=True, matches=True, people=False, text=False, forbidden=False, map=False, old=False)
        self.assertTrue(PM.ket_luan_nhin(tot, {}))
        for k in ("map", "old"):
            self.assertFalse(PM.ket_luan_nhin(dict(tot, **{k: True}), {}), k)
            self.assertIn(f'"{k}"', PM.VISION_Q_NHE)

    def test_canh_json_khong_duoc_xin(self):
        ep, C = mau(1)
        self.assertEqual(asset_tap.loi_khai_anh(C), [])
        k = next(iter(C["anh"]))
        for sua in ({"vat": "globe"}, {"tu_khoa": ["world map"]}, {"y": "lá cờ trên bàn"}, {"tu_khoa": ["calendar 2016"]}, {"tu_khoa": ["twitter logo"]}):
            D = copy.deepcopy(C)
            D["anh"][k].update(sua)
            self.assertEqual(len(asset_tap.loi_khai_anh(D)), 1, sua)

    def test_nhin_that(self):
        """gọi máy nhìn thật trên 3 ảnh gốc; chỉ chạy khi khai VH_ANH_MAU=<thư mục có ben_ban.jpg, lich.jpg, marketing.jpg>"""
        d = os.environ.get("VH_ANH_MAU")
        if not d:
            self.skipTest("chưa khai VH_ANH_MAU")
        import build_episode as BE
        BE.ensure_nr_key()
        for f, v in (("ben_ban.jpg", "globe"), ("lich.jpg", "calendar"), ("marketing.jpg", "smartphone")):
            ok, vi = asset_tap._nhin_anh(Path(d) / f, dict(vat=v, cau=1), mau(1)[0])
            self.assertFalse(ok, f"{f}: {vi}")


class DungYen(unittest.TestCase):
    def test_so_chot_mo_dau(self):
        ep, C = mau(1)
        k6, _ = ghep(ep, C)
        a, b = k6["canh"][:2]
        self.assertGreaterEqual(K.chot_mo_dau(a, b["t"]), K.CHOT_YEN - 0.01)
        a["m"]["them"] = b["t"] - 0.7  # đúng lỗi từng gặp: hiện 0,5 s rồi trượt đi
        self.assertIn("số chốt của câu mở đầu", " | ".join(K.soat(k6, _)))

    def test_xe_giay_co_so_mat_sau(self):
        c = dict(kieu="xe_giay", sau=["Về tay", "hụt?"], m=dict(so=1.0, xe=2.7))
        self.assertEqual(K.chot_mo_dau(c, 3.4), 1.5)
        self.assertEqual(K.chot_mo_dau(dict(c, sau=["Còn", "80 USD"]), 3.4), 0.5)


class CotTien(unittest.TestCase):
    def cot(self, *so, **k):
        return K.cot_theo_ti_le(dict(id="c", cot=[dict(so=s, **k) for s in so]))["cot"]

    def test_dung_ti_le(self):
        a, b, c = self.cot("100 USD", "+20 USD", "+ thêm")
        self.assertAlmostEqual(a["h"] / b["h"], 5, 2)
        self.assertTrue(c["ro"])  # không có số: nét đứt, không giả vờ là một mức
        x, y = self.cot("1.000 USD", "250")
        self.assertAlmostEqual(x["h"] / y["h"], 4, 2)

    def test_khac_don_vi_thi_bao_loi(self):
        with self.assertRaises(K.LoiCanh):
            self.cot("100 USD", "20%")
        with self.assertRaises(K.LoiCanh):
            self.cot("thêm", "nữa")


class TheTrong(unittest.TestCase):
    def test_mang_phang_khong_phai_noi_dung(self):
        import numpy as np
        import qa_safe as Q
        phang = np.zeros((40, 228, 326, 3), np.uint8)
        phang[:] = (74, 122, 168)
        cot = phang.copy()
        cot[:, 100:, 200:] = (204, 107, 73)  # thêm một cột màu trơn: vẫn là khoảng trống
        day = phang.copy()
        day[:, ::12, ::3] = 255
        self.assertGreater(Q.khoang_trong(phang, 5, 3.0)["max"], .9)
        self.assertGreater(Q.khoang_trong(cot, 5, 3.0)["max"], .16)
        self.assertLess(Q.khoang_trong(day, 5, 3.0)["max"], .05)


class DangAn(unittest.TestCase):
    def test_6_dang_bi_an(self):
        self.assertEqual({k for k, v in K.doc_kho("dang")["dang"].items() if v.get("an")}, {"curious", "shocked", "pointing", "magnifier", "eureka", "sign"})
        ep, C = mau(1)
        C["dang"][0]["p"] = "shocked"
        self.assertTrue(any("shocked" in x for x in K.dang_an(C)))


class ThuNghiem(unittest.TestCase):
    def test_duyet_thu_khong_ra_final(self):
        with tempfile.TemporaryDirectory() as d:
            ep = Path(d) / "episode.json"
            for by, mong in (("THU NGHIEM - khong phai Sep duyet", True), ("Thử nghiệm", True), ("Sếp", False)):
                (Path(d) / "asset.lock.json").write_text(json.dumps({"by": by}), encoding="utf-8")
                self.assertEqual(asset_tap.thu_nghiem(ep), mong, by)


class MotLenh(unittest.TestCase):
    def buoc_asset(self, rc):
        """chạy asset_step khi asset chưa khoá và asset_tap.py trả mã rc -> (mã dừng hoặc None, số lượt gọi)"""
        import make_episode as ME
        r = mock.Mock(ep_json=Path("x"), id="t", no_fix=True, s={}, mk=Path("/x"), out=Path("/x"))
        with mock.patch.object(asset_tap, "da_khoa", return_value=(False, "")), mock.patch.object(ME, "sh", return_value=rc) as sh, \
                mock.patch.object(ME, "stop", side_effect=lambda r, ma, *a: sys.exit(ma)):
            try:
                ME.asset_step(r)
            except SystemExit as x:
                return x.code, sh.call_count
        return None, sh.call_count

    def test_buoc_asset_khong_dung_cho_duyet(self):
        """Sếp bỏ cổng duyệt tờ asset 23/12/2026 (trước đây dừng mã 12)"""
        import make_episode as ME
        self.assertEqual(self.buoc_asset(0), (None, 1))
        with mock.patch.object(asset_tap, "da_khoa", return_value=(True, "ok")), mock.patch.object(ME, "sh") as sh:
            ME.asset_step(mock.Mock(ep_json=Path("x"), s={}))
            sh.assert_not_called()

    def test_bao_cao_nhac_duyet_truoc_khi_dang(self):
        import make_episode as ME
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            q = dict(round=1, gates_ok=True, diem=90, ket_luan="ĐẠT", muc_phu={}, mp4=str(d / "a.mp4"), issues=[], sec=1.0, **{"pass": True})
            r = mock.Mock(id="t", v6=True, mk=d, out=d, ep_dir=d, ep_json=d / "episode.json", s=dict(qc=[q], ai_calls=dict(neon=0, opus=0), steps=[]))
            for vi, chu in (("lời chưa được Sếp duyệt (khoá lời)", "KHÔNG có (lời chưa được Sếp duyệt"), (None, "t-FINAL.mp4")):
                with mock.patch.object(asset_tap, "khong_final", return_value=vi):
                    ME.write_report(r)
                t = (d / "BAO_CAO.md").read_text(encoding="utf-8")
                self.assertIn(chu, t)
                self.assertIn("duyệt trước khi đăng", t)

    def test_buoc_asset_may_van_chan(self):
        self.assertEqual(self.buoc_asset(3)[0], 7)  # máy tự kiểm trượt
        self.assertEqual(self.buoc_asset(5)[0], 5)  # quá trần tiền

    def test_loi_khoa_pham_luat_chu_thi_dung_truoc_khi_goi_opus(self):
        """chạy thử 22/12: lời khoá còn từ giọng hay đọc sai, câu 13 từ; lượt đầu tốn 2 lượt Opus mới biết, --resume thì lọt luôn"""
        import make_episode as ME
        class R:  # noqa: E306
            v6, id, ep_dir, ep_json, s = True, "x", Path("/khong_co"), ROOT / "examples/mau_v6_chup_anh/episode.json", {}
        nar = {"parts": [{"part": "hook", "cau": ["Bạn đều bán được hàng cho khách Mỹ phải không?"]}], "hookType": "cau_hoi"}
        with mock.patch.object(ME.nr, "lock_valid", return_value={"sha": "1", "cau": []}), mock.patch.object(ME.nr, "load", return_value=nar), \
                mock.patch.object(AR, "previous", return_value=[{"hook_type": "tinh_huong"}, {"hook_type": "cau_hoi"}]), \
                mock.patch.object(ME, "writer") as w, mock.patch.object(ME, "stop", side_effect=SystemExit(11)) as st:
            with self.assertRaises(SystemExit):
                ME.script_step(R())
        w.assert_not_called()
        self.assertNotIn("tập gần nhất", st.call_args[0][3])  # trùng kiểu mở đầu không còn là lỗi
        self.assertIn("đều", st.call_args[0][3])

    def test_duyet_lai_loi_thi_go_khoa_cu(self):
        """chạy thử 22/12: duyệt lời mới xong luồng vẫn dựng lời cũ vì khoá của file cảnh còn nguyên"""
        import make_episode as ME
        class R:  # noqa: E306
            v6, id, ep_dir, ep_json, save = False, "x", Path("/khong_co"), ROOT / "examples/mau_v6_chup_anh/episode.json", staticmethod(lambda: None)
        R.s = {"locked_sha": "loi_cu"}
        with mock.patch.object(ME.nr, "lock_valid", return_value={"sha": "1", "cau": ME.ep_lines(R.ep_json)}):
            self.assertIn("dùng lại", ME.script_step(R()))
        self.assertEqual((R.s.get("locked_sha"), R.s["unlocks"]), (None, ["loi_cu"]))

    def test_loi_nhac_nguoi_viet_du_bang(self):
        import make_episode as ME
        t = ME.writer_system_file(True).read_text(encoding="utf-8")
        dang = K.doc_kho("dang")["dang"]
        for k in [*K.KIEU, *(k for k, v in K.doc_kho("tro")["tro"].items() if not dang[v["dang"]].get("an"))]:
            self.assertIn(f"`{k}`", t)
        self.assertNotIn("`shocked`", t)  # 6 dáng đã ẩn không được mời dùng
        self.assertNotEqual(ME.writer_system_file(), ME.writer_system_file(True))

    def test_so_tren_the_phai_co_nguon(self):
        import make_episode as ME
        with tempfile.TemporaryDirectory() as d:
            ep, C = mau(1)
            (Path(d) / "research.json").write_text('{"x": "10%, 20%, 1.000 USD, 100 USD"}', encoding="utf-8")
            C["canh"][3]["nhan"] = "77 USD"
            (Path(d) / "canh.json").write_text(json.dumps(C, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any("77" in x for x in ME.lint_numbers(ep, Path(d))))

    def test_phu_de_cau_bua_dai_thi_tach_mot_dong(self):
        import khuon6 as K
        def cap(t, hl=()):
            return dict(text=t, hl=list(hl), words=[dict(w=w, start=i * .2, end=i * .2 + .2) for i, w in enumerate(t.split(" "))])
        self.assertIsNone(K.tach_cau_bua(cap("Nhớ nhé: giấy lót, băng keo, rồi tới tem.")))
        self.assertEqual(K.tach_cau_bua(cap("Trước khi dán thùng, xem hộp có chỗ trống nào chưa.", ["xem hộp"]))["chu"], "xem hộp có chỗ trống nào chưa.")
        r = K.tach_cau_bua(cap("Trước khi dán thùng nhớ xem hộp có chỗ trống nào chưa.", ["nhớ xem hộp"]))
        self.assertLessEqual(len(r["chu"]), 42)
        self.assertNotIn(r["tu"], (5, 6))

    def test_khuon_cu_khong_doi(self):
        import bang_so
        self.assertFalse(bang_so.la_khuon_moi({"khuon": "v6"}))
        self.assertFalse(bang_so.la_khuon_moi({}))
        self.assertTrue(bang_so.la_khuon_moi({"khuon": "v5"}))

    def test_go_bua_khung_chu_tat_mac_dinh(self):
        import xoay_vong as xv
        e = {"id": "t", "khuon": "v5", "segments": [{"id": "a", "phrases": [{"text": "x", "cards": [{"type": "khungCuoi", "kieu": "auto", "key": "k", "image": {"src": "a.jpg"},
             "items": [{"text": "a", "at": "x"}], "moi": "m", "moiAt": "x"}]}]}]}
        with mock.patch.object(xv, "hop", return_value=["go_bua", "the_nhom"]):
            self.assertEqual(list(xv.chon(e, []).values()), ["the_nhom"])


class CuoiBai(unittest.TestCase):
    """câu tóm ý (gõ búa) -> câu gợi trường hợp riêng -> lời mời (Sếp chốt 23/12/2026)"""

    def bai(self, *cau):
        return {"segments": [{"phrases": [dict(text=t, **({"goBua": True} if b else {})) for t, b in cau]}]}

    def test_thu_tu(self):
        import make_episode as ME
        than, tom, goi, moi = ("Thân.", 0), ("Tóm ý.", 1), ("Vừa bán sỉ vừa bán lẻ thì sao?", 0), ("Vào nhóm nhé.", 0)
        self.assertEqual(ME.thu_tu_cuoi(self.bai(than, tom, goi, moi)), [])
        self.assertEqual(ME.thu_tu_cuoi(self.bai(than, tom, goi, moi, moi)), [])
        self.assertTrue(ME.thu_tu_cuoi(self.bai(than, tom, moi))[0].startswith("cảnh báo"))
        x = ME.thu_tu_cuoi(self.bai(than, tom, than, goi, moi, moi))
        self.assertEqual(len(x), 1)
        self.assertFalse(x[0].startswith("cảnh báo"))

    def test_validate_hai_mau(self):
        """chạy --validate thật, kho dấu vân tay rỗng: hai mẫu đều theo tóm ý -> gợi -> mời và phải qua"""
        with tempfile.TemporaryDirectory() as d:
            for m in MAU:
                n = len([1 for s in json.loads((m / "episode.json").read_text(encoding="utf-8"))["segments"] for _ in s["phrases"]])
                cau = [p for s in json.loads((m / "episode.json").read_text(encoding="utf-8"))["segments"] for p in s["phrases"]]
                self.assertEqual([i for i, p in enumerate(cau) if p.get("goBua")], [n - 3], m.name)
                p = subprocess.run([sys.executable, "scripts/make_episode.py", "--validate", str(m / "episode.json")], cwd=ROOT, capture_output=True, text=True,
                                   env=dict(os.environ, VH_MODE="edit", VH_FP_DIR=d))
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


class TrungKieuMoDau(unittest.TestCase):
    """Sếp bỏ luật «kiểu mở đầu khác 3 tập gần nhất» 24/12/2026: trùng thì qua, các luật chống lặp khác giữ nguyên"""

    def hai_tap(self, khuon, **khac):
        """tập liền trước chỉ giống tập mới ở kiểu mở đầu (câu và thẻ), cộng những mục ghi ở khac"""
        ep, C = mau(1)
        moi = {**AR.fingerprint_from(ep, K.ban_do(ep, *ghep(ep, C)), hook_type="cau_hoi"), "made_at": "2026-02-01", "media": [{"src": "a.jpg", "kind": "photo", "id": "p:1"}]}
        if khuon != "v6":
            moi = {k: v for k, v in moi.items() if k not in ("khuon", "mo_dau", "ket", "tro")}
        cu = {"id": "cu", "made_at": "2026-01-01", "hook_type": "cau_hoi", "mo_dau": moi.get("mo_dau"), "bgm": "bgm/khac.mp3", "end_frame": "v6:khac", "ket": "khac", "tro": ["khac"], "media": []}
        return moi, {**cu, **{k: moi[k] for k in khac.get("giong", ())}}

    def test_chong_lap_v5_v6(self):
        for khuon in ("v5", "v6"):
            moi, cu = self.hai_tap(khuon)
            sach = AR.check(moi, [])["fails"]  # lỗi tự thân của mẫu (nếu có), không phải do so với tập trước
            self.assertEqual(AR.check(moi, [cu])["fails"], sach, khuon)
            self.assertTrue(AR.check(moi, [cu])["rules"]["R1_hook"]["pass"])
            for giong, ma in ({"bgm": "R2_bgm", "media": "R4_media_reuse", "end_frame": "R8_end_frame"} | ({"tro": "R11_tro"} if khuon == "v6" else {})).items():
                self.assertIn(ma, AR.check(*(lambda a, b: (a, [b]))(*self.hai_tap(khuon, giong=(giong,))))["fails"], (khuon, giong))

    def test_thieu_hookType_van_bao(self):
        moi, _ = self.hai_tap("v6")
        r = AR.check({**moi, "hook_type": None}, [])
        self.assertIn("R1_hook", r["fails"])
        self.assertIn("hookType", AR.mo_ta("R1_hook", r["rules"]["R1_hook"]))

    def test_validate(self):
        import make_episode as ME
        for m in ("mau_v6_chup_anh", "mau_khuon_cu"):
            f = ROOT / "examples" / m / "episode.json"
            ep = json.loads(f.read_text(encoding="utf-8"))
            cu = {"id": "cu", "made_at": "2026-01-01", "hook_type": ep["hookType"], "bgm": "bgm/khac.mp3", "media": []}
            if m != "mau_khuon_cu":
                cu.update(mo_dau=json.loads(K.tim_canh(f).read_text(encoding="utf-8"))["canh"][0]["kieu"], ket="khac", tro=["khac"])
            loi = []
            for truoc in ([], [cu]):
                with mock.patch.object(AR, "all_fingerprints", return_value=truoc), mock.patch.object(AR, "thieu_kho", return_value=(False, [])):
                    loi.append([re.sub(r'"vs": .*', "", x) for x in ME.validate(f)])  # "vs" chỉ kể đã so với tập nào
            self.assertEqual(loi[0], loi[1], m)
            with mock.patch.object(AR, "all_fingerprints", return_value=[{**cu, "end_frame": self._ket(f)}]), mock.patch.object(AR, "thieu_kho", return_value=(False, [])):
                self.assertTrue([x for x in ME.validate(f) if x.startswith("chống lặp") and ("khung kết" in x or "R8" in x)], m)

    @staticmethod
    def _ket(f):
        """khung kết thật của mẫu, lấy đúng chỗ --validate đưa vào cổng chống lặp"""
        import make_episode as ME
        ra, goc = [], AR.check
        with mock.patch.object(AR, "check", side_effect=lambda fp, *a: ra.append(fp) or goc(fp, *a)):
            ME.validate(f)
        return ra[0]["end_frame"]

    def test_ke_hoach_lo(self):
        import make_batch as MB
        truoc = [{"id": str(i), "hook_type": "cau_hoi", "bgm": b} for i, b in enumerate(MB.BGM_APPROVED[:2])]
        with mock.patch.object(AR, "all_fingerprints", return_value=truoc):
            ke = list(MB.series_plan(["m1", "m2", "m3"]).values())
        self.assertFalse([k for x in ke for k in x if "hook" in k.lower()])  # người viết tự chọn kiểu
        nhac = [f["bgm"] for f in truoc] + [x["bgmFile"] for x in ke]
        self.assertTrue(all(nhac[i] not in nhac[i - 2:i] for i in range(2, 5)), nhac)

    def test_khong_con_loi_nhac_doi_khac(self):
        self.assertNotIn("mo_dau_khac", json.dumps(BS["chong_lap"]))
        doi = re.compile(r"[Kk]hông (?:được )?lặp kiểu mở đầu|KHÔNG lặp kiểu mở đầu|kiểu mở đầu[^.;|\n]{0,20}khác \**3 tập|khác kiểu mở đầu 3 tập|mo_dau_khac|HOOK_KHAC")
        for f in [*ROOT.glob("*.md"), *ROOT.glob("*.json"), *(ROOT / "docs").rglob("*.md"), *(ROOT / "config").rglob("*.*"), *(ROOT / "scripts").glob("*.py")]:
            if f.suffix in (".md", ".json", ".py"):
                self.assertIsNone(doi.search(f.read_text(encoding="utf-8")), f)


class MotSo(unittest.TestCase):
    def test_do_to_mot_so(self):
        import bang_so
        import dung_v6
        import run_qa
        so = bang_so.BS["video"]["do_to_lufs"]
        self.assertEqual(so, -14.5)
        self.assertEqual(dung_v6.LUFS, so)
        for f in ("dung_v6", "qa_v6", "run_qa", "build_episode", "build_audio"):
            self.assertNotRegex((ROOT / f"scripts/{f}.py").read_text(encoding="utf-8"), r"-14\.0\b|I=-14", f)

    def test_cau_dai_theo_bang_so(self):
        from script_lint import lint_script
        def dai(n, sau=1):
            t = " ".join(["bán"] * n) + "."
            return lint_script("\n".join([t] + ["Bạn bán hàng."] * sau))["long_sentences"]
        self.assertFalse(dai(12))
        self.assertTrue(dai(13))
        self.assertFalse(lint_script("Bạn bán hàng.\n" + " ".join(["bán"] * 14) + ".")["long_sentences"])
        self.assertTrue(lint_script("Bạn bán hàng.\n" + " ".join(["bán"] * 15) + ".")["long_sentences"])

    def test_neon_muc_medium_ca_khi_goi_tay(self):
        """RUBRIC_CHECKER và QUY_TRINH_CHUAN 1c bảo gọi tay scripts/neon.py không kèm --model"""
        import neon
        self.assertEqual({neon.MODEL, *(v[1] for v in neon.STEP_MODELS.values())}, {"gemini-4-neon-medium"})

    def test_vi_du_mo_dau_dung_7_12_tu(self):
        import re
        t = (ROOT / "docs/VIRAL_HOOKS_AND_HUMANIZER.md").read_text(encoding="utf-8")
        vi_du = re.findall(r'- \*"(.+?)"\*', t[t.index("## PHẦN 1"):t.index("## PHẦN 2")])
        self.assertEqual(len(vi_du), 16)  # 8 kiểu, mỗi kiểu 2 ví dụ
        for cau in (c for v in vi_du for c in re.split(r"(?<=[.?!])\s+", v)):
            self.assertTrue(7 <= len(cau.split()) <= 12, f"{len(cau.split())} từ: {cau}")

    def test_tai_lieu_khong_con_luat_cu(self):
        cu = {r"≤ ?22 từ|> 22 từ|`22 từ`|10–16 từ|145–175": "số từ cũ", r"mỗi 10–12 giây": "nhịp cũ", r"Đỏ: JNT duyệt|phải có JNT duyệt": "JNT duyệt",
              r"cổng Sếp duy nhất|[Cc]ổng Boss \d|DỪNG 12|chờ Sếp duyệt tờ asset": "số lần duyệt cũ", r"cho_sep|chờ Sếp quyết\)": "dáng chờ quyết", r"gõ \*\*1 con số": "kết bằng gõ số"}
        import re
        cu.update({r"3 kịch bản|3 phương án|3 [Gg]óc độ|bản Vô địch": "nhiều kịch bản mỗi tập", r"neon-high": "Neon mức High", r"nhép[^|]{0,20}`Rhubarb": "nhép mỏ Rhubarb", r"đỏ đất": "màu nhấn cũ"})
        for p in [*ROOT.glob("*.md"), *ROOT.glob("docs/**/*.md"), *ROOT.glob("scripts/*.py"), ROOT / "assets/kho/dang.json"]:
            t = p.read_text(encoding="utf-8")
            for mau_cu, ten in cu.items():
                self.assertIsNone(re.search(mau_cu, t), f"{p.relative_to(ROOT)}: {ten}")


class NhipHinh(unittest.TestCase):
    """G21: nhịp đổi HÌNH có số riêng, không đi theo luật câu giữ người xem trong LỜI"""

    def nap(self, sua):
        """nạp một bản qa_cuts riêng với bảng số đã sửa, không đụng bản đang dùng"""
        import importlib.util
        import bang_so
        bs = copy.deepcopy(bang_so.BS)
        sua(bs)
        with mock.patch.object(bang_so, "BS", bs):
            spec = importlib.util.spec_from_file_location("qa_cuts_thu", ROOT / "scripts/qa_cuts.py")
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
        return m

    def test_doi_so_cua_loi_khong_doi_nguong_hinh(self):
        m = self.nap(lambda bs: bs["loi"]["dai"].update(giu_nguoi_xem_giay=[40, 50]))
        self.assertEqual(m.g21_rhythm([], 5)["max_sec"], 12)
        m = self.nap(lambda bs: bs["video"].update(hinh_dung_toi_da_giay=9))  # số của hình thì phải ăn
        self.assertEqual(m.g21_rhythm([], 5)["max_sec"], 9)

    def test_g21_canh_bao_khi_qua_12_giay(self):
        import bang_so
        import qa_cuts
        self.assertEqual(bang_so.BS["loi"]["dai"]["giu_nguoi_xem_giay"], [20, 25])
        qua, vua = qa_cuts.g21_rhythm([12.1], 20), qa_cuts.g21_rhythm([12.0], 20)
        self.assertFalse(qua["pass"])
        self.assertEqual(qua["longest_from_to"], [0.0, 12.1])
        self.assertTrue(vua["pass"])
        self.assertFalse(qua["blocking"])  # cảnh báo, không chặn


class LuuYThe(unittest.TestCase):
    """máy chấm từng trừ điểm: chữ VÍ DỤ in hai lần, đồng xu rơi ở câu không nói về tiền, ảnh toà nhà có tên ngân hàng Ý"""

    def test_khong_in_vi_du_hai_lan(self):
        self.assertEqual([K.bo_vi_du(x) for x in ("VÍ DỤ bán", "ví dụ: bán ra", "Về tay tầm", "Ví dụ")], ["Bán", "Bán ra", "Về tay tầm", "Ví dụ"])

    def test_bang_tra_noi_ro_the_co_dong_tien(self):
        self.assertLessEqual(set(K.LUU_Y), set(K.KIEU))
        dong = next(x for x in K.bang_kieu().splitlines() if x.startswith("| `ba_o`"))
        self.assertIn("đồng xu", dong)
        self.assertEqual(dong.count("|"), 6)

    def test_cam_bien_hieu_nuoc_ngoai(self):
        self.assertTrue(any("ngân hàng" in x and "nước ngoài" in x for x in asset_tap.CAM_LUON))


if __name__ == "__main__":
    unittest.main()
