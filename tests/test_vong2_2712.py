"""27/12/2026, vòng 2: chỉ đổi hình câu bị nêu, tối đa 12 ảnh ứng viên một ô, soát hình trên video đang chấm, cú đáp vào góc, khung tô dừng ở dấu câu. Dữ liệu mẫu tự bịa."""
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

import numpy as np
from PIL import Image, ImageDraw

os.environ.setdefault("VH_MODE", "edit")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dem_hinh as DH  # noqa: E402
import diem_nhin as DN  # noqa: E402
import doan_phim as DP  # noqa: E402
import doi_model as DM  # noqa: E402
import dung_v6  # noqa: E402
import giu_anh as G  # noqa: E402
import hop_cau as HC  # noqa: E402
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import mau as MAU  # noqa: E402
import ne_chu as N  # noqa: E402
import noi_chinh_thuc as NCT  # noqa: E402
import pixabay_media as P  # noqa: E402
from bang_so import BS  # noqa: E402

CAPS = [{"text": f"Câu tưới cây số {i}.", "start": 2.0 * i, "end": 2.0 * i + 2} for i in range(4)]


def bai():
    return {"anh": {f"x/{t}.jpg": {"tim": t} for t in "abcd"}, "doan": {"voi": {"quay": "https://vi.du/voi", "dai": 3}},
            "canh": [{"id": f"c{i}", "cau": i, "kieu": "anh_lon", "anh": f"x/{t}.jpg", "nhan": f"nhãn {i}"} for i, t in enumerate("abcd", 1)]}


class GiuAnh(unittest.TestCase):
    def test_nhan_ra_cau_bi_neu(self):
        n = G.bi_neu(["câu 2 «Tưới cây»: đang thấy cái ví", "ảnh c.jpg dính chữ", "cảnh c4 trống"], bai(), CAPS)
        self.assertEqual(n, {"cau": {2, 4}, "hinh": {("anh", "x/c.jpg")}})
        self.assertEqual(G.bi_neu([], bai(), CAPS, [3.0])["cau"], {2})
        self.assertEqual(G.bi_neu(["giây 4.5–5.5 thẻ trống"], bai(), CAPS)["cau"], {3})
        self.assertEqual(G.bi_neu(["đoạn phim voi bị mờ"], bai())["hinh"], {("doan", "voi")})

    def test_cau_khac_doi_anh_thi_tra_lai_cau_bi_neu_thi_de(self):
        cu, moi = bai(), bai()
        moi["anh"].update({"x/moi2.jpg": {"tim": "moi2"}, "x/moi3.jpg": {"tim": "moi3"}})
        moi["canh"][1]["anh"], moi["canh"][2]["anh"], moi["canh"][3]["nhan"] = "x/moi2.jpg", "x/moi3.jpg", "nhãn khác"
        ra, da, con = G.tra_lai(cu, moi, {"cau": {2}, "hinh": set()})
        self.assertEqual([c["anh"] for c in ra["canh"]], ["x/a.jpg", "x/moi2.jpg", "x/c.jpg", "x/d.jpg"])
        self.assertEqual(ra["canh"][3]["nhan"], "nhãn khác")  # chữ thì vẫn được sửa
        self.assertEqual((da, con), (["hình của câu 3"], []))

    def test_doi_tu_khoa_cua_anh_khong_bi_neu_cung_tra_lai(self):
        moi = bai()
        moi["anh"]["x/a.jpg"]["tim"] = "thứ khác"
        ra, da, _ = G.tra_lai(bai(), moi, {"cau": {2}, "hinh": set()})
        self.assertEqual(ra["anh"]["x/a.jpg"], {"tim": "a"})
        self.assertEqual(len(da), 1)

    def test_gop_canh_voi_cau_bi_neu_thi_nhac_truoc_roi_moi_ep(self):
        moi = bai()
        moi["canh"][1:3] = [{"id": "gop", "cau": [2, 3], "kieu": "anh_lon", "anh": "x/moi.jpg"}]
        neu = {"cau": {2}, "hinh": set()}
        ra, da, con = G.tra_lai(bai(), moi, neu)
        self.assertIn("KHÔNG được đổi hình", con[0])
        self.assertEqual(da, [])
        ra, da, con = G.tra_lai(bai(), moi, neu, ep_buoc=True)
        self.assertEqual([c["anh"] for c in ra["canh"]], [f"x/{t}.jpg" for t in "abcd"])
        self.assertEqual(con, [])


class SuaSauCham(unittest.TestCase):
    def r(self, t):
        t = Path(t)
        (t / "canh.json").write_text(json.dumps(bai()))
        return types.SimpleNamespace(id="x", v6=True, no_fix=False, ep_dir=t, ep_json=t / "episode.json", s={}, save=lambda: None, step=lambda *a: None)

    def test_hinh_lac_cau_di_chung_mot_de_voi_phieu_cham(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(ME, "locked_split", side_effect=lambda r, s, i, f: i), mock.patch.object(ME, "writer") as w, \
                mock.patch.object(ME, "ensure_c0"), mock.patch.object(ME, "moc_cau", return_value=CAPS):
            q = {"round": 1, "diem": 80, "issues": [{"giay": 0.5, "cau": 1, "loi": "nhãn nhỏ"}], "hop": {"loi": ["câu 3 «Tưới»: đang thấy cái ví"], "lac": [3]}}
            ME.qc_fix(self.r(t), q)
            w.assert_called_once()
            self.assertIn("đang thấy cái ví", w.call_args[0][1])
            self.assertIn("nhãn nhỏ", w.call_args[0][1])
            self.assertEqual(w.call_args[1]["neu"]["cau"], {1, 3})
            w.reset_mock()
            self.assertFalse(ME.qc_fix(self.r(t), {"round": 1, "diem": 80, "issues": [], "hop": {"loi": [], "lac": []}}))
            w.assert_not_called()

    def test_nguoi_viet_doi_hinh_cau_khac_may_tra_lai(self):
        with tempfile.TemporaryDirectory() as t:
            r = self.r(t)

            def goi(r_, *a):
                C = bai()
                C["anh"].update({"x/m1.jpg": {"tim": "m"}, "x/m2.jpg": {"tim": "m"}})
                C["canh"][0]["anh"], C["canh"][1]["anh"] = "x/m1.jpg", "x/m2.jpg"
                (r.ep_dir / "canh.json").write_text(json.dumps(C))
                return True, ""
            gia = {k: mock.DEFAULT for k in ("bo_bua_cuoi", "dat_cum", "dat_cach_doc", "validate", "locked_split")}
            with mock.patch.object(ME, "call_opus", side_effect=goi), mock.patch.multiple(ME, **gia) as m, mock.patch.object(ME.NL, "dong_bo"), \
                    mock.patch.object(K, "dat_bo_cuc"), mock.patch.object(K, "dat_ne_chu"):
                m["dat_cum"].return_value, m["validate"].return_value = [], []
                m["locked_split"].side_effect = lambda r, s, i, f: i
                ME.writer(r, "sửa câu 2", "qc_fix1", neu={"cau": {2}, "hinh": set()})
            C = json.loads((r.ep_dir / "canh.json").read_text())
            self.assertEqual([c["anh"] for c in C["canh"][:2]], ["x/a.jpg", "x/m2.jpg"])
            self.assertEqual(r.s["tra_hinh"][0]["buoc"], "qc_fix1")

    def test_loi_chung_ca_tap_thi_khong_khoanh(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(ME, "moc_cau", return_value=[]):
            self.assertIsNone(ME.neu_ten(self.r(t), ["nhịp cả bài chậm"]))


class SoatVideo(unittest.TestCase):
    def test_cat_dung_khung_tu_video_va_ghi_ket_qua(self):
        phieu = {"cau": [{"cau": i, "thay": "ví", "hop": i != 2, "vi_sao": "khác vật"} for i in (1, 2)]}
        caps = [{"text": "Câu một.", "start": 0, "end": 1}, {"text": "Câu hai.", "start": 1, "end": 2}]
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "episode.json").write_text('{"id": "x", "khuon": "cu_ke"}')
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=270x480:r=30:d=1", "-f", "lavfi", "-i", "color=blue:s=270x480:r=30:d=1", "-filter_complex", "concat=n=2", "-pix_fmt", "yuv420p", str(t / "v.mp4")], check=True)
            with mock.patch.object(DM, "hoi", return_value={"parsed": phieu}), mock.patch.object(DM, "chay_buoc", side_effect=lambda b, lam, **k: lam("m")):
                k = HC.soat_video(t / "episode.json", t / "v.mp4", t, caps, 1, so=mock.Mock())
            self.assertEqual((k["lac"], k["so_cau"], k["hong"]), ([2], 2, ""))
            self.assertTrue((t / "qc/hop_cau/lan_1.json").exists())
            a = np.asarray(Image.open(t / "qc/hop_cau/lan_1/to_1.jpg").convert("RGB")).astype(int)
            self.assertTrue((a[:, :600, 0] > a[:, :600, 2] + 80).any() and (a[:, 800:, 2] > a[:, 800:, 0] + 80).any())
            k = HC.soat_video(t / "episode.json", t / "khong_co.mp4", t, caps, 2, so=mock.Mock())
            self.assertTrue(k["hong"])


class LocAnhReTruoc(unittest.TestCase):
    def ctx(self):
        return types.SimpleNamespace(shapes={"tưới cây": [1.0]}, sentences={"tưới cây": "Tưới cây."}, keys={"pixabay": "k", "pexels": "k"}, force=True, late=lambda: False, log=lambda m: None, loi_nhin=set())

    def test_tran_12_anh_cho_ca_o(self):
        kho = lambda q, *a: [{"id": f"{q}{i}", "tags": "watering can" if i == 9 else "wallet"} for i in range(20)]  # noqa: E731
        xem = []
        with mock.patch.object(P, "search", side_effect=kho), mock.patch.object(P, "search_pexels", return_value=[]), mock.patch.object(P, "search_commons", side_effect=kho), \
                mock.patch.object(P, "_rank", side_effect=lambda c, s, w, hits, q: [(0.5, h, q) for h in hits]), mock.patch.object(P, "de_lo_mat", return_value=False), \
                mock.patch.object(P, "_xem_to", side_effect=lambda c, s, w, cands: xem.append(cands) or cands), mock.patch.object(P, "_screen", return_value=[]) as sc, mock.patch.object(P.vh_cache, "put"):
            ok, _ = P._pick_gon(self.ctx(), {"pixabay": "watering can", "pixabayAlt": ["garden hose", "plant pot"], "wikimedia": "watering"}, "tưới cây")
        self.assertEqual(ok, [])
        self.assertEqual(sum(map(len, xem)), BS["anh"]["ung_vien_toi_da"])
        self.assertEqual(BS["anh"]["ung_vien_toi_da"], 12)
        self.assertEqual(xem[0][0][1]["id"], "watering can9")  # ảnh kho mô tả đúng vật được xem trước
        self.assertEqual(sc.call_args[1]["moi_dot"], 2)

    def test_to_ghep_xep_thu_tu_hong_thi_giu_nguyen(self):
        c = [(1, {"id": i, "webformatURL": f"u{i}"}, "q") for i in range(5)]
        with mock.patch.object(P, "_get", return_value=b""), mock.patch.object(P, "open_rgb", return_value=Image.new("RGB", (90, 90))), mock.patch.object(DM, "nhin", return_value={"chon": [4, 2, 99]}) as nhin:
            self.assertEqual(P._xem_to(self.ctx(), {}, "tưới cây", c), [c[3], c[1]])
            nhin.assert_called_once()
            nhin.return_value = {"sai": 1}
            self.assertEqual(P._xem_to(self.ctx(), {}, "tưới cây", c), c)


class CuVaKhungTo(unittest.TestCase):
    def test_ban_2_co_them_cho_dap_vao_goc_ban_1_nhu_cu(self):
        e = {"dong": "dung", "x": 500, "y": 600, "H": 400, "loi": "edgeL", "ra": "edgeL"}
        cu, moi = N.cac_cach(copy.deepcopy(e)), N.cac_cach(copy.deepcopy(e), True)
        self.assertTrue({(130, 1000), (950, 820)} <= {(o.get("x"), o.get("y")) for o in moi})
        self.assertTrue(all(o in moi for o in cu))
        self.assertTrue(all(o["loi"] in ("edgeL", "pop") for o in moi if (o.get("x"), o.get("y")) == (130, 1000)))
        self.assertEqual(N.cach_goc({**e, "dong": "ngoi"}), [])

    def test_do_lai_mot_lan_roi_bao_loi_cong_cu(self):
        hong, tot = subprocess.CompletedProcess([], 1, "", "treo"), subprocess.CompletedProcess([], 0, "[1]", "")
        with mock.patch.object(N, "_chrome", return_value="x"), mock.patch.object(N.subprocess, "run", side_effect=[hong, tot]):
            self.assertEqual(N.do({}, []), [1])
        with mock.patch.object(N, "_chrome", return_value="x"), mock.patch.object(N.subprocess, "run", side_effect=[subprocess.TimeoutExpired("x", 1), hong]), self.assertRaises(N.LoiDo):
            N.do({}, [])

    def test_loi_may_do_thi_dung_khong_giao_nguoi_viet(self):
        self.assertFalse(issubclass(K.LoiCongCu, K.LoiCanh))
        self.assertIn(dung_v6.CONG_CU_HONG, ME.DUNG_BUILD)

    def test_khung_to_dung_o_dau_cau(self):
        trang = [[.1, .1, .5, .13, 16, "Đổ nước sạch tới vạch đỏ. Đậy nắp"], [.1, .3, .9, .33, 16, "Phơi bình ở chỗ mát."], [.1, .5, .9, .53, 16, "Để xa bếp."]]
        cap = [{"text": "đổ nước sạch tới vạch đỏ", "start": 1, "end": 3}]
        cu, moi = DN.theo_cau(trang, cap, None)[0]["hop"], DN.theo_cau(trang, cap, None, dau_cau=True)[0]["hop"]
        self.assertEqual(cu[2], .5)
        self.assertAlmostEqual(moi[2], .1 + .4 * 25 / 33, 2)
        self.assertEqual(DN.theo_cau(trang, [{"text": "phơi bình ở chỗ mát", "start": 1, "end": 3}], None, dau_cau=True)[0]["hop"][::2], [.1, .9])

    def test_dai_nguon_khong_cat_dong(self):
        o = {"khung": "trinh_duyet", "long": [0, 0, 1000, 1000], "w": 1000, "h": 1000}
        self.assertEqual(DP.dai_nguon(o, []), 78)
        x = DP.dai_nguon(o, [[.1, .90, .9, .93, 16, "dòng sát đáy"]])
        self.assertTrue(x > 78 and not 900 < 1000 - x < 930)


class MepTrang(unittest.TestCase):
    """mép thẻ, mép vùng cắt không được cắt ngang dòng chữ của trang"""
    DONG = [[.1, y, .9, y + .06, 16, f"dòng {y}"] for y in (.02, .12, .22, .32, .42, .52, .62, .72, .82, .92)]

    def test_anh_trang_trong_the(self):
        import dong_chu
        d = {"dong": self.DONG}
        for fw, fh in ((940, 620), (940, 500), (620, 700), (400, 300)):
            (k, ox, oy), troi = dong_chu.vua_the(d, 1170, 800, fw, fh)
            for z in (1.0, 1 + troi):
                for mep in (0, fh):
                    y = (.45 * fh + (mep - .45 * fh) / z - oy) / k / 800
                    self.assertFalse([q for q in self.DONG if q[1] + .004 < y < q[3] - .004], (fw, fh, mep, y))

    def test_phim_co_khai_cat(self):
        with tempfile.TemporaryDirectory() as t:
            g = Path(t) / "a.mp4"
            d = {"quay": {"url": "https://vi.du"}, "cat": [.05, .15, .9, .6]}
            g.with_suffix(".json").write_text(json.dumps({"dong": self.DONG, "vung": [.1, .3, .5, .1]}))
            self.assertEqual((DP._dong_goc(d, g), DP._cat_cua(d, g)), ({}, d["cat"]))  # phim quay từ trước: như cũ
            g.with_suffix(".json").write_text(json.dumps({"dong": self.DONG, "vung": [.1, .3, .5, .1], "mep": 1}))
            x, y, w, h = DP._cat_cua(d, g)
            self.assertFalse([q for q in self.DONG if q[1] + .004 < y < q[3] - .004])
            self.assertEqual((x, w, h), (.05, .9, .6))
            ra = DP._dong_goc(d, g)
            q = next(q for q in ra["dong"] if q[5] == "dòng 0.42")
            self.assertAlmostEqual(q[1], (.42 - y) / h, 4)
            self.assertAlmostEqual(ra["vung"][0], (.1 - .05) / .9, 4)


class TieuDeLoDapAn(unittest.TestCase):
    """tiêu đề không nói trước điều mà câu sau mới đọc"""
    @staticmethod
    def k6(tieu_de, t=0.0, **them):
        caps, gio = [], 0.5
        for cau in ("Sáng nay trời nắng gắt.", "Chậu cây héo rồi thì sao?", "Bạn thử tưới nhỏ giọt.", "Mỗi chậu chừng ba phút."):
            ws = [{"w": w, "start": round(gio + .25 * i, 2), "end": round(gio + .25 * i + .2, 2)} for i, w in enumerate(cau.split())]
            caps.append({"text": cau, "start": gio, "end": ws[-1]["end"], "words": ws})
            gio = ws[-1]["end"] + .3
        return dict(caps=caps, canh=[dict(id="mo", t=-1, het=1, m={}), dict(id="c", t=caps[t]["start"] - .4, het=99, m={}, mucMoi=True, muc=dict(ten=tieu_de), **them)])

    def test_cau_sau_moi_doc_thi_chan(self):
        o = K.loi_lo_dap_an(self.k6("Cách tưới nhỏ giọt", 1))
        self.assertEqual(len(o), 1)
        self.assertIn("«tưới nhỏ giọt»", o[0])

    def test_dung_cau_trung_tinh_cau_hoi_thi_khong(self):
        for ten, t in (("Cách tưới nhỏ giọt", 2), ("Khi cây héo", 1), ("Tưới nhỏ giọt?", 1), ("Chậu cây héo", 2), ("Cách 3", 0)):
            self.assertEqual(K.loi_lo_dap_an(self.k6(ten, t)), [], ten)

    def test_neo_moc_rieng(self):
        k = self.k6("Khi cây héo", 1, tieuDe="Tưới nhỏ giọt")
        self.assertEqual(len(K.loi_lo_dap_an(k)), 1)
        k["canh"][1]["m"]["tieuDe"] = k["caps"][2]["start"]
        self.assertEqual(K.loi_lo_dap_an(k), [])

    def test_bang_chu_khuon_ke_chuyen(self):
        k = dict(self.k6("x", 1), khuon="cu_ke")
        k["canh"][1]["lop"] = [dict(k="bang", chu=["Tưới", "nhỏ giọt"], tu=k["caps"][1]["start"], den=9)]
        self.assertEqual(len(K.loi_lo_dap_an(k)), 1)
        k["canh"][1]["lop"][0]["tu"] = k["caps"][2]["start"]
        self.assertEqual(K.loi_lo_dap_an(k), [])


class NguoiChamBatTieuDeLo(unittest.TestCase):
    def test_de_cham_bat_di_qua_tung_tieu_de(self):
        for x in ("TIÊU ĐỀ LỘ ĐÁP ÁN", '"tieu_de"', '"lo": true'):
            self.assertIn(x, ME.K5_PROMPT)
        self.assertIn("lộ đáp án", (K.ROOT / "docs" / "RUBRIC_CHECKER.md").read_text(encoding="utf-8"))

    def test_quen_ghi_loi_chan_thi_may_ghi_giup(self):
        t = dict(giay=12.5, chu="Tưới nhỏ giọt", dang_doc="cây héo thì sao?", lo=True)
        v = ME.chan_tieu_de_lo({"tieu_de": [t, {**t, "giay": 30, "lo": False}], "loi_chan": []})
        self.assertEqual([(x["ma"], x["giay"]) for x in v["loi_chan"]], [("X11", 12.5)])
        self.assertEqual(ME.chan_tieu_de_lo(v), v)  # đã có thì không ghi hai lần
        self.assertEqual(ME.chan_tieu_de_lo({"diem": 90}), {"diem": 90})


class MuiTenDungDong(unittest.TestCase):
    """mũi tên cạnh trang web chỉ đúng dòng câu đang đọc"""
    DONG = [[.08, .06 + .12 * i, .7, .10 + .12 * i, 16, t] for i, t in enumerate(("Mở vòi nước", "Chọn chậu cây", "Vặn van nhỏ giọt", "Hẹn giờ tưới", "Khoá van chính", "Cất ống dây", "Lau khô sân"))]

    def chay(self, loi, dong=None, **mui):
        import canh_man_hinh as MH
        caps, gio = [], 1.0
        for x in loi:
            ws = [{"w": w, "start": round(gio + .25 * i, 2), "end": round(gio + .25 * i + .2, 2)} for i, w in enumerate(x.split())]
            caps.append({"text": x, "start": gio, "end": ws[-1]["end"], "words": ws})
            gio = ws[-1]["end"] + .3
        G = types.SimpleNamespace(caps=caps, bo_mui=[], dong_chu=lambda n: {"dong": dong or self.DONG}, C={})
        trang = dict(k="anh", n="anh:x.png", x=540, y=700, w=940, h=640, cam=[1.0, 0, 0], anh=[920, 620], tu=0.9, den=gio)
        m = dict(k="mui", x=990, y=420, w=90, r=90, tu=1.0, den=gio, no=True)
        m.update(mui)
        lop = MH.nham_mui(G, {"id": "c", "cau": list(range(1, len(loi) + 1))}, [trang, m])
        return next((z for z in lop if z["k"] == "mui"), None), G.bo_mui

    @staticmethod
    def giua(i):
        return 390 + 620 * (.08 + .12 * i)

    def test_keo_ve_dong_dang_doc(self):
        m, bo = self.chay(["Rồi bạn vặn van nhỏ giọt."])
        self.assertAlmostEqual(m["y"], self.giua(2), delta=1)
        self.assertGreaterEqual(m["x"] - 45, 80 + .7 * 920)  # không đè lên chữ của dòng
        self.assertTrue(m["ngang"])
        self.assertEqual(bo, [])

    def test_cau_doi_y_thi_di_theo(self):
        m, _ = self.chay(["Rồi bạn vặn van nhỏ giọt.", "Xong thì hẹn giờ tưới."])
        self.assertAlmostEqual(m["di"][0][2], self.giua(3), delta=1)

    def test_khai_chi(self):
        m, _ = self.chay(["Bước này dễ thôi."], chi="Khoá van chính")
        self.assertAlmostEqual(m["y"], self.giua(4), delta=1)
        self.assertNotIn("chi", m)

    def test_khong_tim_ra_dong(self):
        self.assertEqual(self.chay(["Bước này dễ thôi."], y=self.giua(1)), (None, ["c"]))  # đang chỉ vào một dòng khác: bỏ
        m, bo = self.chay(["Bước này dễ thôi."], r=0, x=950, y=600)  # chỉ xuống chỗ không có chữ (biểu tượng): để nguyên
        self.assertEqual((m["x"], m["y"], m.get("ngang"), bo), (950, 600, None, []))

    def test_trung_mot_cum_hai_tieng_la_chua_chac(self):
        self.assertEqual(self.chay(["Bạn hỏi vòi nước nhà bên."], y=self.giua(2)), (None, ["c"]))
        self.assertAlmostEqual(self.chay(["Bạn hỏi vòi nước nhà bên."], chi="Mở vòi nước")[0]["y"], self.giua(0), delta=1)

    def test_trang_chup_tu_truoc_giu_nguyen(self):
        import canh_man_hinh as MH
        lop = [dict(k="anh", n="anh:x.png", x=540, y=700, w=940, h=640, tu=0, den=9), dict(k="mui", x=990, y=420, w=90, r=90, tu=1.0, den=9)]
        self.assertEqual(MH.nham_mui(types.SimpleNamespace(caps=[{}], bo_mui=[]), {"id": "c", "cau": [1]}, copy.deepcopy(lop)), lop)


class ViecNho(unittest.TestCase):
    def test_cau_phu_dinh_khong_tinh_la_buoc(self):
        self.assertFalse(NCT._co_buoc("Đừng bao giờ bấm vào liên kết lạ."))
        self.assertTrue(NCT._co_buoc("Đừng lo, bấm vào mục Cài đặt."))
        self.assertTrue(NCT._co_buoc("Bấm nút Lưu."))

    def test_tap_that_trung_ten_bai_mau(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(MAU, "ROOT", Path(t)), mock.patch.object(MAU, "MAU", Path(t) / "examples"):
            (Path(t) / "examples/tuoi").mkdir(parents=True)
            (Path(t) / "examples/tuoi/episode.json").write_text("{}")
            self.assertTrue(MAU.la_mau("tuoi"))
            (Path(t) / "episodes/tuoi").mkdir(parents=True)
            (Path(t) / "episodes/tuoi/episode.json").write_text("{}")
            self.assertFalse(MAU.la_mau("tuoi"))

    def test_phim_quay_trang_chu_van_la_trang_chu(self):
        with tempfile.TemporaryDirectory() as t:
            for ten, mang in (("chu", False), ("hinh", True)):
                im = Image.new("RGB", (780, 1000), "white")
                d = ImageDraw.Draw(im)
                for y in range(40, 960, 40):
                    d.line((40, y, 700, y), fill="black", width=2)
                if mang:
                    d.rectangle((40, 100, 740, 800), fill="#3366cc")
                im.save(f"{t}/{ten}.png")
                subprocess.run(["ffmpeg", "-v", "error", "-loop", "1", "-i", f"{t}/{ten}.png", "-t", "0.2", "-pix_fmt", "yuv420p", f"{t}/{ten}.mp4"], check=True)
            self.assertEqual(DH.tach_chu("doan_phim", Path(t) / "chu.mp4"), "trang_chu")
            self.assertEqual(DH.tach_chu("doan_phim", Path(t) / "hinh.mp4"), "doan_phim")


if __name__ == "__main__":
    unittest.main()
