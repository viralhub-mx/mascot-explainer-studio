"""Sửa hình 27/12/2026: mép khung và khung tô rơi vào khe giữa hai dòng chữ, đếm trang chữ riêng, quãng dài không có hình thật,
bố cục to tắt sẵn, bài mẫu không bị ghi ngược và không so với kho chung. Dữ liệu tự bịa."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import anh_thu  # noqa: E402
import anti_repeat as AR  # noqa: E402
import canh_man_hinh as MH  # noqa: E402
import dem_hinh as DH  # noqa: E402
import doan_phim  # noqa: E402
import dong_chu as DC  # noqa: E402
import khuon6 as K  # noqa: E402
import khuon_cu_ga as CG  # noqa: E402
import mau  # noqa: E402
from bang_so import BS  # noqa: E402

IW, IH = 1170, 1170
MAU = sorted(p.name for p in (ROOT / "examples").iterdir() if (p / "episode.json").is_file())


def trang(co=16, buoc=24, cao=390, le=0.08):
    """trang bịa: dòng 16 px cách nhau 24 px"""
    return {"rong": 390, "dong": [[le, y / cao, 1 - le, (y + co * 1.15) / cao, co] for y in range(6, cao - 20, buoc)], "vung": [le, 0.3, 1 - 2 * le, 0.2]}


def doc(m):
    d = ROOT / "examples" / m
    return tuple(json.loads((d / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


def ve_anh(f, chi_chu=True):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (IW, IH), "white")
    d = ImageDraw.Draw(im)
    for y in range(20, IH - 60, 72):
        for x in range(90, 1000, 26):
            d.line((x, y, x + 12, y + 40), fill="#222", width=5)
    if not chi_chu:
        d.rectangle((100, 200, 1070, 800), fill="#3377CC")
    f.parent.mkdir(parents=True, exist_ok=True)
    im.save(f)


class KheDong(unittest.TestCase):
    def test_hai_mep_khong_cat_dong_o_moi_luc_troi(self):
        d, dem = trang(), 0
        for h in range(700, 800, 7):
            r = DC.may_quay(d, IW, IH, 980, h, [980 / IW, 0, 0], rong_k=(1.0, 1.05))
            if not r:
                continue
            dem += 1
            (k, _, oy), troi = r
            for s in (0, troi / 2, troi):
                (a, _), (_, _) = DC.mep(oy, k, h, 0, s)
                b = DC.mep(oy, k, h, 0, s)[1][0]
                self.assertFalse(DC.cat(DC.hang(d, IH), b, b), f"cao {h}, trôi {s}")
                if oy < 0:
                    self.assertFalse(DC.cat(DC.hang(d, IH), a, a))
        self.assertGreater(dem, 10)

    def test_khung_to_om_tron_dong(self):
        d = trang()
        hs = DC.hang(d, IH)
        for y0 in range(100, 700, 37):
            (x0, a, x1, b), net = DC.khit(d, IW, IH, [100, y0, 1000, y0 + 190], 0.84)
            for m in (a, a + net / 0.84, b - net / 0.84, b):
                self.assertFalse(any(p + 1.5 < m < q - 1.5 for p, q in hs), (y0, m))
            self.assertLess(x0, 0.08 * IW)
            self.assertGreater(x1, 0.92 * IW)

    def test_anh_doi_thi_file_kem_het_hieu_luc(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "a.png"
            self.assertIsNone(DC.doc(f))
            f.write_bytes(b"mot")
            DC.ghi(f, trang(), 390)
            self.assertEqual(len(DC.doc(f)["dong"]), len(trang()["dong"]))
            f.write_bytes(b"hai")
            self.assertIsNone(DC.doc(f))


class CanhTrang(unittest.TestCase):
    """cảnh dựng thật: có file kèm thì canh theo dòng, không có thì y như trước"""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pub = Path(t.name)
        self.ten = "episodes/bia/trang.png"
        ve_anh(self.pub / self.ten)
        khai = {self.ten: {"cau": 1, "vat": "page", "y": "trang", "ti_le": "1:1", "loai": "man_hinh", "web": {"page": "https://vidu.test/", "license": "bịa"}}}
        self.khai = khai

    def ke(self, kem, **k):
        if kem:
            DC.ghi(self.pub / self.ten, trang(), 390)
        ep, C = doc("mau_cu_ke_quay_banh")
        C["anh"] = self.khai
        C["canh"][4] = {"id": "web", "kieu": "trang_web", "cau": 4, "anh": self.ten, "dia_chi": "vidu.test", **k}
        co, dc = CG.PUB / self.ten, self.pub / self.ten
        with mock.patch.object(CG.Ghep if hasattr(CG, "Ghep") else self._lop(), "co_anh", lambda s, t: (IW, IH)), \
                mock.patch.object(self._lop(), "dong_chu", lambda s, t: DC.doc(dc)):
            k6, mix = K.ghep(ep, C, K._caps_gia(ep, C), dang_ao=C.get("dang_moi"))
        del co
        return next(l for c in k6["canh"] if c["id"] == "web" for l in c["lop"] if l["k"] == "khung"), K.soat(k6, mix)

    @staticmethod
    def _lop():
        return next(v for v in vars(CG).values() if isinstance(v, type) and "co_anh" in vars(v))

    def test_khong_co_file_kem_thi_nhu_cu(self):
        l, _ = self.ke(False)
        self.assertEqual((l["h"], l["vung"], l.get("troi")), (844, [], None))
        l, _ = self.ke(False, phong=[["4:nướng", 0.05, 0.31, 0.9, 0.2]])
        self.assertEqual(len(l["vung"][0]), 6)

    def test_tu_phong_vao_doan_da_chon(self):
        l, loi = self.ke(True)
        self.assertEqual((len(l["cam"]), len(l["vung"]), len(l["vung"][0])), (2, 1, 7))
        self.assertGreaterEqual(l["cam"][1][1], l["cam"][0][1])
        self.assertFalse([x for x in loi if not x.startswith("(nhắc)")])
        self.assertEqual(self.ke(True, phong=[])[0]["vung"], [])

    def dien(self, kem, **k):
        if kem:
            DC.ghi(self.pub / self.ten, trang(), 390)
        ep, C = doc("mau_v6_chup_anh")
        C["anh"].update(self.khai)
        C["canh"][6].update(anh=self.ten, **k)
        with mock.patch.object(K, "PUB", self.pub):
            c = dict(anh=self.ten, t=1.0, het=5.0, m={"khung": 2.0}, **k)
            K.canh_trang(c)
        return c

    def test_cu_dien(self):
        self.assertNotIn("cam", self.dien(False))
        c = self.dien(True, khung=[4, 30, 92, 24])
        self.assertIn(c["dai"], range(80, 135))
        fh = BS["tran_khung"]["day_hinh"] - BS["tran_khung"]["man_hinh_tu"]
        _, k, _, oy = c["cam"][0]
        for s in (0, c["troi"]):
            y = DC.mep(oy, k, fh, c["dai"], s)[1][0]
            self.assertFalse(DC.cat(DC.hang(trang(), IH), y, y))
        self.assertEqual(len(c["khungTrang"]), 5)

    def test_cho_khoanh_khong_bi_nhan_de(self):
        """ảnh cao hơn khung, chỗ khoanh ở nửa dưới: ảnh được dời lên cho nó nằm trong khung và phía trên nhãn chữ"""
        fh = BS["tran_khung"]["day_hinh"] - BS["tran_khung"]["man_hinh_tu"]
        c = self.dien(True, khung=[4, 50, 92, 20], cho="duoi_trai", chu="Ảnh rõ")
        _, k, _, oy = c["cam"][0]
        _, y, _, h, _ = c["khungTrang"]
        self.assertGreater(y * k + oy, 0)
        self.assertLess((y + h) * k + oy, fh - c["dai"] - 130)

    def test_chu_nho_thi_tu_phong(self):
        d = trang(co=11, buoc=18, le=0.2)
        ve = lambda: K.canh_trang(c)  # noqa: E731
        c = dict(anh=self.ten, t=1.0, het=5.0, m={})
        with mock.patch.object(K, "PUB", self.pub), mock.patch.object(DC, "doc", return_value=d):
            ve()
        self.assertEqual(len(c["cam"]), 2)
        self.assertGreater(c["cam"][1][1], c["cam"][0][1] * 1.2)


class Chup(unittest.TestCase):
    def test_mep_duoi_va_file_kem_tren_trang_that(self):
        """trang bịa cuộn trong máy, có lớp phủ khoá trang che đúng đoạn cần xem"""
        if not doan_phim.tim_chrome():
            self.skipTest("máy không có Chrome")
        import http.server
        import threading
        p = "".join(f"<p>Đoạn số {i} của trang bịa để thử máy chụp, dài đủ hai dòng chữ trên khổ hẹp.</p>" for i in range(60))
        html = ("<!doctype html><meta charset=utf-8><title>Trang bịa</title><style>body{margin:20px;font:16px/1.5 Arial;position:fixed}"
                "#phu{position:absolute;top:0;left:0;right:0;height:100vh;background:#fff}</style>" + p.replace("Đoạn số 30", "Chỗ cần xem") + "<div id=phu>Mở lại bảng trợ giúp</div>").encode()

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(html)

            def log_message(self, *a):
                pass
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.shutdown)
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "a.png"
            r = doan_phim.chup(f"http://127.0.0.1:{s.server_port}/", f, "3:2", "Chỗ cần xem", cho=0.2, _thu=True)
            d = DC.doc(f)
        self.assertTrue(0 < r["cho_can_xem"]["y"] < 1, r)
        self.assertTrue(all(0 <= x[1] < x[3] <= 1 for x in d["dong"]), "mép ảnh cắt ngang dòng chữ")
        self.assertGreater(len(d["dong"]), 4)
        self.assertTrue(0 <= d["vung"][1] < 1)


class DemHinh(unittest.TestCase):
    def dem(self, muc, dai=40.0, chi_chu=True):
        with tempfile.TemporaryDirectory() as t:
            pub = Path(t)
            for s, _, _ in muc:
                ve_anh(pub / s, chi_chu=chi_chu)
            scene = dict(durationSec=dai, beats=[dict(start=0, end=dai, cards=[dict(items=[dict(src=s, t=a, het=b) for s, a, b in muc])])])
            return DH.dem(scene, {s: {"src": s, "kind": "ui"} for s, _, _ in muc}, pub=pub)

    def test_trang_chu_dem_rieng(self):
        r = self.dem([("a.png", 2, 6), ("b.png", 10, 14)])
        self.assertEqual((r["so"], r["so_chu"], r["dem"]), (0, 2, {"trang_chu": 2}))
        self.assertIn("2 trang chữ", r["chu"])
        r = self.dem([("a.png", 2, 6)], chi_chu=False)
        self.assertEqual((r["so"], r["so_chu"], r["dem"]), (1, 0, {"man_hinh": 1}))

    def test_quang_dai_nhat(self):
        r = self.dem([("a.png", 2, 6), ("b.png", 22, 38)])
        self.assertEqual((r["trong"], r["trong_qua"]), ([16.0, 6.0, 22.0], True))
        self.assertIn("16 giây liền không có hình thật", r["chu"])
        self.assertFalse(self.dem([("a.png", 5, 14), ("b.png", 20, 38)])["trong_qua"])
        self.assertEqual(DH.trong_dai([(0, 10), (2, 4)], 12), (2, 10, 12))

    def test_chi_nhac(self):
        with mock.patch.object(DH, "cua_tap", return_value=self.dem([("a.png", 2, 6)])), tempfile.TemporaryDirectory() as t:
            g = DH.cong(Path("x"), {}, None, Path(t))
        self.assertEqual((g["pass"], g["blocking"]), (False, False))


class BoCucLon(unittest.TestCase):
    def test_khong_khai_la_bo_cuc_cu(self):
        for m in ("mau_v6_chup_anh", "mau_v6_dong_goi"):
            ep, C = doc(m)
            self.assertEqual(C.pop("bo_cuc"), "lon")  # bài mẫu khai bố cục mặc định của tập mới
            a, mix = K.ghep(ep, C, K._caps_gia(ep, C), dang_ao=C.get("dang_moi"))
            self.assertEqual(a, K.ghep(ep, {**C, "bo_cuc": "goc"}, K._caps_gia(ep, C), dang_ao=C.get("dang_moi"))[0])
            self.assertNotIn("boCuc", a)
            self.assertNotIn("vung", K.ban_do(ep, a, mix)["v6"])
            b, mix = K.ghep(ep, {**C, "bo_cuc": "lon"}, K._caps_gia(ep, C), dang_ao=C.get("dang_moi"))
            self.assertEqual(b.pop("boCuc"), "lon")
            self.assertEqual(a, b)  # chỉ thêm đúng một cờ

    def test_khong_cham_nhau_day_van_sach(self):
        L = BS["bo_cuc_lon"]
        self.assertGreaterEqual(L["tu_y"], BS["khung"]["dau_khong_chu_den_y"])
        self.assertLessEqual(K.THE_LON_DUOI, L["phu_de_y"])
        self.assertLessEqual(L["phu_de_y"] + 136, 1556 - L["cu_cao"] + 4)
        self.assertLess(1556, BS["khung"]["day_sach_tu_y"])

    def test_gia_tri_la(self):
        ep, C = doc("mau_v6_dong_goi")
        with self.assertRaises(K.LoiCanh):
            K.ghep(ep, {**C, "bo_cuc": "to"}, K._caps_gia(ep, C))


class BaiMau(unittest.TestCase):
    def test_qua_cong_kiem_cua_repo_du_kho_chung_co_tap_giong_het(self):
        import make_episode as ME
        truoc = {f: f.read_bytes() for f in (ROOT / "examples").rglob("*") if f.is_file()}
        with mock.patch.dict(os.environ):
            os.environ.pop("VH_FP_DIR", None)
            for m in MAU:
                with self.subTest(m):
                    with mock.patch.object(AR, "all_fingerprints", side_effect=lambda: [self._giong(m)]):
                        loi = [x for x in ME.validate(ROOT / "examples" / m / "episode.json") if not x.startswith("cảnh báo")]
                    self.assertEqual(loi, [])
        self.assertEqual(truoc, {f: f.read_bytes() for f in (ROOT / "examples").rglob("*") if f.is_file()})

    @staticmethod
    def _giong(m):
        return {"id": "tap_khac", "made_at": "2026-01-01T00:00", "khuon": "v6", "tro": ["go_bang"], "body_scenes": ["v6:anh_lon"], "end_frame": "v6:ghim_nhom"}

    def test_mau_khong_so_tap_that_thi_so(self):
        f = [{"id": "cu", "made_at": "2026-01-01T00:00", "bgm": "a"}]
        with mock.patch.object(AR, "all_fingerprints", return_value=f), mock.patch.dict(os.environ):
            os.environ.pop("VH_FP_DIR", None)
            self.assertEqual(AR.previous({"id": MAU[0]}), [])
            self.assertEqual(AR.previous({"id": "tap_that"}), f)
            os.environ["VH_FP_DIR"] = "/khong_co"  # chỉ định kho thì vẫn so
            self.assertEqual(AR.previous({"id": MAU[0]}), f)

    def test_lam_tren_ban_chep(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"VH_OUT_ROOT": t}):
            p = ROOT / "examples" / MAU[0] / "episode.json"
            q = mau.ban_lam(p)
            self.assertNotIn(ROOT / "examples", q.parents)
            self.assertEqual((q.parent.name, q.read_bytes()), (MAU[0], p.read_bytes()))
            q.write_text("{}", encoding="utf-8")
            os.utime(q, (p.stat().st_mtime + 9,) * 2)
            self.assertEqual(mau.ban_lam(p).read_text(encoding="utf-8"), "{}")  # phần máy ghi thêm được giữ
            that = Path(t) / "episodes" / "x" / "episode.json"
            self.assertEqual(mau.ban_lam(that), that.resolve())
            os.environ.pop("VH_FP_DIR", None)
            self.assertIn(Path(t).resolve(), AR.write({"id": MAU[0]}).resolve().parents)

    def test_dung_chay_tren_ban_chep(self):
        for f in ("build_episode.py", "asset_tap.py", "doan_phim.py"):
            self.assertIn("mau.ban_lam(a.episode_json)", (ROOT / "scripts" / f).read_text(encoding="utf-8"))

    def test_loi_moi_chi_hua_viec_nhom_lam(self):
        for m in MAU:
            t = (ROOT / "examples" / m / "episode.json").read_text(encoding="utf-8")
            self.assertNotIn("góp ý ảnh", t)
            self.assertNotIn("gửi thêm kho ảnh", t)


class AnhThu(unittest.TestCase):
    def test_moi_khuon_ghep_duoc_khong_can_anh(self):
        thay = set()
        for m in MAU:
            with self.subTest(m):
                props, caps, (vao, _) = anh_thu.ghep(ROOT / "examples" / m / "episode.json")
                thieu = set()
                con = set()
                anh_thu.thay_thieu(anh_thu.thay_thieu(props, thieu), con)
                self.assertEqual(con, set())
                self.assertTrue((ROOT / "remotion-app" / vao).is_file())
                self.assertEqual(len(anh_thu.giay_xem(caps)), len(caps) + 1)
                thay.add(vao)
        self.assertEqual(len(thay), 4)

    def test_readme_ghi_lenh(self):
        import re
        ds = re.findall(r"scripts/anh_thu\.py (examples/\S+/episode\.json)", (ROOT / "README.md").read_text(encoding="utf-8"))
        khuon = [json.loads((ROOT / f).read_text(encoding="utf-8")).get("khuon") for f in ds]
        self.assertEqual(sorted(map(str, khuon)), ["None", "cu_ga", "cu_ke", "the_ke", "v5", "v6"])  # đủ sáu format

    def test_de_giao_uu_tien_man_hinh_cong_cu(self):
        import make_episode as ME
        import noi_chinh_thuc as NCT
        self.assertLess(NCT.THU_TU.index("màn hình của chính công cụ"), NCT.THU_TU.index("trang trợ giúp"))
        self.assertIn(NCT.THU_TU, ME.DAN_HINH_THAT)


if __name__ == "__main__":
    unittest.main()
