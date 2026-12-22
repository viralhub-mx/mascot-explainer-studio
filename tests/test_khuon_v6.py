"""Khuôn v6: mốc neo chữ, luật cú, chống lặp 3 tập, khoá tờ asset, kho dùng chung, chỗ dừng chờ Sếp trong luồng một lệnh."""
import copy
import json
import os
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
            if not d.get("cho_sep"):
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
        self.assertEqual({k for k, v in r.items() if not v["pass"]} >= {"R2_bgm", "R8_end_frame", "R10_mo_dau", "R11_tro"}, True)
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
            self.assertFalse(asset_tap.da_duyet(e)[0])
            (e.parent / "asset.json").write_text("{}", encoding="utf-8")
            self.assertFalse(asset_tap.da_duyet(e)[0])
            (e.parent / "asset.lock.json").write_text(json.dumps({"by": "Sếp", "dau": asset_tap.dau(e)}), encoding="utf-8")
            self.assertTrue(asset_tap.da_duyet(e)[0])
            C = json.loads((e.parent / "canh.json").read_text(encoding="utf-8"))
            C["dang"][2]["p"] = "sad"
            (e.parent / "canh.json").write_text(json.dumps(C), encoding="utf-8")
            self.assertFalse(asset_tap.da_duyet(e)[0])

    def test_thieu_anh_thi_khong_khoa(self):
        with tempfile.TemporaryDirectory() as d:
            e = self.tap(d)
            C = (e.parent / "canh.json").read_text(encoding="utf-8").replace("episodes/mau_v6_dong_goi/", "episodes/khong_co/")
            (e.parent / "canh.json").write_text(C, encoding="utf-8")
            (e.parent / "asset.json").write_text("{}", encoding="utf-8")
            self.assertTrue(any("thiếu ảnh" in x for x in asset_tap.kiem(e)))
            self.assertEqual(asset_tap.duyet(e, "Sếp"), 3)
            self.assertFalse((e.parent / "asset.lock.json").exists())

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


class ChoSep(unittest.TestCase):
    def test_6_dang_dang_cho(self):
        self.assertEqual({k for k, v in K.doc_kho("dang")["dang"].items() if v.get("cho_sep")}, {"curious", "shocked", "pointing", "magnifier", "eureka", "sign"})
        ep, C = mau(1)
        C["dang"][0]["p"] = "shocked"
        self.assertTrue(any("shocked" in x for x in K.dang_cho_sep(C)))


class ThuNghiem(unittest.TestCase):
    def test_duyet_thu_khong_ra_final(self):
        with tempfile.TemporaryDirectory() as d:
            ep = Path(d) / "episode.json"
            for by, mong in (("THU NGHIEM - khong phai Sep duyet", True), ("Thử nghiệm", True), ("Sếp", False)):
                (Path(d) / "asset.lock.json").write_text(json.dumps({"by": by}), encoding="utf-8")
                self.assertEqual(asset_tap.thu_nghiem(ep), mong, by)


class MotLenh(unittest.TestCase):
    def test_dung_12_cho_sep(self):
        import make_episode as ME
        r = mock.Mock(ep_json=Path("x"), id="t", no_fix=False, s={}, mk=Path("/x"), out=Path("/x"))
        with mock.patch.object(asset_tap, "da_duyet", return_value=(False, "")), mock.patch.object(ME, "sh", return_value=12), \
                mock.patch.object(ME, "stop", side_effect=SystemExit(12)) as st:
            with self.assertRaises(SystemExit):
                ME.asset_step(r)
            self.assertEqual(st.call_args[0][1], 12)
        with mock.patch.object(asset_tap, "da_duyet", return_value=(True, "ok")), mock.patch.object(ME, "sh") as sh:
            ME.asset_step(r)
            sh.assert_not_called()

    def test_loi_khoa_pham_luat_chu_thi_dung_truoc_khi_goi_opus(self):
        """chạy thử 22/12: lời khoá còn từ giọng hay đọc sai, câu 13 từ, trùng kiểu mở đầu; lượt đầu tốn 2 lượt Opus mới biết, --resume thì lọt luôn"""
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
        self.assertIn("trùng 2 tập liền trước", st.call_args[0][3])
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
        for k in [*K.KIEU, *(k for k, v in K.doc_kho("tro")["tro"].items() if not dang[v["dang"]].get("cho_sep"))]:
            self.assertIn(f"`{k}`", t)
        self.assertNotIn("`shocked`", t)  # 6 dáng chờ Sếp quyết không được mời dùng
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
        self.assertIsNone(K.tach_cau_bua(cap("Nhớ nhé: phí sàn, phí rút, rồi tới tỷ giá.")))
        self.assertEqual(K.tach_cau_bua(cap("Trước khi quẹt thẻ, xem phiếu có thuế Việt Nam chưa.", ["xem phiếu"]))["chu"], "xem phiếu có thuế Việt Nam chưa.")
        r = K.tach_cau_bua(cap("Trước khi quẹt thẻ nhớ xem phiếu có thuế Việt Nam chưa.", ["nhớ xem phiếu"]))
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
