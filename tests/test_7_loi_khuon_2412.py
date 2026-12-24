"""7 lỗi khuôn v6 (Sếp duyệt sửa 24/12/2026): S7 báo nhầm, the_lat mất chữ, câu hỏi dien_thoai trễ, dấu chữ hoa đè dòng trên, cú che chữ, giọng 3 bản/câu, logo. Dữ liệu bịa."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import build_audio as BA  # noqa: E402
import khuon6 as K  # noqa: E402
import qa_safe as Q  # noqa: E402

V6 = ROOT / "remotion-app" / "src" / "khuon6"
A, B = "Giấy vụn thì rẻ, lót vào cho kín.", "Thùng to quá thì đồ bên trong lắc."


def mau():
    return tuple(json.loads((ROOT / "examples" / "mau_v6_dong_goi" / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


def ghep(sua):
    ep, C = mau()
    sua(C, {c["id"]: c for c in C["canh"]})
    return K.ghep(ep, C, K._caps_gia(ep))


def dong(text, conf, y0=1000, x0=240, x1=840):
    return dict(text=text, conf=conf, x0=x0, x1=x1, y0=y0, y1=y0 + 66)


class ChuDe(unittest.TestCase):
    """S7: phụ đề sạch mà độ tin thấp thì qua, chữ đè thật thì vẫn chặn"""
    CAPS = [dict(text=A, start=0.0, end=2.4), dict(text=B, start=2.6, end=5.0)]

    def chay(self, khung, lai=None, caps=None):
        """khung: các dòng máy đọc ở từng mẫu 0,5 s; lai: kết quả khi cắt riêng dòng đọc lại"""
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "k.jpg"
            Image.new("RGB", (1080, 1920), "#F5F1E8").save(f)
            with mock.patch.object(Q, "doc_chu", side_effect=lambda fs: [lai or [] for _ in fs]) as goi:
                r = Q.chu_de([f] * len(khung), khung, caps or self.CAPS, True, Path(d) / "soi")
            return r, goi.call_count

    def test_cau_sach_do_tin_thap_khong_bao(self):
        self.assertEqual(self.chay([[dong(A, .3)]] * 3, [dong(A, 1)])[0], [])
        hai = [dong("Giấy vụn thì rẻ,", 1, 940.5), dong("lót vào cho kín.", .3, 1023)]
        self.assertEqual(self.chay([hai] * 3, [dong("lót vào cho kín.", .5)])[0], [])

    def test_ve_sau_cau_bua(self):
        caps = [dict(text=A, start=0.0, end=2.4, tach=dict(t=.4, chu="lót vào cho kín."))]
        self.assertEqual(self.chay([[dong("lót vào cho kín.", .3)]] * 3, [dong("lót vào cho kín.", 1)], caps)[0], [])

    def test_chu_roi_van_chan(self):
        r, goi = self.chay([[dong("Giẫy vựn thí rẽ lọt vao chõ kin", .3)]] * 2)
        self.assertEqual(len(r), 1)
        self.assertEqual(goi, 0)

    def test_dung_mot_lop_ma_con_chu_thua_van_chan(self):
        for thua in (dong("Thùng to quá thì", .3, 1040), dong("to quá", 1, 1040), dong("ìđồ", .5, 1000, 850, 900)):
            self.assertEqual(len(self.chay([[dong(A, .3), thua]] * 2, [dong(A, 1)])[0]), 1, thua["text"])

    def test_thieu_mot_phan_phu_de_van_chan(self):
        self.assertEqual(len(self.chay([[dong("Giấy vụn thì rẻ,", .3)]] * 2, [dong("Giấy vụn thì rẻ,", 1)])[0]), 1)

    def test_sai_dau_hoac_sai_cau_van_chan(self):
        self.assertEqual(len(self.chay([[dong(A.replace("rẻ", "rẽ"), .3)]] * 2, [dong(A, 1)])[0]), 1)
        self.assertEqual(len(self.chay([[dong(B, .3)]] * 2, [dong(B, 1)])[0]), 1)  # chữ của câu sau hiện sớm hơn 1,5 s

    def test_doc_lai_van_khong_chac_thi_chan(self):
        for lai in ([], [dong(A, .3)], [dong("c" + A, 1)]):
            self.assertEqual(len(self.chay([[dong(A, .3)]] * 2, lai)[0]), 1)

    def test_mot_mau_don_khong_bao_nhu_cu(self):
        self.assertEqual(self.chay([[dong("Giẫy vựn thí rẽ lọt vao", .3)], [dong(A, 1)]])[0], [])

    @unittest.skipUnless(sys.platform == "darwin", "cần Apple Vision")
    def test_may_doc_that(self):
        F = ImageFont.truetype(str(K.PUB / "fonts" / "BeVietnamPro-Black.ttf"), 48)
        with tempfile.TemporaryDirectory() as d:
            fs = []
            for i, (k, dx, dy) in enumerate(((0, 0, 0), (.75, 0, 0), (.75, 0, 12), (1, 0, 6))):  # khung 0 sạch, còn lại hai lớp đè nhau
                im = Image.new("RGB", (1080, 1920), "#F5F1E8")
                for t, a, x, y in ((A, 1, 0, 0), (B, k, dx, dy)):
                    L = Image.new("RGBA", im.size, (0, 0, 0, 0))
                    ImageDraw.Draw(L).text((540 + x, 1028 + y), t, font=F, fill=(31, 31, 31, int(255 * a)), anchor="mm")
                    im.paste(L, (0, 0), L)
                fs.append(Path(d) / f"{i}.png")
                im.save(fs[-1])
            chu = Q.doc_chu(fs)
            thay = [bool(Q.chu_de([f] * 2, [c] * 2, self.CAPS, True, Path(d) / "soi")) for f, c in zip(fs, chu)]
            self.assertEqual(thay, [False, True, True, True])


class TheLat(unittest.TestCase):
    def the(self, chu, phia="truoc"):
        def sua(C, c):
            c["lac"][phia]["chu"] = chu
        k6, mix = ghep(sua)
        return next(c for c in k6["canh"] if c["id"] == "lac").get("co", {}), [x for x in K.soat(k6, mix) if "the_lat" in x]

    def test_vua_thi_khong_doi(self):
        for x in ("IM RE", "KHÔNG NGHE\nTIẾNG GÌ"):
            self.assertEqual(self.the(x), ({}, []), x)

    def test_dai_thi_thu_nho_cho_du_chu(self):
        x = "KHÔNG NGHE TIẾNG GÌ"
        co, loi = self.the(x)
        self.assertEqual(loi, [])
        self.assertGreater(K.rong_chu(x, 54, -4), 510)  # cỡ cũ tràn mép thẻ
        self.assertLessEqual(K.rong_chu(x, co["truoc"], -4), 487)

    def test_khong_vua_thi_chan(self):
        for phia in ("truoc", "sau"):
            for x in ("KHÔNG NGHE THẤY MỘT TIẾNG NÀO", "NGẮN\nKHÔNG NGHE THẤY MỘT TIẾNG NÀO"):
                self.assertIn("tràn khung", self.the(x, phia)[1][0])
            self.assertIn("hơn 2 dòng", self.the("MỘT\nHAI\nBA", phia)[1][0])

    def test_man_hinh_xuong_dong_va_dung_co_nay(self):
        t = (V6 / "the.tsx").read_text(encoding="utf-8")
        than = t[t.index("export const TheLat"):t.index("export const SoHai")]
        self.assertIn("coChu(c, 'truoc', ", than)
        self.assertIn("coChu(c, 'sau', ", than)
        self.assertIn("letterSpacing: -4, whiteSpace: 'pre', transformOrigin", than)


class CauHoiDienThoai(unittest.TestCase):
    def test_khung_chat_mo_theo_moc_som_hon(self):
        t = (V6 / "the_moi.tsx").read_text(encoding="utf-8")
        than = t[t.index("const DienThoai"):t.index("export const THE_MOI")]
        self.assertIn("mo = c.m.gui < c.m.link ? c.m.gui - 0.25 : c.m.link", than)
        self.assertIn("{s >= mo && <div", than)
        self.assertNotIn("{s >= c.m.link && <div", than)
        self.assertIn("t={c.m.gui}", than)


class DauChuHoa(unittest.TestCase):
    def mo(self, so, dv="USD", kieu="keo_rem", **them):
        c = dict(id="mo", kieu=kieu, tem="VÍ DỤ", de="Gửi hàng", so=so, donVi=dv, sau=["Vỡ mất", "100 USD?"], anh="a.jpg", **them)
        return K.khop_chu(c)[0]

    def test_so_va_chu_khong_dau_giu_nguyen(self):
        for k in ("keo_rem", "lat_mo", "dan_mo"):
            for so in ("1.000", "90%", "2 kênh"):
                self.assertFalse({"lenDong", "xuongSo", "tren", "duoi"} & set(self.mo(so, kieu=k)), (k, so))

    def test_dau_khong_cham_dong_tren(self):
        for k in ("keo_rem", "lat_mo", "dan_mo"):
            for so in ("VỠ HẾT", "MẺ ẤM", "ẨM Ổ", "BỊ TẮT", "Ế"):
                for dv in ("USD", "CỐC Ổ"):
                    co = self.mo(so, dv, k)
                    S = K._co_so(dict(kieu=k, so=so))
                    d = co.get("donVi", 100)
                    d = d[0] if isinstance(d, list) else d
                    chan = 556 + max(.8475 * S, d)
                    dinh = min(chan - K.dinh_chu(so) * S, chan - K.dinh_chu(dv) * d)
                    self.assertGreaterEqual(dinh, 554 - co.get("lenDong", 0) + 9, (k, so, dv))  # 554 = đáy nhãn "tem" lúc chưa dời
                    self.assertLess(co.get("lenDong", 0), 90)

    def test_mat_sau_rem(self):
        c = dict(id="mo", kieu="keo_rem", tem="VÍ DỤ", de="Gửi hàng", so="1.000", donVi="USD", sau=["MẺ Ổ", "VỠ HẾT"], anh="a.jpg")
        co = K.khop_chu(c)[0]
        self.assertLessEqual((K.dinh_chu("MẺ Ổ") - .3675) * co["tren"], 103)
        self.assertLessEqual((K.dinh_chu("VỠ HẾT") - .3675) * co["duoi"], 110)

    def test_man_hinh_dung_so_nay(self):
        rem, mk = (V6 / "the_moi.tsx").read_text(encoding="utf-8"), (V6 / "mo_ket.tsx").read_text(encoding="utf-8")
        for t in (rem, mk):
            self.assertIn("coChu(c, 'lenDong', 0)", t)
        for x in ("'xuongSo'", "'tren'", "'duoi'"):
            self.assertIn(x, mk)


class CuKhongCheChu(unittest.TestCase):
    MEP = 540 + 540 / .9  # mép phải màn hình trong toạ độ gốc của thẻ

    def tro(self, ten, sua=lambda C, c: None):
        return next(e for e in ghep(sua)[0]["tro"] if e["ten"] == ten)

    def so_hai(self, C, c, **them):
        c["boc"].update(kieu="so_hai", nhan="Bọc cách nào?", dau="swap", hai=[dict(hinh="box", mau="G", chu="Bọc riêng", dong="*Chắc* tay"), dict(hinh="warn", mau="A", chu="Để sát nhau", dong="*Dễ* mẻ")],
                        m=dict(hai="S6-0.1", dau="6:cứng", ten="5:riêng", nhan="6:chạm", dong="5:từng"))
        C["tro"] = [dict(ten="khen", luc="6:vào", **them) if t["ten"] == "gat_can" else t for t in C["tro"]]

    def test_khen_o_so_hai_dung_tren_dong_ten(self):
        e = self.tro("khen", self.so_hai)
        tip = K.doc_kho("dang")["dang"][e["dang"]]["tip"]
        self.assertGreater(e["x"], 862)  # mép phải biểu tượng ô thứ hai
        self.assertLess(e["y"] + tip[1] * e["H"], 730)  # chân cú ở trên dòng tên
        self.assertLess(e["x"] + 16 + .762 * e["H"], self.MEP)  # không bị cắt ở mép màn hình

    def test_keo_rem_cu_o_ngoai_day(self):
        e = self.tro("keo_rem")
        self.assertTrue(e["flip"])
        self.assertGreater(e["x"], 48 + 850)  # vùng chữ trên rèm rộng 850
        self.assertLess(e["x"] + .722 * e["H"], self.MEP)

    def test_tap_da_tu_dat_vi_tri_thi_giu(self):
        e = self.tro("khen", lambda C, c: self.so_hai(C, c, x=700, y=650))
        self.assertEqual((e["x"], e["y"], e["H"]), (700, 650, 340))
        e = self.tro("keo_rem", lambda C, c: C["tro"][0].update(x=946))
        self.assertEqual((e.get("flip"), e["H"]), (None, 380))


class GiongMotBan(unittest.TestCase):
    """khuôn v6 thiếu voiceTakes vẫn đọc 1 bản/câu; tập khuôn cũ giữ 3 bản"""
    class Dung(Exception):
        pass

    def luong(self, **them):
        ep = {"id": "x", "segments": [{"id": "s", "phrases": [{"text": A}]}], **them}
        kq = {}

        def bat(ten):
            def f(*a, **k):
                kq["luong"], kq["prof"] = ten, next(x for x in a if isinstance(x, dict) and "takes" in x)
                raise self.Dung
            return f
        with tempfile.TemporaryDirectory() as d, mock.patch.object(BA, "flow_phrase", bat("nhanh")), mock.patch.object(BA, "sentence_mode_phrase", bat("cu")), \
                mock.patch.object(BA, "set_music_bed"), mock.patch.object(BA, "make_silence"), mock.patch.object(BA.Voice, "synth"), \
                mock.patch.object(BA.nhac, "chuan_bi"), mock.patch.object(BA.nhac, "cat"):  # tập giả không khai nhạc
            f = Path(d) / "episode.json"
            f.write_text(json.dumps(ep), encoding="utf-8")
            with self.assertRaises(self.Dung):
                BA._build_audio_pack(f, Path(d) / "s", Path(d) / "p", Path(d) / "w")
        return kq["luong"], kq["prof"]["takes"], kq["prof"]["extra_takes_if_bad"]

    def test_v6_quen_khai(self):
        self.assertEqual(self.luong(khuon="v6"), ("nhanh", 1, 2))
        self.assertEqual(self.luong(khuon="v6"), self.luong(khuon="v6", voiceTakes=1, voiceRetakes=2))

    def test_khuon_cu_va_khai_rieng_giu_nguyen(self):
        self.assertEqual(self.luong(), ("cu", 3, 3))
        self.assertEqual(self.luong(khuon="v6", voiceTakes=1, voiceRetakes=4), ("nhanh", 1, 4))


class LogoYouTube(unittest.TestCase):
    def test_co_file_va_nguon(self):
        import re
        d = K.PUB / "logos"
        cr = json.loads((d / "credits.json").read_text(encoding="utf-8"))
        net = []
        for k in ("youtube", "youtube_dem"):
            self.assertEqual(cr[k]["file"], f"logos/{k}.svg")
            self.assertEqual(cr[k]["url"], "https://svgl.app/library/youtube.svg")
            net.append(re.findall(r"<path[^>]*>", (d / f"{k}.svg").read_text(encoding="utf-8")))
        self.assertEqual(net[0], net[1])  # bản có lề không vẽ lại logo


if __name__ == "__main__":
    unittest.main()
