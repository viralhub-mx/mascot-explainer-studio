"""Luật nhạc chung (Sếp chốt 24/12/2026): chọn bài, chọn đoạn, mức nhạc so với giọng, lặng quanh nhát búa, thiếu file, mọi đường trộn cùng một đoạn, cổng qa_nhac."""
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import active  # noqa: E402
import anti_repeat as AR  # noqa: E402
import asset_tap  # noqa: E402
import build_audio  # noqa: E402
import build_episode as BE  # noqa: E402
import dung_v6 as D  # noqa: E402
import khuon6 as K  # noqa: E402
import kho_nhac_gia as G  # noqa: E402
import nhac  # noqa: E402
import qa_v6  # noqa: E402
import qa_nhac as Q  # noqa: E402
from bang_so import BS  # noqa: E402

SR = G.SR
FF = shutil.which("ffmpeg") or "ffmpeg"
KHO = json.loads((ROOT / "assets/kho/nhac.json").read_text(encoding="utf-8"))
NHE, CANG = "nhẹ/giải thích", "cảnh báo/căng"
DAI = 16.0  # video thử


def im(f, *a, **k):
    with redirect_stdout(io.StringIO()) as o:
        r = f(*a, **k)
    return r, o.getvalue()


def mau():
    return tuple(json.loads((ROOT / "examples/mau_v6_dong_goi" / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


class ChonBai(unittest.TestCase):
    def test_dung_khong_khi_khac_3_tap_it_dung_nhat(self):
        for kk in KHO["khong_khi"]:
            a, b = [x["file"] for x in KHO["bai"] if x["khong_khi"] == kk]
            self.assertEqual(nhac.chon_bai(kk, [])["file"], a)
            self.assertEqual(nhac.chon_bai(kk, ["x", "x", a])["file"], b)
            self.assertEqual(nhac.chon_bai(kk, ["x", "x", "x", a])["file"], b)  # hết 3 tập thì được, nhưng bài kia ít dùng hơn
            self.assertEqual(nhac.chon_bai(kk, ["x", "x", "x", a, b, b])["file"], a)
            self.assertNotIn(nhac.chon_bai(kk, [a, b, "x"])["file"], (a, b))

    def test_khong_khi_bat_buoc(self):
        for kk in (None, "", "vui"):
            with self.assertRaises(nhac.LoiNhac):
                nhac.chon_bai(kk, [])

    def test_may_chan_bai_sai_khong_khi_hoac_vua_dung(self):
        ep, C = mau()
        dung, khac = (next(b["file"] for b in KHO["bai"] if (b["khong_khi"] == C["khong_khi"]) == x) for x in (True, False))
        with mock.patch.object(nhac, "da_dung", return_value=[]):
            self.assertEqual(nhac.loi_bai({**ep, "bgmFile": dung}, C["khong_khi"]), [])
            self.assertIn("sai không khí", nhac.loi_bai({**ep, "bgmFile": khac}, C["khong_khi"])[0])
            self.assertEqual(asset_tap.loi_chi_dinh_nhac(ep, C), [])
            self.assertTrue(asset_tap.loi_chi_dinh_nhac(ep, {**C, "nhac": khac}))
            self.assertTrue(asset_tap.loi_chi_dinh_nhac(ep, {**C, "khong_khi": "vui"}))
        with mock.patch.object(nhac, "da_dung", return_value=["x", "x", dung]):
            self.assertTrue(nhac.loi_bai({**ep, "bgmFile": dung}, C["khong_khi"]))

    def test_khong_co_bai_mac_dinh(self):
        for ep in ({}, {"bgmFile": "khong_co.mp3", "bgmBatDau": 0}, {"bgmFile": KHO["bai"][0]["file"]}, {"bgmFile": KHO["bai"][0]["file"], "bgmBatDau": 3.21}):
            self.assertEqual(len(nhac.loi(ep, file=False)), 1, ep)

    def test_khuon_khac_may_chon_theo_khongKhi(self):
        ep = json.loads((ROOT / "examples/mau_khuon_cu/episode.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(nhac, "da_dung", return_value=[]):
            p = Path(d) / "episode.json"

            def chay(**k):
                e = {x: y for x, y in {**ep, **k}.items() if y is not None}
                p.write_text(json.dumps(e), encoding="utf-8")
                im(nhac.chuan_bi, p, e)
                e = json.loads(p.read_text(encoding="utf-8"))
                self.assertEqual(nhac.loi(e, file=False), [])
                return nhac.bai(e["bgmFile"])["khong_khi"]
            self.assertEqual(chay(), ep["khongKhi"])
            self.assertEqual(chay(bgmFile=None, bgmBatDau=None, khongKhi="tò mò"), "tò mò")
            self.assertEqual(chay(khongKhi=CANG), CANG)
            with self.assertRaises(nhac.LoiNhac):
                chay(khongKhi=None)

    def test_validate_khuon_khac_doi_khongKhi(self):
        import make_episode as ME
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mau_khuon_cu" / "episode.json"
            p.parent.mkdir()
            ep = json.loads((ROOT / "examples/mau_khuon_cu/episode.json").read_text(encoding="utf-8"))
            for kk, co in ((ep["khongKhi"], False), ("vui", True)):
                p.write_text(json.dumps({**ep, "khongKhi": kk}), encoding="utf-8")
                self.assertEqual(any("khongKhi" in x for x in im(ME.validate, p)[0]), co)


class ChonDoan(unittest.TestCase):
    B = {"file": "a.mp3", "doan": [dict(tu=30, den=80), dict(tu=5, den=80), dict(tu=50, den=70)]}

    def test_doan_dau_tien_du_dai(self):
        self.assertEqual([nhac.chon_doan(self.B, x)["tu"] for x in (45, 60, 75, 90)], [30, 5, 5, 5])

    def test_chi_dinh_duoc_kiem_lai(self):
        self.assertEqual(nhac.chon_doan(self.B, 15, 3)["tu"], 50)
        for so in (0, 4, "2", 3):
            with self.assertRaises(nhac.LoiNhac):
                nhac.chon_doan(self.B, 45, so)

    def test_kho_that_du_cho_video_60_giay_khong_lap(self):
        for b in KHO["bai"]:
            self.assertGreaterEqual(max(d["den"] - d["tu"] for d in b["doan"]), 60, b["file"])
            for d in b["doan"]:
                self.assertTrue(0 <= d["tu"] < d["den"] <= b["dai"] and d["mo_ta"], b["file"])

    def test_video_tren_60_giay_lay_doan_dai_truoc(self):
        """ba bài có thêm đoạn dài: video ngắn vẫn lấy đoạn như cũ, video dài không còn phải lặp"""
        for f, cu, moi in (("acoustic-guitar-636462.mp3", (1.4, 71.54), (1.4, 138.81)), ("solving-mysteries-193981.mp3", (11.22, 76.61), (6.32, 143.92)),
                           ("comedy-detective-127185.mp3", (3.44, 67.62), (1.35, 115.62))):
            b = nhac.bai(f)
            for dai, doan in ((55, cu), (64, cu), (80, moi), (110, moi)):
                d = nhac.chon_doan(b, dai)
                self.assertEqual((d["tu"], d["den"]), doan, (f, dai))
        for kk, f in ((NHE, "acoustic-guitar-636462.mp3"), (CANG, "solving-mysteries-193981.mp3"), ("tò mò", "comedy-detective-127185.mp3")):
            self.assertEqual(nhac.chon_bai(kk, [], 90)["file"], f)

    def test_hai_doan_cung_dau_tap_cu_giu_doan_cu(self):
        f = "acoustic-guitar-636462.mp3"
        b, cu = nhac.bai(f), {"id": "t", "bgmFile": f, "bgmBatDau": 1.4}
        self.assertEqual(nhac.doan(cu)[1]["den"], 71.54)  # tập dựng trước khi có đoạn dài: không có bgmDen
        self.assertEqual([nhac.can_doi(cu, x) for x in (64, 90)], [False, True])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "episode.json"
            p.write_text(json.dumps(cu), encoding="utf-8")
            doc = lambda: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
            ep = nhac.gan(p, dict(cu))
            self.assertEqual((ep, doc()), (cu, cu))
            ep = nhac.gan(p, ep, b, nhac.chon_doan(b, 90))
            self.assertEqual(ep, {**cu, "bgmDen": 138.81})
            self.assertEqual((doc(), nhac.doan(ep)[1]["den"], nhac.loi(ep, file=False)), (ep, 138.81, []))
            self.assertEqual(nhac.gan(p, dict(ep)), ep)  # chạy lại không đổi đoạn
            ep = nhac.gan(p, ep, b, nhac.chon_doan(b, 60))
            self.assertEqual((ep, doc()), (cu, cu))  # về đoạn ngắn thì gỡ bgmDen
        self.assertEqual(len(nhac.loi({**cu, "bgmDen": 99}, file=False)), 1)

    def test_doi_giua_hai_doan_cung_dau_thi_khoa_asset_het_hieu_luc(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ROOT / "examples/mau_v6_dong_goi", d, dirs_exist_ok=True)
            p = Path(d) / "episode.json"
            ep = {**json.loads(p.read_text(encoding="utf-8")), "bgmFile": "solving-mysteries-193981.mp3", "bgmBatDau": 6.32}
            ra = []
            for e in (ep, {**ep, "bgmDen": 143.92}):
                p.write_text(json.dumps(e), encoding="utf-8")
                ra.append((asset_tap.dau(p), D._dau_nhac(e, p, {"music_cut": []})))
            self.assertNotEqual(ra[0][0], ra[1][0])
            C = json.loads((Path(d) / "canh.json").read_text(encoding="utf-8"))
            for so, e, co in ((2, ep, False), (3, ep, True), (3, {**ep, "bgmDen": 143.92}, False)):  # đoạn chỉ định ở canh.json phải đúng đoạn đang dùng
                with mock.patch.object(nhac, "da_dung", return_value=[]), mock.patch.object(nhac, "loi", return_value=[]):
                    loi = asset_tap.loi_nhac(e, {**C, "khong_khi": CANG, "nhac": {"bai": ep["bgmFile"], "doan": so}})
                self.assertEqual(any("khác chỉ định" in x for x in loi), co, (so, loi))

    def test_may_do_tranh_mo_dau_nho_cho_tut_va_phan_tat(self):
        import librosa
        muc = lambda t: np.where(t < 9, 0.15, np.where((t > 80) & (t < 86), 0.1, np.where(t > 110, 0.02, 1.0)))  # noqa: E731
        y = librosa.resample(G.bai_nhac(120, muc=muc), orig_sr=SR, target_sr=22050)
        for d in nhac.do(y, 22050, dai=40)[:2]:
            self.assertGreaterEqual(d["tu"], 8.4)
            self.assertLessEqual(d["den"], 81.5)
            self.assertLess(abs((d["tu"] + 0.02) / 0.5 - round((d["tu"] + 0.02) / 0.5)) * 0.5, 0.06)  # đúng phách

    def test_doi_doan_thi_van_tay_doi(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ROOT / "examples/mau_v6_dong_goi", d, dirs_exist_ok=True)
            p = Path(d) / "episode.json"
            a = asset_tap.dau(p)
            ep = json.loads(p.read_text(encoding="utf-8"))
            p.write_text(json.dumps({**ep, "bgmBatDau": nhac.bai(ep["bgmFile"])["doan"][1]["tu"]}), encoding="utf-8")
            self.assertNotEqual(a, asset_tap.dau(p))


class CoAmThanh(unittest.TestCase):
    """kho giả: 'giua' có phần đầu rất nhỏ, đoạn dùng ở giữa bài to; 'ngan' phải lặp"""
    @classmethod
    def setUpClass(cls):
        t = tempfile.TemporaryDirectory()
        cls.addClassCleanup(t.cleanup)
        cls.d = Path(t.name)
        for k, v in dict(VH_NHAC_DIR=str(cls.d / "nhac"), VH_CACHE_DIR=str(cls.d / "cache"), VH_OUT_ROOT=str(cls.d / "out")).items():
            p = mock.patch.dict(os.environ, {k: v})
            p.start()
            cls.addClassCleanup(p.stop)
        (cls.d / "nhac").mkdir()
        cls.kho = G.kho(cls.d / "nhac", ("giua", NHE, G.bai_nhac(50, 1, lambda t: np.where(t < 20, 0.05, np.where(t < 30, 0.6, 1.0))), [(20.0, 48.0), (22.0, 48.0)]),
                        ("ngan", CANG, G.bai_nhac(14, 2), [(2.0, 12.0)]))
        cls.kho.start()
        cls.addClassCleanup(cls.kho.stop)
        cls.giong = G.ghi(cls.d / "voice.wav", np.repeat(G.giong(DAI)[:, None], 2, 1))
        cls.raw = cls.d / "raw.mp4"
        subprocess.run([FF, "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=white:s=64x64:r=30:d={DAI}", "-i", str(cls.giong), "-c:v", "libx264", "-c:a", "aac", "-b:a", "192k",
                        str(cls.raw)], check=True)
        cls.ep = {"id": "t", "bgmFile": "giua.mp3", "bgmBatDau": 20.0}

    def nghe(self, p, af="anull"):
        return Q._pcm(p, af)


class Doan(CoAmThanh):
    def test_cat_dung_cho_trong_bai(self):
        x, g = self.nghe(nhac.cat(FF, self.ep, DAI)), self.nghe(self.d / "nhac" / "giua.mp3")
        self.assertGreaterEqual(len(x), int((DAI + 4) * SR))
        a = slice(SR, 5 * SR)
        self.assertLess(np.abs(x[a] - g[20 * SR:][a]).max(), 1e-3)

    def test_muc_dung_tren_doan_giua_bai(self):
        (f, vol), _ = im(BE.bgm_volume, FF, self.ep, self.giong, DAI)
        af = f"{BE.BGM_CHAIN},{BE.bgm_level_curve(FF, f, DAI)},volume={vol}"
        self.assertAlmostEqual(BE.measure_mean_db(FF, f, DAI, af) - BE.measure_mean_db(FF, self.giong), BS["video"]["nhac_db_duoi_giong"], delta=0.15)

    def test_bai_ngan_moi_lap_va_co_bao(self):
        ep = {"bgmFile": "ngan.mp3", "bgmBatDau": 2.0}
        f, o = im(nhac.cat, FF, ep, DAI)
        self.assertIn("phải lặp", o)
        x = self.nghe(f)
        self.assertGreater(Q._db(x[int(9.9 * SR):int(10.3 * SR)]), Q._db(x) - 6)  # chỗ nối không hụt
        self.assertNotIn("phải lặp", im(nhac.cat, FF, self.ep, DAI)[1])

    def test_thieu_file_va_sai_sha(self):
        p = self.d / "nhac" / "giua.mp3"
        luu = self.d / "luu"
        os.replace(p, luu)
        try:
            for hong in (None, b"hong"):
                if hong:
                    p.write_bytes(hong)
                with self.assertRaisesRegex(nhac.LoiNhac, "sai sha256" if hong else "thiếu file"):
                    nhac.cat(FF, self.ep, DAI)
                self.assertEqual(len(nhac.loi(self.ep)), 1)
                self.assertFalse(Q.cong(self.raw, self.ep, self.giong, DAI, khong_khi=NHE)["pass"])
                self.assertEqual(im(nhac.kiem)[0], 1)
        finally:
            os.replace(luu, p)
        self.assertEqual(im(nhac.kiem)[0], 0)

    def test_tai_chi_nhan_dung_sha(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"VH_NHAC_DIR": d}):
            self.assertEqual(im(nhac.tai)[0], 0)
            self.assertEqual(im(nhac.kiem)[0], 0)
        kho = copy.deepcopy(K.doc_kho("nhac"))
        kho["bai"][0]["sha256"] = "0" * 64
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"VH_NHAC_DIR": d}), mock.patch.object(K, "doc_kho", return_value=kho):
            self.assertEqual(im(nhac.tai)[0], 1)
            self.assertFalse((Path(d) / "giua.mp3").exists())
        with mock.patch.dict(os.environ, {"VH_MODE": "edit"}):
            os.environ.pop("VH_NHAC_DIR")
            with self.assertRaises(nhac.LoiNhac):
                nhac.tai()

    def test_giong_that_dai_hon_thi_doi_doan(self):
        b = {"file": "b.mp3", "doan": [dict(tu=30, den=80), dict(tu=5, den=80)]}
        with mock.patch.object(nhac, "bai", return_value=b):
            ep = {"bgmFile": "b.mp3", "bgmBatDau": 30}
            self.assertEqual([nhac.can_doi(ep, x) for x in (45, 60, 90)], [False, True, False])


class NghiGiuaBai(unittest.TestCase):
    """đoạn dài có chỗ nhạc nghỉ giữa bài: máy san mức, cổng 20 % giọng vẫn phải đạt"""
    def test_cho_nho_di_van_qua_cong(self):
        with tempfile.TemporaryDirectory() as t:
            t, dai = Path(t), 40.0
            for thap, dat in ((-5.0, True), (-20.0, False)):
                x = G.bai_nhac(50, 3, lambda s: np.where((s > 18) & (s < 28), 10 ** (thap / 20), 1.0))
                (t / f"n{thap}").mkdir()
                with mock.patch.dict(os.environ, {"VH_NHAC_DIR": str(t / f"n{thap}"), "VH_CACHE_DIR": str(t / "cache")}), G.kho(t / f"n{thap}", ("nghi", NHE, x, [(0.0, 48.0)])):
                    ep = {"id": "t", "bgmFile": "nghi.mp3", "bgmBatDau": 0.0}
                    v = G.ghi(t / "v.wav", np.repeat(G.giong(dai)[:, None], 2, 1))
                    f, loc = im(BE.loc_nhac, FF, ep, v, dai)[0]
                    ra = t / f"ra{thap}.wav"
                    subprocess.run([FF, "-v", "error", "-y", "-i", str(v), "-i", str(f), "-filter_complex", f"{BE.bgm_graph('[1:a]', '[0:a]', loc)},{BE.muc_giong(FF, v)}[a]", "-map", "[a]", str(ra)], check=True)
                    d = Q.do(ra, v, f, loc)
                self.assertEqual(not Q.xet(d), dat, d)


class Tron(CoAmThanh):
    def khuon_khac(self, ep=None, loc=None):
        s, out = self.d / "src", self.d / "kc.mp4"
        s.mkdir(exist_ok=True)
        (s / "scene.json").write_text(json.dumps({"durationSec": DAI}), encoding="utf-8")
        with mock.patch.object(active, "src_dir", return_value=s), mock.patch.object(BE, "loc_nhac", loc or BE.loc_nhac):
            im(BE.mix_video, FF, self.raw, out, ep or self.ep, self.giong)
        return out

    def v6(self, cut, go):
        out = self.d / "v6.mp4"
        mix = dict(dur=DAI, music_cut=cut, hit=go, cues=[dict(n="trò", sfx="sfx/v6/pop-small-out.wav", vol=.3, t=8.0), dict(n="GÕ BÚA", sfx="sfx/v6/bua.wav", vol=1.0, t=go)])
        im(D.tron, FF, self.raw, out, self.ep, self.giong, mix)
        return out

    def test_khuon_khac_dat_cong(self):
        r = im(Q.cong, self.khuon_khac(), self.ep, self.giong, DAI, (), NHE)[0]
        self.assertEqual(r["loi"], [], r)
        self.assertAlmostEqual(r["giong_lufs"], BS["video"]["do_to_lufs"], delta=0.4)

    def test_bua_o_cuoi_va_o_dau(self):
        for cut, go in (([[10.0, 11.6]], 10.6), ([[0.3, 1.3]], 0.8), ([[-0.02, 1.0]], 0.5)):
            with self.subTest(cut=cut):
                out = self.v6(cut, go)
                r = im(Q.cong, out, self.ep, self.giong, DAI, cut, NHE)[0]
                self.assertEqual(r["loi"], [], r)

    def test_bua_o_dau_thi_nhac_vao_dau_doan_va_noi_len_dan(self):
        dau, loc = nhac.lang([[0.3, 1.3]])
        self.assertEqual(dau, 1.3)
        f, chain = im(BE.loc_nhac, FF, self.ep, self.giong, DAI, [[0.3, 1.3]])[0]
        x = self.nghe(f, chain).mean(1)
        self.assertEqual(np.abs(x[:int(1.29 * SR)]).max(), 0)  # không hở ra mẩu nhạc nào trước nhát búa
        nguon = self.nghe(f, BE.BGM_CHAIN).mean(1)
        a = x[int(2 * SR):int(6 * SR)]
        self.assertLessEqual(abs(Q._tre(a, nguon[int(0.7 * SR):int(4.7 * SR)])), 48)  # đầu đoạn rơi đúng lúc hết lặng
        rms = lambda z, s: np.sqrt(np.mean(z[int(s * SR):int((s + 0.04) * SR)] ** 2))  # noqa: E731
        r = [rms(x, 1.3 + k) / rms(nguon, k) for k in (0, 0.3)]
        self.assertLess(r[0], 0.5 * r[1])

    def test_bua_o_cuoi_nhac_khong_doi_cho_bat_dau(self):
        dau, loc = nhac.lang([[10.0, 11.6]])
        self.assertEqual(dau, 0)
        self.assertNotIn("adelay", loc)

    def test_cong_bat_duoc_tung_loi(self):
        that = BE.loc_nhac

        def sua(f):
            def g(*a, **k):
                w, c = that(*a, **k)
                return w, f(c)
            return g
        def loi(p, ep=self.ep):
            return " ".join(im(Q.cong, p, ep, self.giong, DAI, (), NHE)[0]["loi"])
        self.assertIn("so với giọng", loi(self.khuon_khac(loc=sua(lambda c: c + ",volume=3dB"))))
        # tự hạ nhạc nửa bài rồi bù lại nửa kia: mức chung có thể đúng nhưng không đều
        self.assertIn("không đều", loi(self.khuon_khac(loc=sua(lambda c: c + ",volume=5dB:enable='lt(t,6)'"))))
        self.assertTrue(loi(self.khuon_khac(ep={**self.ep, "bgmBatDau": 22.0})))  # trộn đoạn khác đoạn đã khai
        with mock.patch.object(BE, "muc_giong", return_value="volume=-6dB"):
            self.assertIn("riêng giọng", loi(self.khuon_khac()))
        with mock.patch.object(BE, "muc_giong", return_value="volume=8dB"):
            self.assertIn("đỉnh", loi(self.khuon_khac()))
        p = self.v6([], 10.6)  # búa gõ mà nhạc không lặng
        self.assertIn("phải lặng", " ".join(Q.xet(Q.do(p, self.giong, *im(BE.loc_nhac, FF, self.ep, self.giong, DAI, [[10.0, 11.6]])[0], [[10.0, 11.6]]))))

    def test_moi_duong_dung_cung_mot_doan(self):
        goi = []
        that = nhac.cat

        def cat(ff, ep, dai):
            goi.append((ep["bgmFile"], ep["bgmBatDau"]))
            return that(ff, ep, dai)
        with mock.patch.object(nhac, "cat", side_effect=cat):
            self.khuon_khac()
            self.v6([[10.0, 11.6]], 10.6)
            Q.cong(self.raw, self.ep, self.giong, DAI, (), NHE)
        self.assertEqual(goi, [("giua.mp3", 20.0)] * 3)
        ma = {f: (ROOT / "scripts" / f).read_text(encoding="utf-8") for f in ("build_episode.py", "dung_v6.py", "build_audio.py", "qa_nhac.py")}
        self.assertEqual(len(re.findall(r"nhac\.cat\(", ma["build_audio.py"])), 2)  # nghe thử giọng trên nền nhạc, dò nhịp
        self.assertEqual(len(re.findall(r"nhac\.cat\(", ma["build_episode.py"])), 1)
        self.assertEqual(len(re.findall(r"(?<!def )\bloc_nhac\(", ma["build_episode.py"])), 2)  # trộn video (cả --audio-only) và --stills
        self.assertEqual(len(re.findall(r"BE\.loc_nhac\(", ma["dung_v6.py"])), 1)
        for f in (ROOT / "scripts").glob("*.py"):
            self.assertNotRegex(f.read_text(encoding="utf-8"), r"public.{0,12}bgm|get\(\"bgmFile\",", f.name)


class BuaBang120PhanTramGiong(CoAmThanh):
    """Sếp chốt 26/12/2026: búa mở màn = 120 % giọng; tiếng khác to hơn búa thì hạ tiếng đó"""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        x = np.repeat(G.giong(DAI)[:, None], 2, 1)
        x[:SR] = 0  # chừa 1 giây đầu cho búa
        cls.giong = G.ghi(cls.d / "voice_bua.wav", x)

    def tron(self, ten, tieng=(), dau=True):
        mix = dict(dur=DAI, music_cut=[[0.0, 0.82]], hit=0.4, cues=[*tieng, dict(n="GÕ BÚA", sfx="sfx/v6/bua.wav", vol=1.0, t=0.4)], **({"bua_dau": True} if dau else {}))
        w, o = im(D.tron, FF, self.giong, self.d / f"{ten}.mp4", self.ep, self.giong, mix, chi_tieng=True)
        return w, o, mix

    def test_bua_dung_muc_va_nhac_van_dat(self):
        w, _, mix = self.tron("thuong", [dict(n="trò", sfx="sfx/v6/pop-small-out.wav", vol=.3, t=8.0)])
        r = qa_v6.muc_bua(w, 0.4, self.giong)
        self.assertTrue(r["pass"], r)
        self.assertAlmostEqual(r["bua_db"] - r["giong_db"], 20 * np.log10(BS["cu"]["bua_dau"]["to_bang_giong"]), delta=0.15)
        self.assertEqual(im(Q.cong, w, self.ep, self.giong, DAI, mix["music_cut"], NHE)[0]["loi"], [])

    def test_tieng_to_hon_bua_thi_ha_tieng_do(self):
        to = dict(n="trò to", sfx="sfx/v6/bua.wav", vol=3.0, t=8.0)
        w, o, _ = self.tron("to", [to])
        r = qa_v6.muc_bua(w, 0.4, self.giong)
        self.assertTrue(r["pass"], r)
        self.assertIn("trò to −", o)
        self.assertEqual(to["vol"], 3.0)  # chỉ hạ trong bản trộn, không sửa dữ liệu của tập

    def test_cong_bat_bua_sai_muc_va_tieng_khac_to_hon(self):
        w, _, _ = self.tron("goc")
        r = qa_v6.muc_bua(w, 0.4, self.giong)
        for bang in (1.0, 1.4):  # cùng bản trộn, đòi mức khác quá 0,5 dB
            with mock.patch.dict(BS["cu"]["bua_dau"], {"to_bang_giong": bang}):
                self.assertFalse(qa_v6.muc_bua(w, 0.4, self.giong)["pass"])
        x = self.nghe(w).copy()
        x[10 * SR:int(10.2 * SR)] = 0.9
        k = qa_v6.muc_bua(G.ghi(self.d / "chen.wav", x), 0.4, self.giong)
        self.assertFalse(k["pass"])
        self.assertAlmostEqual(k["con_lai_luc"], 10.1, delta=0.15)
        self.assertAlmostEqual(k["lech_db"], r["lech_db"], delta=0.3)  # mức búa vẫn đúng, trượt vì tiếng khác

    def test_tap_cu_bua_cuoi_van_to_nhat(self):
        w, o, _ = self.tron("cu", dau=False)
        self.assertNotIn("giọng (", o)
        d = qa_v6.bua_to_nhat(w, 0.4)
        self.assertGreaterEqual(d["bua_db"], d["con_lai_db"] + 0.7)


class LuiNhacVao(CoAmThanh):
    """chỗ ghép: tự lùi lúc nhạc vào (dung_v6) với chỗ lặng của búa, mức 20 % và cổng qa_nhac. Trộn thật bằng ffmpeg."""
    def tron(self, cut, go, lui):
        mix = D.lui_nhac_vao(dict(dur=DAI, music_cut=cut, hit=go, cues=[dict(n="GÕ BÚA", sfx="sfx/v6/bua.wav", vol=1.0, t=go)]), lui)
        return im(D.tron, FF, self.raw, self.d / f"lui{lui}.mp4", self.ep, self.giong, mix, chi_tieng=True)[0], mix["music_cut"]

    def test_lui_nhac_van_dung_20_phan_tram_va_qua_cong(self):
        for cut, go in (([[0.0, 1.26]], 0.6), ([[10.0, 11.6]], 10.6)):  # búa mở màn, tập cũ búa cuối
            for lui in (BS["video"]["nhac_lui_thu"][0], BS["video"]["nhac_lui_thu"][-1]):
                with self.subTest(cut=cut, lui=lui):
                    w, moi = self.tron(cut, go, lui)
                    r = im(Q.cong, w, self.ep, self.giong, DAI, moi, NHE)[0]
                    self.assertEqual(r["loi"], [], r)
                    self.assertLessEqual(abs(r["nhac_so_giong_db"] - BS["video"]["nhac_db_duoi_giong"]), BS["nhac"]["sai_so_db"])

    def test_nhac_im_toi_dung_luc_vao_roi_vao_tu_dau_doan(self):
        w, moi = self.tron([[0.0, 1.26]], 0.6, 2.0)
        vao = nhac.lang(moi)[0]
        self.assertEqual(vao, 3.26)
        f, chain = im(BE.loc_nhac, FF, self.ep, self.giong, DAI, moi)[0]
        x, nguon = self.nghe(f, chain).mean(1), self.nghe(f, BE.BGM_CHAIN).mean(1)
        self.assertEqual(np.abs(x[:int((vao - 0.01) * SR)]).max(), 0)
        self.assertLessEqual(abs(Q._tre(x[int((vao + 1) * SR):int((vao + 5) * SR)], nguon[SR:5 * SR])), 48)
        self.assertEqual(im(Q.cong, w, self.ep, self.giong, DAI, moi, NHE)[0]["con_trong_cho_lang"], 0)

    def test_cong_biet_khi_ban_tron_va_moc_ghi_lai_lech_nhau(self):
        """nhạc đã lùi mà k6_mix.json còn mốc cũ thì cổng phải chặn: hai bên luôn dùng chung music_cut"""
        w, _ = self.tron([[0.0, 1.26]], 0.6, 2.0)
        self.assertTrue(im(Q.cong, w, self.ep, self.giong, DAI, [[0.0, 1.26]], NHE)[0]["loi"])


class LuatChung(unittest.TestCase):
    def test_kho_10_bai_du_nguon(self):
        self.assertEqual([sum(b["khong_khi"] == k for b in KHO["bai"]) for k in KHO["khong_khi"]], [2] * 5)
        for b in KHO["bai"]:
            self.assertTrue(b["ten"] and b["tac_gia"] and b["kiem"])
            self.assertEqual(b["giay_phep"], "Pixabay Content License")
            self.assertRegex(b["trang"], r"^https://pixabay\.com/music/[a-z0-9-]+-\d+/$")
            self.assertRegex(b["tai"], r"^https://cdn\.pixabay\.com/download/audio/\S+\.mp3$")
            self.assertRegex(b["sha256"], r"^[0-9a-f]{64}$")

    def test_mp3_nhac_khong_vao_git(self):
        if not (ROOT / ".git").exists():
            self.skipTest("bản chạy không có .git")
        for f in (KHO["bai"][0]["file"], "remotion-app/public/bgm/a.mp3", "assets/kho/a.mp3"):
            self.assertEqual(subprocess.run(["git", "check-ignore", "-q", f], cwd=ROOT).returncode, 0, f)
        ds = subprocess.run(["git", "ls-files", "*.mp3"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        self.assertEqual([f for f in ds if not f.startswith("remotion-app/public/sfx/")], [])

    def test_so_nam_mot_cho_va_moi_khuon_co_cong(self):
        self.assertEqual((BS["video"]["nhac_db_duoi_giong"], BS["nhac"]["khac_tap_truoc"], AR.LIMITS["bgm_prev"]), (-14, 3, 3))
        import run_qa
        chan = [g for ks in run_qa.CORE_GATES.values() for g in ks]
        self.assertTrue({"G23_nhac_va_giong", "R2_nhac_khac_tap_truoc"} <= set(chan))
        self.assertIn('G["G23_nhac_va_giong"]', (ROOT / "scripts/qa_v6.py").read_text(encoding="utf-8"))

    def test_tai_lieu_khong_noi_trai_luat(self):
        """tài liệu và mã không còn bài cũ, bài mặc định, nhạc tự hạ khi có giọng, luật 2 tập cho nhạc"""
        sai = re.compile(r"bgm_[a-z0-9_]+\.mp3|musicDuck|sidechain|hạ ~?5 dB|tủ 7 bài|7 bài|nhạc[^.|\n]{0,20}khác 2 tập|bài nhạc \| khác 2", re.I)
        for g in ("*.md", "docs/**/*.md", "docs/**/*.tsx", "scripts/*.py", "examples/**/*.json", "config/**/*", "remotion-app/src/**/*.ts*", "remotion-app/public/**/*.md"):
            for f in ROOT.glob(g):
                if f.is_file():
                    self.assertIsNone(sai.search(f.read_text(encoding="utf-8", errors="ignore")), f)
        for f in ("AGENTS.md", "README.md", "docs/KHUON_V6.md", "docs/PRODUCTION_RULES.md", "docs/DECISION_MATRIX.md", "docs/QUY_TRINH_CHUAN.md", "docs/QUY_TAC_HIEU_UNG.md",
                  "docs/RUBRIC_CHECKER.md", "docs/skill/taovidkienthuc-BUOC-ASSET.md", "remotion-app/public/bgm/README_MOODS.md"):
            self.assertIn("nhac.json", (ROOT / f).read_text(encoding="utf-8"), f)


if __name__ == "__main__":
    unittest.main()
