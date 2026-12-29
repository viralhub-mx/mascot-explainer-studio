"""Cú Diễn (27/12/2026): cú né chữ của thẻ, máy quay trang web theo câu, nhãn né chữ của trang, màn hình cho từng bước. Dữ liệu tự bịa."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import asset_tap as AT  # noqa: E402
import diem_nhin as DN  # noqa: E402
import doan_phim as DP  # noqa: E402
import dong_chu  # noqa: E402
import khuon6 as K  # noqa: E402
import ne_chu as N  # noqa: E402
import noi_chinh_thuc as NCT  # noqa: E402
from test_luc import CO_NODE, canh, ghep, mau  # noqa: E402

try:
    CO_TRINH_DUYET = CO_NODE and bool(N._chrome())
except Exception:  # noqa: BLE001
    CO_TRINH_DUYET = False


def cap(text, start, dai=2.0):
    ws, t = text.split(), start
    w = [dict(w=x, start=round(t + i * dai / len(ws), 3), end=round(t + (i + 1) * dai / len(ws), 3)) for i, x in enumerate(ws)]
    return dict(text=text, start=start, end=start + dai, words=w, hl=[])


TRANG = [[.1, .02, .8, .05, 28, "Cách tưới cây trong nhà"], [.1, .10, .9, .13, 16, "Cây trong nhà cần ít nước hơn cây ngoài vườn."],
         [.1, .30, .7, .33, 16, "1. Mở nắp bình tưới."], [.1, .40, .8, .43, 16, "2. Đổ nước sạch tới vạch đỏ."], [.1, .44, .5, .47, 16, "Không đổ quá vạch."],
         [.1, .80, .8, .83, 16, "3. Vặn chặt vòi phun."]]


class KhopDong(unittest.TestCase):
    def test_khoanh_dung_dong_cau_dang_noi(self):
        h = DN.hang_chu(TRANG)
        self.assertEqual(DN.khop("rồi bạn đổ nước sạch vào bình", h)[:2], (3, 3))
        self.assertEqual(DN.khop("Xong thì vặn chặt vòi lại.", h)[:2], (5, 5))

    def test_khong_khop_thi_khong_khoanh_bua(self):
        h = DN.hang_chu(TRANG)
        self.assertIsNone(DN.khop("Con mèo nằm ngủ trên ghế.", h))
        self.assertIsNone(DN.khop("và bạn thì cũng vậy", h))

    def test_cum_co_khap_trang_khong_chi_ra_dong_nao(self):
        ds = [[.1, .1 * i, .9, .1 * i + .03, 16, f"Bình tưới loại {i}"] for i in range(1, 7)]
        self.assertIsNone(DN.khop("cái bình tưới này", DN.hang_chu(ds)))

    def test_doi_cho_khi_cau_doi_y(self):
        ds = DN.theo_cau(TRANG, [cap("Bạn mở nắp bình", 1), cap("rồi đổ nước sạch", 3), cap("con mèo đi qua", 5), cap("và vặn chặt vòi", 7)], None)
        self.assertEqual([round(x["hop"][1], 2) for x in ds], [.30, .40, .80])
        self.assertTrue(all(c - .1 <= x["t"] <= c + DN.SO["muon_nhat"] for x, c in zip(ds, (1, 3, 7))))

    def test_nguoi_viet_tu_chi_dong_va_doan_da_khai(self):
        ds = DN.theo_cau(TRANG, [cap("con mèo đi qua", 1)], None, [dict(t=1.4, chu="Không đổ quá vạch")])
        self.assertEqual((ds[0]["t"], ds[0]["hop"][1]), (1.4, .44))
        ds = DN.theo_cau(TRANG, [cap("con mèo đi qua", 1)], [.1, .39, .7, .05])
        self.assertAlmostEqual(ds[0]["hop"][1], .40)

    def test_tieu_de_xuong_dong_khoanh_ca(self):
        ds = [[.1, .02, .8, .05, 28, "Cách pha trà"], [.1, .055, .5, .085, 28, "hoa nhài"], *[[.1, .1 * i, .9, .1 * i + .03, 16, f"dòng {i} nói chuyện khác"] for i in range(2, 7)]]
        self.assertEqual(DN.khop("đây là cách pha trà", DN.hang_chu(ds))[:2], (0, 1))


class TrangTheoCau(unittest.TestCase):
    """ảnh trang cao: máy quay đi tới, khoanh trong khung, mép không cắt chữ, nhãn né chữ"""

    def setUp(self):
        from PIL import Image
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pub = Path(t.name)
        for m in (K, dong_chu):
            if hasattr(m, "PUB"):
                p = mock.patch.object(m, "PUB", self.pub)
                p.start()
                self.addCleanup(p.stop)
        f = self.pub / "trang.png"
        Image.new("RGB", (1170, 2280), "white").save(f)
        dong_chu.ghi(f, dict(dong=TRANG), 390)
        self.c = dict(id="t", kieu="anh_lon", anh="trang.png", man_hinh=True, chu="Tưới\ncây", cho="tren_trai", t=1.0, het=9.5, m=dict(chu=1.2), lon=dict(ben="phai"), cau=[1, 2, 3])
        self.caps = [cap("Bạn mở nắp bình", 1), cap("rồi đổ nước sạch", 3), cap("và vặn chặt vòi", 7, 2.4)]

    def lam(self):
        K.canh_trang_theo_cau(self.c, self.caps)
        return self.c

    def test_tron_be_ngang_va_dong_khoanh_nam_trong_khung(self):
        c = self.lam()
        fh = K.TK["day_hinh"] - K.TK["man_hinh_tu"]
        for _, k, ox, _ in c["cam"]:
            self.assertAlmostEqual(k * c["iw"], 1080, delta=1)
            self.assertAlmostEqual(ox, 0, delta=1)
        self.assertEqual(len(c["nhinTrang"]), 3)
        for t, _, y, _, h, _ in c["nhinTrang"]:
            _, k, _, oy = [q for q in c["cam"] if q[0] <= t + c["di"]][-1]
            self.assertGreaterEqual(y * k + oy, 0)
            self.assertLessEqual((y + h) * k + oy, fh - c["dai"])

    def test_khong_dung_yen_lau(self):
        c = self.lam()
        moc = sorted([c["t"], c["het"], *(q[0] for q in c["cam"]), *(q[0] for q in c["nhinTrang"])])
        self.assertLessEqual(max(b - a for a, b in zip(moc, moc[1:])), DN.SO["yen_giay"] + .75)

    def test_mep_khung_khong_cat_ngang_chu(self):
        c, d = self.lam(), dong_chu.doc(self.pub / "trang.png")
        hs, fh = dong_chu.hang(d, c["ih"]), K.TK["day_hinh"] - K.TK["man_hinh_tu"]
        for _, k, _, oy in c["cam"]:
            for y in (-oy / k, (fh - c["dai"] - oy) / k):
                self.assertFalse(any(a + 1 < y < b - 1 for a, b in hs), (oy, y))

    def test_nhan_doi_goc_hoac_bo(self):
        c = self.lam()
        K.nhan_ne_trang(c)
        self.assertTrue(c.get("boNhan") or not any(K.nhan_de_trang({**c, "cam": [q]}) for q in c["cam"]))
        day = [[.02, i / 40, .98, i / 40 + .015, 16, f"dòng {i}"] for i in range(40)]  # trang kín chữ: không còn chỗ
        dong_chu.ghi(self.pub / "trang.png", dict(dong=day), 390)
        c = {**self.c, "cho": "tren_trai", "chu": "Nhãn to"}
        c.pop("boNhan", None)
        K.nhan_ne_trang(c)
        self.assertTrue(c["boNhan"])
        self.assertFalse(K.nhan_de_trang(c))

    def test_anh_cu_khong_kem_chu_thi_cach_cu(self):
        dong_chu.ghi(self.pub / "trang.png", dict(dong=[x[:5] for x in TRANG]), 390)
        with mock.patch.object(K, "canh_trang") as cu:
            self.lam()
        cu.assert_called_once()


class DoanQuay(unittest.TestCase):
    def nhin(self, d, **p):
        o = dict(src="x.mp4", tu=10.0, n=120, khung="trinh_duyet", long=[0, 0, 1000, 750], ghi="Nguồn: trang tưới cây", phong=dict(x=.5, y=.5, to=1.12, luc=11))
        with mock.patch.object(DP, "_phieu", return_value=dict(dong=TRANG, **p)):
            DP.nhin_theo_cau(o, [cap("đổ nước sạch", 10, 5)], d, 15.0)
        return o

    def test_quay_trang_thi_khong_phong_ma_khoanh_sau_khi_cuon_xong(self):
        o = self.nhin(dict(quay=dict(url="https://a.b"), dai=2))
        self.assertNotIn("phong", o)
        self.assertGreaterEqual(o["nhin"][0][0], 10 + 2 * DP.CUON_XONG)
        self.assertAlmostEqual(o["nhin"][0][2], .40)
        self.assertGreater(len(o["nhin"]), 1)  # đứng lâu thì khoanh lại

    def test_phim_nguoi_dua_thi_nhu_cu(self):
        self.assertIn("phong", self.nhin(dict(file="a.mp4", dai=4)))


@unittest.skipUnless(CO_TRINH_DUYET, "cần node_modules và trình duyệt")
class CuNeChu(unittest.TestCase):
    def do_lai(self, k6):
        """đo lại trên dữ liệu đã ghép: dòng chữ bị che nhiều nhất lúc cú đứng trên thẻ"""
        viec = [dict(khung=[f for f, d in N.khung_cua(e) if d], tro=i, thu=[{}]) for i, e in enumerate(k6["tro"])]
        return [max(N.che(k6, o, N.hop_chu(c))[0] for o, c in zip(r["cu"][0], r["chu"])) for r in N.do(k6, viec)]

    def test_moi_bo_cuc_cu_deu_ne_chu(self):
        ep, C = mau("mau_v6_chup_anh")
        cu, _ = ghep(ep, C)
        for bc in ("goc", "lon"):
            k6, mix = ghep(ep, {**C, "bo_cuc": bc, "ne_chu": 2 if bc == "lon" else True})
            self.assertEqual([x for x in K.soat(k6, mix) if "đè lên chữ" in x], [])
            self.assertLessEqual(max(self.do_lai(k6)), N.SO["che_toi_da"])
        self.assertEqual([e["ten"] for e in cu["tro"]], [e["ten"] for e in k6["tro"]])  # không bỏ trò nào
        self.assertEqual([e["luc"] for e in cu["tro"]], [e["luc"] for e in k6["tro"]])

    def test_cu_bi_dat_de_chu_thi_tu_doi(self):
        ep, C = mau("mau_v6_chup_anh")
        xau, _ = ghep(ep, copy.deepcopy(C))
        i = next(i for i, x in enumerate(xau["tro"]) if x["ten"] == "bam_may")
        self.assertGreater(self.do_lai(xau)[i], .2)  # bài mẫu vốn để cú che một con số
        tot, _ = ghep(ep, {**C, "ne_chu": True})
        self.assertLessEqual(self.do_lai(tot)[i], N.SO["che_toi_da"])

    def test_bieu_tuong_nam_sau_lung_cu_van_do_duoc(self):
        """đo khi cú đang vẽ ở chỗ cũ: chữ, biểu tượng nó che vẫn phải có trong danh sách, không thì máy chọn đúng chỗ đang che"""
        ep, C = mau("mau_v6_chup_anh")
        k6, _ = ghep(ep, copy.deepcopy(C))
        viec = [dict(khung=[f for f, d in N.khung_cua(e) if d], tro=i, thu=[{}]) for i, e in enumerate(k6["tro"])]
        dem = lambda kq: sum(len(x) for r in kq for k in ("chu", "bieu") for x in r[k])  # noqa: E731
        self.assertGreater(dem(N.do(k6, viec, True)), dem(N.do(k6, viec)))

    def test_het_cho_thi_chan(self):
        ep, C = mau("mau_v6_chup_anh")
        with mock.patch.object(N, "_cham", return_value=(.4, "Giá trọn bộ")):
            k6, mix = ghep(ep, {**C, "ne_chu": True})
        loi = [x for x in K.soat(k6, mix) if "Giá trọn bộ" in x]
        self.assertEqual(len(loi), len(k6["tro"]))
        self.assertFalse(any(x.startswith("(nhắc)") for x in loi))

    def test_khong_khai_thi_y_nhu_cu(self):
        ep, C = mau("mau_v6_chup_anh")
        with mock.patch.object(N, "do", side_effect=AssertionError("tập cũ không được đo lại")):
            k6, _ = ghep(ep, C)
        self.assertNotIn("neChu", k6)

    def test_hop_chu_that(self):
        ep, C = mau()
        k6, _ = ghep(ep, C)
        c = canh(C, "mua")
        k = next(x for x in k6["canh"] if x["id"] == "mua")
        r = N.do(k6, [dict(khung=[round((k["het"] - .3) * 30)])])[0]
        chu = " ".join(x[4] for x in r["chu"][0])
        self.assertIn(c["so"], chu)
        for x0, y0, x1, y1, _ in r["chu"][0]:
            self.assertTrue(0 <= x0 < x1 <= 1080 and 0 <= y0 < y1 <= 1920)


class HinhTungBuoc(unittest.TestCase):
    LOI = ["Shop của bạn chạy bằng Gmail.", "Bạn mở tài khoản Google,", "vào mục bảo mật,", "rồi bấm nút xanh.", "Thế là xong."]

    def bai(self, **kieu):
        ep = dict(id="t", khuon="v6", segments=[dict(id="s", phrases=[dict(text=t) for t in self.LOI])])
        C = dict(ne_chu=True, anh={"a.jpg": dict(loai="man_hinh", web=dict(page="https://a.b", license="x")), "k.jpg": dict(vat="cup")},
                 canh=[dict(id="mo", kieu="dan_mo", cau=1, anh="k.jpg"), dict(id="lam", kieu="anh_lon", cau=[2, 3, 4], anh="a.jpg"), dict(id="ket", kieu="ghim_nhom", cau=5)])
        C["canh"][1].update(kieu)
        return ep, C

    def test_cau_chi_buoc(self):
        self.assertEqual(NCT.cau_buoc(self.LOI), [2, 3, 4])
        self.assertEqual(NCT.cau_buoc(["Bạn mở cửa hàng,", "vào mục bảo mật,", "bấm nút."]), [])  # không nhắc nơi nào có thật
        self.assertEqual(NCT.cau_buoc(["Gmail tiện lắm.", "Ai cũng chọn món rẻ."]), [])

    def test_du_man_hinh_thi_qua_anh_kho_thi_bao(self):
        self.assertEqual(AT.loi_hinh_buoc(*self.bai()), [])
        loi = AT.loi_hinh_buoc(*self.bai(kieu="anh_the", anh="k.jpg"))
        self.assertEqual(sum("chỉ một bước" in x for x in loi), 3)
        self.assertEqual(AT.loi_hinh_buoc(*self.bai(kieu="anh_the", anh="k.jpg", khong_co_man_hinh="bước nằm sau đăng nhập")), [])
        self.assertEqual(AT.loi_hinh_buoc(*self.bai(kieu="doan_phim", anh=None, doan="x")), [])

    def test_quang_dai_khong_hinh_that(self):
        ep, C = self.bai()
        ep["segments"][0]["phrases"] += [dict(text="Câu này dài vừa phải để người nghe kịp hiểu chuyện.") for _ in range(8)]
        C["canh"][2]["cau"] = list(range(5, 14))
        self.assertTrue(any("không có hình thật nào" in x for x in AT.loi_hinh_buoc(ep, C)))

    def test_tap_cu_khong_bi_bat(self):
        ep, C = self.bai(kieu="anh_the", anh="k.jpg")
        C.pop("ne_chu")
        self.assertEqual(AT.loi_hinh_buoc(ep, C) + K.loi_trang_trong_the(C), [])

    def test_trang_web_khong_nam_trong_the_khac(self):
        self.assertEqual(K.loi_trang_trong_the(self.bai()[1]), [])
        self.assertEqual(len(K.loi_trang_trong_the(self.bai(kieu="the_lat")[1])), 1)


class KhaiCho(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        p = mock.patch.object(K.vh_paths, "out_root", return_value=self.d / "outputs")
        p.start()
        self.addCleanup(p.stop)
        self.f = self.d / "episode.json"
        self.f.write_text(json.dumps(dict(id="t", khuon="v6", segments=[])))
        (self.d / "canh.json").write_text(json.dumps(dict(canh=[])))

    def co(self):
        return json.loads((self.d / "canh.json").read_text()).get("ne_chu")

    def test_tap_moi_tu_co(self):
        self.assertTrue(K.dat_ne_chu(self.f))
        self.assertTrue(self.co())

    def test_tap_da_khoa_de_nguyen_lo_bo_thi_tra_lai(self):
        (self.d / "asset.lock.json").write_text("{}")
        self.assertFalse(K.dat_ne_chu(self.f))
        self.assertIsNone(self.co())
        self.assertTrue(K.dat_ne_chu(self.f, True))
        self.assertTrue(self.co())


if __name__ == "__main__":
    unittest.main()
