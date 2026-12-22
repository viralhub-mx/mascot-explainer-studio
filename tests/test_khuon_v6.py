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
MAU = [ROOT / "examples" / x for x in ("khuon_v6_amazon", "khuon_v6_thue_nha_thau")]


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
            C = (e.parent / "canh.json").read_text(encoding="utf-8").replace("episodes/zz_test_tnt05/", "episodes/khong_co/")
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

    def test_loi_nhac_nguoi_viet_du_bang(self):
        import make_episode as ME
        t = ME.writer_system_file(True).read_text(encoding="utf-8")
        for k in [*K.KIEU, *K.doc_kho("tro")["tro"]]:
            self.assertIn(f"`{k}`", t)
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


if __name__ == "__main__":
    unittest.main()
