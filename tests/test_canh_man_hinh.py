"""Cảnh màn hình và đời 2 của khuôn cu_ga, cu_ke (docs/KHUON_CU_GA.md mục 3b): khung đầu, ảnh lớn, chat, lệnh, hai cột, công cụ, bình luận ghim.
Chạy: .venv/bin/python -m unittest tests.test_canh_man_hinh      (không mạng, không render)"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import asset_tap  # noqa: E402
import canh_man_hinh as MH  # noqa: E402
import khuon6  # noqa: E402
import khuon_cu_ga as CG  # noqa: E402
import make_episode as ME  # noqa: E402

MAU = ("mau_cu_ke_anh_mien_phi", "mau_cu_ke_quay_banh", "mau_cu_ga_gio_qua")
A = "vi_du/gio_tao.webp"
# băm của bản dựng (props + tiếng) chụp trước khi có đời 2: tập đã làm phải dựng lại y như cũ
DOI_1 = {"mau_cu_ga_gio_qua": "a5fbcf3450caab2d37efbd1bd93069b22827f5f0583b1498a1e1bc8894c1b90a", "mau_cu_ke_quay_banh": "95163b414891104caa52362d480d3877ffff0d8fa41a3f21590fc43a95bb6517"}


def doc(f):
    return json.loads(Path(f).read_text(encoding="utf-8"))


def mau(m):
    return doc(ROOT / "examples" / m / "episode.json"), doc(ROOT / "examples" / m / "canh.json")


def ghep(ep, C):
    return khuon6.ghep(ep, C, khuon6._caps_gia(ep, C))


def nang(ep, C):
    return [x for x in khuon6.soat(*ghep(ep, C)) if not x.startswith(("(nhắc)", "video "))]


def tap(canh, khuon="cu_ke", mo=None, moi=None):
    """bài bịa: mở màn + một cảnh thử (câu 1–2) + cảnh mời (câu 3)"""
    cau = ["Đây là câu thứ nhất nói về một tấm ảnh.", "Câu thứ hai chỉ vào đúng chỗ đang nói.", "Vào nhóm ở bình luận nhé bạn ơi."]
    ep = dict(schema=2, id="thu", khuon=khuon, channelName="KÊNH THỬ", validNumbers=[], segments=[dict(id="s", phrases=[dict(text=t) for t in cau + (["Đúng là gà, có thế cũng không biết!"] if khuon == "cu_ga" else [])])])
    C = dict(doi=2, anh={A: {"loai": "man_hinh"}}, canh=[mo or dict(id="mo", kieu="bua_mo", chu_de="Ảnh này dùng được?", roi={"tien": 3}), dict(id="a", cau=[1, 2], **canh), dict(id="moi", kieu="moi_nhom", cau=3, **(moi or {}))])
    return ep, C


def cu_hop(k6, c):
    return [h for h in CG._hop_nhan_vat(k6, c) if h[4].startswith("cu:")]


class Doi1(unittest.TestCase):
    def test_tap_cu_dung_y_nhu_cu(self):
        for m, bam in DOI_1.items():
            ep, C = (doc(ROOT / "tests" / "mau_doi_1" / f"{m}.{f}.json") for f in ("episode", "canh"))
            if CG.thieu_tieng():  # tiếng động ngoài git: máy mới chưa nạp thì máy dùng tiếng thay, vân tay khác là đúng
                self.skipTest("thiếu tiếng động ngoài git")
            s = json.dumps(ghep(ep, C), ensure_ascii=False, sort_keys=True)
            self.assertEqual(hashlib.sha256(s.encode()).hexdigest(), bam, m)
            self.assertNotIn("doi", ghep(ep, C)[0])

    def test_thu_moi_can_doi_2(self):
        ep, C = tap(dict(kieu="anh_lon", anh=A))
        C.pop("doi")
        with self.assertRaisesRegex(khuon6.LoiCanh, "doi"):
            ghep(ep, C)
        with self.assertRaises(khuon6.LoiCanh):
            ghep(ep, {**C, "doi": 3})

    def test_tap_moi_phai_khai_doi_2(self):
        self.assertTrue(MH.loi_doi({}))
        self.assertEqual((MH.loi_doi({"doi": 2}), MH.loi_doi({}, da_dung=True)), ([], []))


class KhungDau(unittest.TestCase):
    CANH = dict(kieu="anh_lon", anh=A)

    def bat(self, mo, chu):
        with self.assertRaisesRegex(khuon6.LoiCanh, chu):
            ghep(*tap(self.CANH, mo=dict(id="mo", kieu="bua_mo", **mo)))

    def test_phai_noi_video_ve_gi(self):
        self.bat({"roi": {"tien": 3}}, "khung đầu")
        self.bat({"chu_de": "Ảnh đẹp", "roi": {"tien": 3}}, "3–5 tiếng")
        self.bat({"chu_de": "Một câu quá dài cho bảng", "roi": {"tien": 3}}, "3–5 tiếng")
        self.bat({"chu_de": "Ảnh này dùng được?", "roi": {"bang": "99 đơn"}}, "bảng thứ hai")
        self.bat({"vat": {"do": "khay_banh"}, "roi": {"tien": 3}}, "bỏ \"roi\"")

    def test_chu_vat_co_tu_khung_0(self):
        for m in MAU:
            k6, mix = ghep(*mau(m))
            mo = k6["canh"][0]
            self.assertTrue(mo["chuDe"] and mo["vat"], m)
            self.assertEqual(sum(c["n"] == "GÕ BÚA" for c in mix["cues"]), 1)
            self.assertLessEqual(k6["caps"][0]["start"], khuon6.BD["cau_1_toi_da"])
            self.assertGreaterEqual(mo["chuDe"]["y"], 269)  # dưới vùng Facebook che
            self.assertLessEqual(mo["chuDe"]["w"], 960)
            self.assertIn(" ".join(mo["chuDe"]["dong"]), CG.chu_canh(mo))  # chữ trên bảng cũng bị soát số, soát chữ


class KieuCanh(unittest.TestCase):
    def test_anh_lon_du_35_phan_tram(self):
        for kieu in ("anh_lon", "trang_web"):
            for vd in (False, True):
                k6, _ = ghep(*tap(dict(kieu=kieu, anh=A, viDu=vd, **({"dia_chi": "vidu.example"} if kieu == "trang_web" else {}))))
                l = next(x for x in k6["canh"][1]["lop"] if x["k"] == "khung")
                self.assertGreaterEqual(l["phan"], MH.ANH_LON)
                self.assertLess(l["y"] + l["h"], 1400)  # không đụng phụ đề

    def test_trang_web_phai_la_anh_man_hinh(self):
        ep, C = tap(dict(kieu="trang_web", anh=A, dia_chi="vidu.example"))
        C["anh"] = {A: {"vat": "web page"}}
        with self.assertRaisesRegex(khuon6.LoiCanh, "man_hinh"):
            ghep(ep, C)

    def test_anh_nho_qua_thi_bao(self):
        with self.assertRaises(khuon6.LoiCanh):
            ghep(*tap(dict(kieu="anh_lon", anh=A, cao=500)))

    def test_may_quay_khong_ho_vien(self):
        k6, _ = ghep(*tap(dict(kieu="anh_lon", anh=A, phong=[["1:nhất", 0, 0, .2, .2], ["2:đúng", .8, .1, .2, .2]])))
        l = next(x for x in k6["canh"][1]["lop"] if x["k"] == "khung")
        self.assertEqual(len(l["cam"]), 3)
        for _, k, x, y in l["cam"]:
            self.assertLessEqual(k, MH.PHONG_MAX)
            self.assertTrue(x <= 0.2 and y <= 0.2 and x + l["iw"] * k >= l["w"] - 20.2 and y + l["ih"] * k >= l["h"] - 20.2)

    def test_cu_che_cho_dang_doc_thi_bao(self):
        ep, C = tap(dict(kieu="anh_lon", anh=A, phong=[["1:nhất", 0, 0, 1, 1]]))
        C["anh"] = {A: {"vat": "giỏ táo"}}
        self.assertTrue(any("che chỗ đang phóng" in x for x in nang(ep, C)))
        C["canh"][1]["phong"] = [["1:nhất", .3, .1, .4, .3]]
        self.assertEqual(nang(ep, C), [])

    def test_cu_khong_dung_len_chu_trang_web(self):
        """ảnh trang web có chữ để đọc: cú mặc định chỉ chạm mép dưới khung; người viết tự kéo cú cao lên thì bị chặn"""
        for kieu in ("anh_lon", "trang_web"):
            dia = {"dia_chi": "vidu.example"} if kieu == "trang_web" else {}
            ep, C = tap(dict(kieu=kieu, anh=A, **dia))
            self.assertEqual(nang(ep, C), [], kieu)
            k6, _ = ghep(ep, C)
            c = k6["canh"][1]
            day = next(l["trang"][3] for l in c["lop"] if l.get("trang"))
            self.assertGreater(cu_hop(k6, c)[0][1], day - MH.DE_TRANG)
            C["canh"][1]["cuCao"] = 470
            self.assertTrue(any("đè lên chữ của trang" in x for x in nang(ep, C)), kieu)

    def test_trang_web_dat_tu_do(self):
        """trang web đặt trong "lop": cú và nhãn đè đúng chỗ có chữ thì chặn, đè chỗ trống thì thôi"""
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as d:
            im = Image.new("RGB", (900, 900), "white")
            for y in range(400, 860, 40):
                ImageDraw.Draw(im).rectangle([60, y, 840, y + 16], fill="black")
            f = Path(d) / "trang.png"
            im.save(f)
            anh = {"anh": str(f), "x": 540, "y": 740, "rong": 900, "cao": 900}

            def loi(*lop, loai="man_hinh"):
                ep, C = tap(dict(kieu="dien", lop=[anh, *lop]))
                C["anh"] = {str(f): {"loai": loai}}
                return [x for x in nang(ep, C) if "trang web" in x]
            self.assertTrue(any("nhãn «Bấm đây»" in x for x in loi({"the": "Bấm đây", "x": 540, "y": 800}, {"cu": "nhin", "x": 250, "cao": 200})))
            self.assertEqual(loi({"the": "Bấm đây", "x": 540, "y": 400}, {"cu": "nhin", "x": 250, "cao": 200}), [])
            self.assertTrue(any("cú (dáng nhin)" in x for x in loi({"cu": "nhin", "x": 300, "cao": 500})))
            self.assertEqual(loi({"cu": "nhin", "x": 300, "cao": 500}, loai="vat"), [])

    def test_cu_dien_nhan_khong_de_chu_trang(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as d:
            im = Image.new("RGB", (1440, 960), "white")
            for y in range(40, 480, 60):
                ImageDraw.Draw(im).rectangle([60, y, 1380, y + 26], fill="black")
            im.save(Path(d) / "t.png")
            c = dict(anh=str(Path(d) / "t.png"), man_hinh=True, chu="Bấm đây", cho="tren_trai", nguon="Trang thử")
            self.assertTrue(khuon6.nhan_de_trang(c))
            self.assertFalse(khuon6.nhan_de_trang({**c, "cho": "duoi_phai"}))
            self.assertFalse(khuon6.nhan_de_trang({**c, "man_hinh": False}))

    def test_nhan_nguon_co_dai_rieng_o_moi_khung(self):
        """nhãn nguồn của đoạn phim nằm trên dải đặc, cả khung trình duyệt lẫn điện thoại, vẽ trước nhãn"""
        t = (ROOT / "remotion-app/src/doan_phim/DoanPhim.tsx").read_text(encoding="utf-8")
        dai = t.index("{p.ghi && <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0")
        self.assertLess(dai, t.index("{p.ghi}</div>"))

    def test_phu_de_toi_da_hai_dong(self):
        """ba dòng thì chạm chân cú: thu chữ hoặc cho ngắt giữa cụm từ khoá, không dời phụ đề; hai dòng sẵn thì để nguyên"""
        self.assertEqual(CG.phu_de({"text": "Câu ngắn thôi nhé.", "hl": []}, []), {})
        cap = {"text": "Chiều nay ta đem hết chỗ bánh vừa nướng, ra bày ở đầu ngõ.", "hl": ["hết chỗ bánh vừa nướng,"]}
        self.assertEqual(khuon6.dong_phu_de(cap, [], 50, 968), 3)
        kq = CG.phu_de(cap, [])
        self.assertTrue(44 <= kq["co"] <= 50 and not kq.get("dai"), kq)
        self.assertLessEqual(khuon6.dong_phu_de({**cap, "hl": [] if kq.get("tachHl") else cap["hl"]}, [], kq["co"], 968), 2)

    def test_cac_kieu_con_lai_sach(self):
        for c in (dict(kieu="chat", ten="Khách", tin=[["kia", "Còn hàng không shop?", "1:nhất"], ["ban", "Còn bạn nhé", "2:thứ"], ["ban", {"tep": "bao-gia.pdf"}, "2:đúng"]]),
                  dict(kieu="lenh", dong=[["$ ls", "1:câu"], ["anh.jpg", "2:chỉ"]]),
                  dict(kieu="hai_cot", trai=dict(ten="Nên", mau="xanh_la", dong=[["Ghi tên", "1:nhất"]]), phai=dict(ten="Đừng", mau="do", dong=[["Lấy bừa", "2:chỉ"]]), chon=["trai", "2:đúng"]),
                  dict(kieu="cong_cu", ds=[dict(ten="Giỏ táo", anh=A), dict(ten="Bánh mì", anh="vi_du/banh_mi.webp", luc="S2")])):
            for khuon in ("cu_ke", "cu_ga"):
                self.assertEqual(nang(*tap(c, khuon)), [], (khuon, c["kieu"]))
                k6, _ = ghep(*tap(c, khuon))
                self.assertTrue(CG.chu_canh(k6["canh"][1]), c["kieu"])

    def test_so_trong_canh_moi_van_bi_soat(self):
        ep, C = tap(dict(kieu="chat", ten="Khách", tin=[["kia", "Giá 77 đô hả?", "1:nhất"]]))
        self.assertTrue(any("77" in x for x in khuon6.so_la(ep, ghep(ep, C)[0])))

    def test_khai_sai_thi_bao(self):
        for c in (dict(kieu="chat", tin=[["ai_do", "x", None]]), dict(kieu="lenh", dong=[]), dict(kieu="lenh", dong=[["x" * 60, None]]), dict(kieu="cong_cu", ds=[dict(ten="Một", anh=A)]),
                  dict(kieu="anh_lon", anh=A, phong=[["1:nhất", .8, .8, .5, .5]]), dict(kieu="anh_lon", anh=A, ben="giua"), dict(kieu="chat", mau="do", tin=[["kia", "x", None]])):
            with self.assertRaises(khuon6.LoiCanh, msg=str(c)):
                ghep(*tap(c))

    def test_ga_dung_canh_khung(self):
        k6, _ = ghep(*tap(dict(kieu="anh_lon", anh=A, ga="vui"), "cu_ga"))
        self.assertTrue(any(n == "ga:vui" for n in k6["hinh"]))
        with self.assertRaises(khuon6.LoiCanh):
            ghep(*tap(dict(kieu="anh_lon", anh=A, ga="vui")))


class CanhMoi(unittest.TestCase):
    CANH = dict(kieu="anh_lon", anh=A)

    def ghim(self, kenh=None, khuon="cu_ke", **moi):
        with mock.patch.object(MH.KE, "nhom", return_value={"ten": "", "link": "", **(kenh or {})}):
            ep, C = tap(self.CANH, khuon, moi=moi)
            k6, _ = ghep(ep, C)
            c = next(x for x in k6["canh"] if x["kieu"] == "moi_nhom")
            loi = [x for x in khuon6.soat(k6, _) if "cảnh moi" in x]
            return next(x for x in c["lop"] if x["k"] == "ghim"), k6, c, loi

    def test_chua_co_link_thi_khong_bia(self):
        g, *_ = self.ghim()
        self.assertEqual((g["link"], g["nhom"]), ("", ["Nhóm của kênh"]))
        self.assertFalse(any("http" in x or "facebook" in x.lower() for x in g["chus"]))

    def test_lay_o_cau_hinh_hoac_tap(self):
        g, *_ = self.ghim({"ten": "Nhóm thử", "link": "vidu.example/a"})
        self.assertEqual((g["link"], g["nhom"]), ("vidu.example/a", ["Nhóm thử"]))
        g, *_ = self.ghim({"ten": "Nhóm thử", "link": "vidu.example/a"}, nhom="Nhóm riêng", link="vidu.example/b")
        self.assertEqual((g["link"], g["nhom"]), ("vidu.example/b", ["Nhóm riêng"]))

    def test_ngon_tay_cham_nut_va_khong_che_chu(self):
        for khuon in ("cu_ke", "cu_ga"):
            for dang in MH.TRO_TAY:
                for ben in ("trai", "phai"):
                    g, k6, c, loi = self.ghim({"ten": "Nhóm bán hàng tử tế", "link": "vidu.example/nhom"}, khuon, cu=dang, ben=ben)
                    self.assertEqual(loi, [], (khuon, dang, ben))
                    h, (nx, ny, nw, nh) = cu_hop(k6, c)[0], g["nut"]
                    gan = nx - h[2] if ben == "trai" else h[0] - (nx + nw)
                    self.assertTrue(-20 < gan < 45, (khuon, dang, ben, gan))  # đầu ngón tay sát mép nút

    def test_dang_khong_chi_tay_thi_bao(self):
        with self.assertRaises(khuon6.LoiCanh):
            self.ghim(cu="celebrate")


class ViDu(unittest.TestCase):
    def test_sach(self):
        for m in MAU:
            ep, C = mau(m)
            k6, _ = ghep(ep, C)
            self.assertEqual((nang(ep, C), khuon6.so_la(ep, k6), k6["doi"]), ([], [], 2), m)

    def test_it_nhat_bon_anh_that_co_giay_phep(self):
        for m in ("mau_cu_ke_anh_mien_phi", "mau_cu_ga_gio_qua"):
            ep, C = mau(m)
            k6, mix = ghep(ep, C)
            dung = {a for c in asset_tap.lap(ep, C)["cau"] for a in c["anh"]}
            cr = {x["src"]: x for x in doc(ROOT / "examples" / m / "credits.json")["images"]}
            that = [a for a in dung if cr.get(a, {}).get("kind") in ("photo", "ui")]
            self.assertGreaterEqual(len(that), 4, m)
            for a in dung:
                self.assertTrue(cr[a]["license"] and cr[a]["page_url"].startswith("https://") and cr[a]["author"], a)
                self.assertTrue((ROOT / "remotion-app" / "public" / a).is_file(), a)
                self.assertIn(a, C["anh"])
            self.assertFalse(khuon6.anh_ngan(khuon6.ban_do(ep, k6, mix))[0], m)

    def test_moi_kieu_co_vi_du(self):
        dung = {c.get("kieu") for m in MAU for c in mau(m)[1]["canh"]}
        self.assertEqual(set(MH.KIEU_MOI) - dung, set())


class NguoiViet(unittest.TestCase):
    def test_bang_kieu_co_canh_moi(self):
        for khuon in ("cu_ga", "cu_ke"):
            t = CG.bang_kieu(khuon)
            for k in (*MH.KIEU_MOI, "chu_de", "config/kenh.json"):
                self.assertIn(k, t, khuon)

    def test_de_viet_nhac_doi_2(self):
        for t in (ME.WRITER_HEAD_CU_GA, ME.WRITER_HEAD_CU_KE, ME.SCRIPT_TASK_CU_GA, ME.SCRIPT_TASK_CU_KE):
            self.assertIn('"doi": 2', t)
        self.assertIn("mau_cu_ke_anh_mien_phi", ME.WRITER_HEAD_CU_KE)

    def test_validate_bat_buoc_doi_2(self):
        ep, _ = mau("mau_cu_ke_quay_banh")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ep["id"]
            p.mkdir()
            (p / "episode.json").write_text(json.dumps(ep), encoding="utf-8")
            (p / "canh.json").write_text(json.dumps(doc(ROOT / "tests/mau_doi_1/mau_cu_ke_quay_banh.canh.json")), encoding="utf-8")
            self.assertTrue(any('"doi": 2' in x for x in ME.validate_v6(p / "episode.json")))
            (p / "asset.lock.json").write_text("{}", encoding="utf-8")
            self.assertFalse(any('"doi": 2' in x for x in ME.validate_v6(p / "episode.json")))


if __name__ == "__main__":
    unittest.main()
