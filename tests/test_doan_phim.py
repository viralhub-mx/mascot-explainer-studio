"""Đoạn phim tắt tiếng trong khung điện thoại / trình duyệt (docs/DOAN_PHIM.md, Sếp duyệt 27/12/2026).
Chạy: .venv/bin/python -m unittest tests.test_doan_phim      (không mạng, không render, không gọi máy nhìn; phim thử do ffmpeg tự vẽ)"""
import copy
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from bang_so import BS  # noqa: E402

import asset_tap  # noqa: E402
import doan_phim as DP  # noqa: E402
import khuon6  # noqa: E402
import khuon_cu_ga as CG  # noqa: E402
import pixabay_media as PM  # noqa: E402
import qa_safe  # noqa: E402

KHAI = dict(file="goc.mp4", tu=0.5, dai=3, mo_ta="trang bảng giá của một công cụ", nguon="https://vi-du.example/gia", quyen="trang công khai, trích để minh hoạ, có ghi nguồn")


def mau(ten: str, canh: str, moi: dict, doan: dict | None = None):
    ep, C = (json.loads((ROOT / "examples" / ten / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
    i = next(i for i, c in enumerate(C["canh"]) if c["id"] == canh)
    C["canh"][i] = {"id": canh, "cau": C["canh"][i]["cau"], **moi}
    C["doan"] = {"trang": {**KHAI, **(doan or {})}}
    return ep, C


def v6(doan=None, **kw):
    ep, C = mau("mau_v6_chup_anh", "soat", {"kieu": "doan_phim", "doan": "trang", **kw}, doan)
    C["tro"] = [t for t in C["tro"] if not str(t["luc"]).startswith(("9:", "S9", "@soat"))]
    return ep, C


def ke(doan=None, lop=None):
    return mau("mau_cu_ke_quay_banh", "dong", {"lop": [{"doan": "trang", **(lop or {})}, {"cu": "book", "x": 860, "cao": 430}]}, doan)


def ga(doan=None):
    return mau("mau_cu_ga_gio_qua", json.loads((ROOT / "examples/mau_cu_ga_gio_qua/canh.json").read_text(encoding="utf-8"))["canh"][2]["id"], {"lop": [{"doan": "trang"}]}, doan)


def ghep(ep, C):
    return khuon6.ghep(ep, C, khuon6._caps_gia(ep, C))


def phim(ra: Path, loc: str = "testsrc2=s=1280x900:r=25", giay: float = 5) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-t", str(giay), "-i", loc, "-f", "lavfi", "-t", str(giay), "-i", "sine", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(ra)], check=True)
    return ra


class Khai(unittest.TestCase):
    def loi(self, **kw):
        d = {k: v for k, v in {**KHAI, **kw}.items() if v is not ...}
        return " | ".join(DP.loi_khai("trang", d))

    def test_du_thi_sach(self):
        self.assertEqual(self.loi(), "")
        self.assertEqual(self.loi(file=..., nguon=..., quay={"url": "https://vi-du.example/gia"}), "")  # tự quay thì link trang là nguồn

    def test_thieu_nguon_hoac_quyen_thi_chan(self):
        for x in (..., "", "  ", "TODO(Sếp): hỏi", "chưa rõ", "?", None):
            self.assertIn("nguon", self.loi(nguon=x), x)
            self.assertIn("quyen", self.loi(quyen=x), x)
        for tap in (v6, ke, ga):  # chặn ngay lúc ghép, trước khi cắt phim
            ep, C = tap()
            del C["doan"]["trang"]["quyen"]
            with self.assertRaisesRegex(khuon6.LoiCanh, "quyen"):
                ghep(ep, C)

    def test_khai_sai(self):
        for kw, chu in ((dict(dai=1.5), "từ 2 tới 5"), (dict(dai=6), "từ 2 tới 5"), (dict(tu=-1), "tu"), (dict(khung="tivi"), "khung"), (dict(loai="ai"), "AI"), (dict(cat=[.5, 0, .6, 1]), "cat"),
                        (dict(phong={"x": 2, "y": 0}), "phong"), (dict(phong={"x": .5, "y": .5, "to": 9}), "phong"), (dict(tieng=True), "không hiểu trường tieng"), (dict(quay={"url": "https://a.example"}), "một trong hai")):
            self.assertIn(chu, self.loi(**kw), kw)

    def test_goi_ten_chua_khai(self):
        ep, C = v6()
        C["doan"] = {}
        with self.assertRaisesRegex(khuon6.LoiCanh, "chưa khai đoạn phim"):
            ghep(ep, C)


class TrenHinh(unittest.TestCase):
    def test_du_to_du_lau_o_moi_khuon(self):
        for tap in (v6, ke, ga):
            for khung in DP.KHUNG:
                ep, C = tap(dict(khung=khung))
                k6, mix = ghep(ep, C)
                self.assertFalse([x for x in khuon6.soat(k6, mix) if "đoạn phim" in x and not x.startswith("(nhắc)")], (tap.__name__, khung))
                o = next(p for c in k6["canh"] for p in [c.get("phim"), *(l.get("phim") for l in c.get("lop", []))] if p)
                x0, y0, x1, y1 = DP.tren_man(o)
                self.assertGreaterEqual((x1 - x0) * (y1 - y0) / (1080 * 1920), 0.35)
                self.assertLessEqual(y1, BS["bo_cuc_lon"]["phu_de_y"] if tap is v6 else 1400)  # trên phụ đề, nên trên cả 18 % đáy
                self.assertGreaterEqual(min(x0, 1080 - x1), 0)
                self.assertEqual(khuon6.so_la(ep, k6), [])  # link, giấy phép không bị coi là chữ trên thẻ

    def test_nho_qua_hoac_cham_phu_de_thi_loi(self):
        for lop, chu in ((dict(rong=600, cao=500), "phải từ 35%"), (dict(y=1200), "trên phụ đề"), (dict(x=800), "nằm trong màn hình")):
            self.assertIn(chu, " ".join(x for x in khuon6.soat(*ghep(*ke(lop=lop))) if not x.startswith("(nhắc)")), lop)

    def test_v6_khong_dung_chung_de_muc(self):
        with self.assertRaisesRegex(khuon6.LoiCanh, "bỏ \"muc\""):
            ghep(*v6(muc="nhu_truoc"))

    def test_phong_theo_chu(self):
        ep, C = v6(dict(phong={"x": .2, "y": .3, "luc": "9:xem"}))
        k6, _ = ghep(ep, C)
        w = next(w for w in k6["caps"][8]["words"] if w["w"].lower().startswith("xem"))
        self.assertAlmostEqual(next(c for c in k6["canh"] if c.get("phim"))["phim"]["phong"]["luc"], w["start"], places=2)

    def test_tap_cu_khong_doi(self):
        """tập không khai đoạn phim: dữ liệu dựng và dấu khoá asset không có gì mới"""
        for ten in ("mau_v6_chup_anh", "mau_cu_ke_quay_banh", "mau_cu_ga_gio_qua"):
            f = ROOT / "examples" / ten
            ep, C = (json.loads((f / x).read_text(encoding="utf-8")) for x in ("episode.json", "canh.json"))
            k6, mix = ghep(ep, C)
            self.assertNotIn('"phim"', json.dumps(k6))
            self.assertFalse([c for c in asset_tap.lap(ep, C)["cau"] if "doan" in c])
            self.assertEqual(DP.kiem(f / "episode.json"), [])

    def test_ma_dung_lay_dung_mot_hinh(self):
        """dựng lại ra đúng khung: phim phát theo số khung (Freeze + OffthreadVideo), không theo đồng hồ; tắt tiếng; không mờ chồng"""
        t = (ROOT / "remotion-app/src/doan_phim/DoanPhim.tsx").read_text(encoding="utf-8")
        self.assertRegex(t, r"<Freeze frame=\{hinhThu\(p, s\)\}><OffthreadVideo [^>]*muted")
        self.assertNotRegex(t, r"\bopacity\b|<Video|<video|Math\.random|Date\.")

    def test_bang_tra_co_cach_khai(self):
        for t in (khuon6.bang_kieu(), CG.bang_kieu(), CG.bang_kieu("cu_ke")):
            self.assertIn("docs/DOAN_PHIM.md", t)
            self.assertIn('"quyen"', t)


class CongMay(unittest.TestCase):
    def test_s4_s11_thay_doan_phim(self):
        for tap in (v6, ke, ga):
            ep, C = tap()
            k6, mix = ghep(ep, C)
            sc = khuon6.ban_do(ep, k6, mix)
            src = DP.duong(ep["id"], "trang")
            it = [x for b in sc["beats"] for c in b["cards"] for x in c["items"] if x["src"] == src]
            self.assertTrue(it and it[0]["doan"], tap.__name__)
            self.assertIn(src, khuon6.anh_ngan(sc)[1])
            self.assertNotIn("trang.mp4", khuon6.anh_ngan(sc)[0])
            self.assertIn(src, re.findall(r'"src":\s*"([^"]+\.mp4)"', json.dumps(sc)))
            for b in sc["beats"]:
                b["end"] = min(b["end"], it[0]["t"] + 1.2)
            for x in it:
                x["het"] = it[0]["t"] + 1.2
            self.assertIn("trang.mp4", khuon6.anh_ngan(sc)[0])  # hiện 1,2 giây thì cổng S4 bắt

    def test_s11_chan_phim_khong_nguon(self):
        """chạy đúng cổng thật qa_safe.kiem trên một video thử 6 giây"""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            v = phim(d / "v.mp4", "color=0xF5F1E8:s=360x640:r=30", 6)
            src = "episodes/bia/doan/trang.mp4"
            sc = dict(id="bia", beats=[dict(id="b01_a_0", segment="a", start=0, end=6, caption=dict(text="câu thử", start=0, end=6, words=[]), cards=[dict(key="c", type="v6", t=0, items=[dict(src=src, t=0, het=6, doan=True, hop=[54, 205, 1026, 953])], chu=[])])])
            (d / "remotion-app" / "public").mkdir(parents=True)
            (d / "episodes" / "bia").mkdir(parents=True)
            chu = [dict(text="chữ rất nhỏ trong trang", conf=1, x0=200, x1=500, y0=500, y1=514)]
            with mock.patch.object(qa_safe, "doc_chu", side_effect=lambda fs: [list(chu) for _ in fs]), mock.patch.object(qa_safe, "nam_trong_anh", return_value=False):
                r = qa_safe.kiem(v, sc, None, None, None, d / "remotion-app" / "public", d / "o1")["cong"]
                self.assertIs(r["S11"]["dat"], False)
                self.assertIs(r["S5"]["dat"], True)  # chữ nhỏ nằm trong trang được quay: không phải chữ mình vẽ
                (d / "episodes" / "bia" / "credits.json").write_text(json.dumps({"images": [dict(src=src, license="CC0")]}), encoding="utf-8")
                chu[0].update(y0=1000, y1=1014)
                r = qa_safe.kiem(v, sc, None, None, None, d / "remotion-app" / "public", d / "o2")["cong"]
                self.assertIs(r["S11"]["dat"], True)
                self.assertIs(r["S5"]["dat"], False)  # ngoài khung phim thì vẫn bắt như cũ


class CatPhim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory()
        cls.d = Path(cls.t.name)
        cls.goc = phim(cls.d / "goc.mp4")

    @classmethod
    def tearDownClass(cls):
        cls.t.cleanup()

    def test_30_hinh_khong_tieng_dung_do_dai_va_lap_lai_duoc(self):
        a, b = self.d / "a.mp4", self.d / "b.mp4"
        self.assertEqual(DP.cat(self.goc, a, 0.5, 2, [0.1, 0.1, 0.5, 0.5]), (640, 450))
        DP.cat(self.goc, b, 0.5, 2, [0.1, 0.1, 0.5, 0.5])
        s = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(a)], stdout=subprocess.PIPE, check=True).stdout)["streams"]
        self.assertEqual([(x["codec_type"], x["r_frame_rate"], x["nb_frames"], x["color_space"]) for x in s], [("video", "30/1", "60", "bt709")])
        self.assertEqual(DP.vet_khung(a), DP.vet_khung(b))
        self.assertEqual(len(DP.vet_khung(a)), 60)

    def test_phim_thua_hinh_van_dung_giay(self):
        """quay màn hình thường chỉ ghi khi có thay đổi: hình cách nhau 2 giây, cắt từ giây 3 vẫn phải ra hình của giây 2, đủ 60 hình"""
        g, a = self.d / "thua.mp4", self.d / "thua_cat.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-t", "8", "-i", "color=black:s=320x240:r=1/2,geq=lum='40+N*50':cb=128:cr=128", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(g)], check=True)
        DP.cat(g, a, 3, 2)
        px = subprocess.run(["ffmpeg", "-v", "error", "-i", str(a), "-vf", "scale=1:1,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, check=True).stdout
        self.assertEqual(len(px), 60)
        self.assertGreater(px[-1] - px[0], 30)  # giây 3 là hình thứ hai, từ giây 4 là hình thứ ba

    def test_do_net(self):
        ro = DP.do_net(DP.khung_soat(self.goc, 100))
        mo = DP.do_net(DP.khung_soat(phim(self.d / "mo.mp4", "testsrc2=s=1280x900:r=25,gblur=sigma=14", 2), 40))
        trong = DP.do_net(DP.khung_soat(phim(self.d / "trong.mp4", "color=white:s=1280x900:r=25", 2), 40))
        self.assertGreater(ro["net"], DP.SO["net_toi_thieu"] * 3)
        self.assertLess(mo["net"], DP.SO["net_toi_thieu"])
        self.assertTrue(trong["trong"] and trong["dung"] and not ro["trong"] and not ro["dung"])
        p = dict(w=1280, h=900)
        self.assertEqual(DP.loi_net(KHAI, {**p, **ro}, "v6"), [])
        self.assertIn("mờ", DP.loi_net(KHAI, {**p, **mo}, "v6")[0])
        self.assertIn("trống", DP.loi_net(KHAI, {**p, **trong}, "v6")[0])
        self.assertIn("nhỏ quá", DP.loi_net({**KHAI, "phong": {"x": .5, "y": .5, "to": 3}}, {**p, **ro}, "v6")[0])


class CaTap(unittest.TestCase):
    """lam -> kiem trên thư mục tạm; máy nhìn là hàm giả"""
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        for k, v in dict(PUB=self.d / "pub").items():
            p = mock.patch.object(DP, k, v)
            p.start()
            self.addCleanup(p.stop)
        self.ep, self.C = v6()
        self.f = self.d / "tap" / "episode.json"
        self.f.parent.mkdir()
        phim(self.f.parent / "goc.mp4")
        self.ghi()

    def ghi(self):
        self.f.write_text(json.dumps(self.ep), encoding="utf-8")
        self.f.with_name("canh.json").write_text(json.dumps(self.C), encoding="utf-8")

    def lam(self, tra=(True, "ổn")):
        with mock.patch.object(PM, "vision_ok", side_effect=tra if callable(tra) else lambda *a, **k: tra) as m:
            return *DP.lam(self.f), m.call_args_list

    def test_tron_luong(self):
        self.assertIn("chưa chuẩn bị", DP.kiem(self.f)[0])
        ma, loi, hoi = self.lam()
        self.assertEqual((ma, loi, len(hoi)), (0, [], 3))  # cổng ảnh xem đủ 3 khung
        self.assertIn(PM.CAM_MAT, hoi[0].args[1]["forbid"])
        self.assertNotIn("bàn tay", hoi[0].args[1]["forbid"])
        self.assertEqual(DP.kiem(self.f), [])
        self.assertEqual(asset_tap._credits(self.f)[DP.duong(self.ep["id"], "trang")]["page_url"], KHAI["nguon"])
        self.assertEqual(len(self.lam()[2]), 0)  # chạy lại: không cắt, không hỏi lại
        self.C["doan"]["trang"]["tu"] = 1
        self.ghi()
        self.assertIn("đã đổi sau khi cắt", DP.kiem(self.f)[0])

    def test_mot_khung_truot_la_truot(self):
        kq = iter([(True, ""), (True, ""), (False, "có người")])
        ma, loi, _ = self.lam(lambda *a, **k: next(kq))
        self.assertEqual(ma, 3)
        self.assertIn("khung 3: có người", loi[0])
        self.assertIn("chưa qua máy nhìn", DP.kiem(self.f)[0])

    def test_may_nhin_het_han_muc_thi_cho(self):
        self.assertEqual(self.lam((False, f"chưa nhìn được — {PM.CHUA_CHAM}"))[0], DP.MAY_NHIN_LOI)
        self.assertTrue(DP.kiem(self.f))

    def test_file_ngan_hoac_thieu(self):
        self.C["doan"]["trang"]["tu"] = 4
        self.ghi()
        self.assertIn("không đủ để lấy", self.lam()[1][0])
        self.C["doan"]["trang"]["file"] = "khac.mp4"
        self.ghi()
        self.assertIn("không có file", self.lam()[1][0])

    def test_bang_do_quyen_khoi_file_canh(self):
        self.lam()
        C = copy.deepcopy(self.C)
        self.C["doan"]["trang"]["quyen"] = "giấy phép khác"
        self.ghi()
        self.assertIn("credits.json", DP.kiem(self.f)[0])
        self.C = C


class QuayTrang(unittest.TestCase):
    def test_chi_trang_cong_khai(self):
        for u in ("file:///etc/hosts", "ftp://a.example/x", "http://localhost:3000", "http://127.0.0.1/", "http://192.168.1.4/", "http://[::1]/", "http://may.local/", "http://nas/", "https://ten:mk@a.example/",
                  "https://a.example/login", "https://a.example/users/sign_in", "https://a.example/wp-login.php", "https://a.example/dang-nhap", "https://support.a.example/accounts/login", "https://support.a.example/accounts", "https://a.example/accounts/answer/1", "https://a.example/x?token=abc", "javascript:alert(1)", "", None, 5):
            self.assertTrue(DP.loi_url(u, mang=False), u)
        for u in ("https://vi-du.example/gia", "https://vi-du.example/blog/login-la-gi", "https://support.a.example/accounts/answer/12?hl=vi"):
            self.assertIsNone(DP.loi_url(u, mang=False), u)
        with mock.patch.object(DP.socket, "getaddrinfo", return_value=[(0, 0, 0, "", ("10.0.0.7", 443))]):
            self.assertIn("nội bộ", DP.loi_url("https://vi-du.example/"))

    def test_quay_that_tren_may(self):
        """trang thử trên máy này: cuộn đúng chỗ, đủ hình, không lệnh gửi dữ liệu nào tới được máy chủ, trang đăng nhập bị từ chối"""
        try:
            DP.tim_chrome()
        except DP.LoiQuay:
            self.skipTest("máy không có Chrome")
        den = []

        class May(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                den.append(("GET", self.path))
                than = "<input type=password>" if "kin" in self.path else "".join(f"<p style='font-size:22px;margin:{8 if 'dinh' in self.path else 40}px 0'>Dòng số {i} của trang thử</p>" for i in range(60)) + "<h2>Bảng giá ở đây</h2>" + "<p>cuối</p>" * 60 + \
                    ("<meta name=viewport content='width=device-width'><div style='position:fixed;top:0;left:0;right:0;height:57px;background:#fff'>Thanh</div>" if "dinh" in self.path else "") + \
                    "<script>fetch('/gui',{method:'POST',body:'x'});navigator.sendBeacon('/gui','x')</script>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"<title>Thử</title><body>{than}".encode())

            def do_POST(self):
                den.append(("POST", self.path))
                self.send_response(204)
                self.end_headers()

            def log_message(self, *a):
                pass
        sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), May)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(sv.server_close)
        self.addCleanup(sv.shutdown)
        goc = f"http://127.0.0.1:{sv.server_port}"
        with tempfile.TemporaryDirectory() as d:
            ra = Path(d) / "q.mp4"
            kq = DP.quay(goc + "/", ra, "dien_thoai", "cu_ke", 1, "bảng giá", cho=0.2, _thu=True)
            m = DP.do(ra)
            self.assertEqual((m["w"], round(m["dai"] * 30)), (1560, 30))
            self.assertAlmostEqual(kq["cho_can_xem"]["y"], 0.42, delta=0.05)
            self.assertEqual({x[0] for x in den}, {"GET"})
            self.assertGreaterEqual(kq["chan"], 1)
            kq = DP.quay(goc + "/dinh", ra, "dien_thoai", "cu_ke", 1, "bảng giá", cho=0.2, _thu=True)  # thanh dính đầu trang: không dòng nào bị mép thanh cắt ngang
            self.assertEqual(kq["mep"], 2)
            cao = 57 / (int(kq["co"].split("x")[1]) / 4)
            self.assertFalse([x for x in kq["dong"] if x[5].startswith("Dòng") and x[1] + 0.003 < cao < x[3] - 0.003])
            self.assertTrue(any(x[5].startswith("Dòng") for x in kq["dong"]))
            with self.assertRaisesRegex(DP.LoiQuay, "đăng nhập"):
                DP.quay(goc + "/kin", ra, cho=0.1, _thu=True)
            with self.assertRaisesRegex(DP.LoiQuay, "không có chữ"):
                DP.quay(goc + "/", ra, den="chữ không hề có", cho=0.1, _thu=True)

    def test_chup_giua_trang_khong_cat_dong_chu(self):
        """chụp giữa trang: thanh dính ở đầu trang bị ẩn, mép trên ảnh rơi vào khe giữa hai dòng chữ; chụp đầu trang thì giữ nguyên thanh"""
        try:
            DP.tim_chrome()
        except DP.LoiQuay:
            self.skipTest("máy không có Chrome")
        from PIL import Image

        class May(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                than = "".join(f"<p style='margin:0'>HHHHHHHH dòng {i}</p>" for i in range(80)) + "<b>Mười mã ở đây</b>" + "<p style='margin:0'>HHHHHHHH</p>" * 80
                self.wfile.write(f"<title>Thử</title><body style='margin:0;background:#fff;color:#000;font:700 {co[0]}px/1.5 Arial'><div style='position:sticky;top:0;height:50px;background:#f00'></div>{than}".encode())

            def log_message(self, *a):
                pass
        co = [30]
        sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), May)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(sv.server_close)
        self.addCleanup(sv.shutdown)
        goc = f"http://127.0.0.1:{sv.server_port}/"
        with tempfile.TemporaryDirectory() as d:
            ra = Path(d) / "a.png"
            for co[0] in (30, 34, 41):
                kq = DP.chup(goc, ra, den="mười mã", cho=0.1, _thu=True)
                with Image.open(ra) as im:
                    dau = im.convert("RGB").crop((0, 0, im.width, 9))
                    self.assertEqual(dau.getextrema(), ((255, 255),) * 3, f"cỡ chữ {co[0]}: mép trên dính chữ hoặc thanh đầu trang")
                self.assertTrue(0.3 < kq["cho_can_xem"]["y"] < 0.6, kq)
            DP.chup(goc, ra, cho=0.1, _thu=True)
            with Image.open(ra) as im:
                self.assertEqual(im.convert("RGB").getpixel((im.width // 2, 20)), (255, 0, 0))


class Pixabay(unittest.TestCase):
    def test_loc(self):
        v = dict(large=dict(url="https://x/l.mp4", width=1920, height=1080))
        hits = [dict(id=1, pageURL="p1", user="a", tags="coffee, cup", duration=9, videos=v), dict(id=2, pageURL="p2", user="b", tags="woman, portrait, coffee", duration=9, videos=v), dict(id=3, pageURL="p3", user="c", tags="tea", duration=1, videos=v),
                dict(id=4, pageURL="p4", user="d", tags="hands, coffee", duration=9, videos=v)]
        with mock.patch.object(PM, "_key", return_value="bimat"), mock.patch.object(PM, "_get", return_value=json.dumps({"hits": hits}).encode()):
            self.assertEqual([x["id"] for x in DP.tim_pixabay("coffee")], [1, 4])  # có tay thì được, chụp chân dung thì không
        with mock.patch.object(PM, "_key", return_value="bimat"), mock.patch.object(PM, "_get", side_effect=OSError("https://…key=bimat")):
            with self.assertRaises(DP.LoiQuay) as e:
                DP.tim_pixabay("coffee")
            self.assertNotIn("bimat", str(e.exception))


if __name__ == "__main__":
    os.environ.setdefault("VH_MODE", "edit")
    unittest.main()
