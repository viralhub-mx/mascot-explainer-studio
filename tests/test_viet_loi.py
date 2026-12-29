"""Bỏ luật cứng khi viết lời (Sếp chốt 26/12/2026): đề viết ngắn, câu dài ngắn tuỳ ý, máy tự chia câu dài cho phụ đề và nhịp hình.
Không mạng, không gọi model, không render. Câu ở đây tự đặt. Luồng viết, soát, nạp lời viết sẵn: test_7_cho_2412.LuongLoi."""
import copy
import json
import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import build_audio as BA  # noqa: E402
import chia_cau as CC  # noqa: E402
import doi_chieu as DC  # noqa: E402
import khuon6 as K  # noqa: E402
import kiem_nguon as KN  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import viet_loi as VL  # noqa: E402

DAI = ("Bạn gói bình gốm bằng ba lớp giấy rồi chèn kín bốn góc thùng, lắc thử mà không nghe tiếng gì thì kiện hàng đi đường xa cũng khó vỡ, "
       "còn nghe lọc xọc thì mở ra chèn thêm.")                                                                     # 36 từ
LIEN = "Mình thấy nhiều người bán cứ để nguyên chậu cây to đùng trong cái hộp rộng thênh thang rồi gửi đi cả nghìn cây số mà không chèn thêm tờ giấy nào"  # không dấu phẩy
MAU = {"v6": "mau_v6_dong_goi", "cu_ga": "mau_cu_ga_gio_qua", "cu_ke": "mau_cu_ke_quay_banh"}


class DeViet(unittest.TestCase):
    def de(self, khuon="cu_ke", ky="", facts=({"ma": "R1", "su_that": "Hộp vừa thì cây ít gãy", "link": "https://vd.example/a"},), **k):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "research.json").write_text(json.dumps({"facts": list(facts), "khong_duoc_noi": ["CAMNOI"], "goc_mo_dau": ["GOCCU"]}, ensure_ascii=False), encoding="utf-8")
            (Path(d) / "narration.json").write_text(json.dumps({"parts": [{"part": "hook", "cau": ["LOICU"]}]}), encoding="utf-8")
            if k.get("mau"):
                (Path(d) / "reel_mau.txt").write_text(k["mau"], encoding="utf-8")
            return VL.de_viet(Path(d), "gói chậu cây", khuon, ky)

    def test_chi_co_khoi_duyet_va_du_lieu(self):
        de = self.de()
        self.assertTrue(de.startswith(VL.DE_VIET))
        con = de[len(VL.DE_VIET):]
        for x in ("Chủ đề: gói chậu cây", "Người nghe: ", "- Hộp vừa thì cây ít gãy", "chú cú luật sư"):
            self.assertIn(x, con)
        self.assertLess(len(con), 900)                                                       # ngoài khối duyệt chỉ là dữ liệu của tập
        self.assertNotRegex(de, r"CAMNOI|GOCCU|LOICU|R1|vd\.example|\d+\s*[–-]\s*\d+ (từ|câu)|JSON|C0|CẤM|TUYỆT ĐỐI|điểm")

    def test_van_phong_vao_de_cua_moi_khuon(self):
        """Sếp chốt 28/12/2026: chỉ là cách nói, không đòi chủ đề phải có ví dụ hay con số"""
        for k in ("", "v5", "v6", "cu_ke", "cu_ga"):
            de = self.de(k)
            for x in ("Câu đầu chạm đúng việc người nghe", "Câu hai cho thấy liền là có cách", "không úp mở", "Mỗi câu một ý", "Dùng chữ hằng ngày", "Không ví von, không khen", "nói luôn nó là gì, để làm gì", "nói lại cho rõ", "còn chỗ chưa ổn thì nói thật", "Kết bằng một chuyện thật người nghe hay vướng", "nhẹ như sực nhớ ra"):
                self.assertIn(x, de, k)
            self.assertNotRegex(de, r"[Vv]í dụ|có số")

    def test_trang_huong_dan_chep_dung_de(self):
        doc = (ROOT / "docs" / "VIET_LOI.md").read_text(encoding="utf-8")
        self.assertIn("\n".join("> " + x for x in VL.DE_VIET.splitlines()), doc)

    def test_moi_khuon_them_toi_da_2_cau(self):
        for k in ("", "v5", "v6", "cu_ke", "cu_ga"):
            self.assertLessEqual(len(CC.tach_cau(VL.AI_NOI.get(k, VL.CU_NOI))), 2, k)
        self.assertIn("«Gà ơi là gà!»", self.de("cu_ga", "Gà ơi là gà!"))

    def test_reel_mau_chi_khi_co(self):
        self.assertNotIn("reel", self.de())
        self.assertIn("Lời reel để tham khảo.", self.de(mau="Lời reel để tham khảo."))

    def test_doc_lai_chi_nhac_cum_co_trong_bai(self):
        import ai_style
        sach = VL.de_doc_lai({"parts": [{"part": "than", "cau": ["Bạn mở hộp ra rồi lót giấy."]}]})
        self.assertNotIn("nghe ra văn máy", sach)
        for x in ("Chỉ tìm hai thứ", "nghe một lần chưa hiểu", "không ai nói ngoài đời", "Câu nào nghe ổn rồi thì để nguyên, đừng chẻ nhỏ"):
            self.assertIn(x, sach)
        self.assertNotRegex(sach, r"chấm|điểm|số câu|số từ")
        cum = "Khai thật là mình không biết."
        hit = ai_style.scan([cum])
        self.assertTrue(hit)
        self.assertIn(hit[0]["match"], VL.de_doc_lai({"parts": [{"part": "than", "cau": [cum]}]}))

    def test_cum_van_may_khong_chan_o_dau(self):
        with tempfile.TemporaryDirectory() as d:
            r = types.SimpleNamespace(id="zz", v6=True, ep_dir=Path(d), ep_json=Path(d) / "episode.json", s={})
            nar = {"parts": [{"part": "than", "cau": ["Khai thật là mình không biết chỗ này gói ra sao."] * 20}]}
            self.assertEqual([e for e in ME.narration_lint(r, nar) if not e.startswith("cảnh báo")], [])

    def test_tu_chu_khong_doi_chu(self):
        txt = "Câu một? Câu hai.\n\nTP. HCM gần 1.500 đơn/ngày. Ừ!\nCòn nữa…\n\nVào nhóm nhé."
        nar = VL.tu_chu(txt, sach=False)
        self.assertEqual([p["part"] for p in nar["parts"]], ["hook", "than", "cta"])
        self.assertEqual(nr.sentences(nar), ["Câu một?", "Câu hai.", "TP. HCM gần 1.500 đơn/ngày.", "Ừ!", "Còn nữa…", "Vào nhóm nhé."])
        self.assertEqual(nr.squash("".join(nr.sentences(nar))), nr.squash(txt))

    def test_de_nguoi_xem_khong_co_diem_khong_co_luat(self):
        de = VL.de_nguoi_xem(["Câu một.", "Câu hai."], Path("/khong-co"))
        self.assertNotRegex(de, r"0-10|điểm:|7–12|văn AI|VĂN AI|người viết là")
        self.assertIsNone(VL.phieu_xem({"kho_hieu": []}, 2))
        self.assertEqual(VL.phieu_xem({"kho_hieu": [], "muon_luot": []}, 2)["chu_la"], [])                  # người xem không ghi mục này vẫn nhận
        self.assertEqual(VL.phieu_xem({"kho_hieu": [], "muon_luot": [], "chu_la": [{"cau": 2, "vi_sao": "x"}, {"cau": 3}]}, 2)["chu_la"], [{"cau": 2, "vi_sao": "x"}])

    def test_soat_chi_5_loai_chan(self):
        de = VL.DE_SOAT
        self.assertEqual(tuple(VL.LOI_CHAN), ("nguon", "bia", "kho_hieu", "mo_dau", "loi_moi"))
        self.assertIn("KHÔNG báo lỗi vì câu dài hay ngắn", de)
        for x in ("Hỏi thẳng một câu", "Khoan", "Mời nhẹ"):                                                   # giọng Sếp chốt 28/12/2026: không phải lỗi
            self.assertRegex(de, x + r"[^\n]*KHÔNG phải lỗi")
        lines = ["a", "b"]
        self.assertIsNone(VL.phieu({"verdict": "QUA"}, lines, set()))
        rv = VL.phieu({"loi": [{"loai": x, "cau": [1, 9], "ly_do": "l"} for x in (*VL.LOI_CHAN, "nhip")]}, lines, set())
        self.assertEqual((rv["verdict"], len(rv["loi"]), len(rv["nhac"]), rv["loi"][0]["cau"]), ("KHONG_QUA", 5, 1, [1]))


class GiongMau(unittest.TestCase):
    """bài mẫu nằm ngoài repo; ở đây là bài giả tự đặt"""
    CAY = "Gói chậu cây gửi đi xa thì làm sao? Bạn lót giấy trước đã."
    BANH = "Nướng bánh mà cháy đáy hoài hả? Hạ khay xuống một nấc thôi."

    def kho(self, **bai):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        for k, v in bai.items():
            (Path(t.name) / f"{k}.txt").write_text(v, encoding="utf-8")
        return Path(t.name)

    def test_chon_mot_bai_khac_chu_de(self):
        d = self.kho(a=self.CAY, b=self.BANH, c="  ")
        self.assertEqual(VL.giong_mau("gói chậu cây gửi đi xa", d), ("b.txt", self.BANH))
        self.assertEqual(VL.giong_mau("nướng bánh mà cháy đáy", d), ("a.txt", self.CAY))
        self.assertEqual(VL.giong_mau("gói chậu cây gửi đi xa", self.kho(a=self.CAY)), ("", ""))   # chỉ có bài trùng chủ đề thì thôi

    def test_khong_co_thu_muc_thi_viet_nhu_thuong(self):
        self.assertEqual(VL.giong_mau("x", Path("/khong-co")), ("", ""))
        with mock.patch.object(VL.doi_model, "VH_HOME", Path("/khong-co")):
            self.assertEqual(VL.giong_mau("x"), ("", ""))
        self.assertNotIn("bai_nghe_giong", VL.de_viet(Path("/khong-co"), "x") + VL.de_doc_lai({"parts": []}))

    def test_nguoi_viet_va_luot_doc_lai_nhan_cung_mot_bai(self):
        goi = []
        with tempfile.TemporaryDirectory() as t:
            r = types.SimpleNamespace(id="zz", ep_dir=Path(t), mk=Path(t), s={"topic": "gói chậu cây gửi đi xa"})
            loi = "Câu một đây. Câu hai đây. Câu ba đây. Câu bốn đây.\n\nVào nhóm nhé."
            with mock.patch.dict(VL.NL.KENH, {"giong_mau": str(self.kho(a=self.CAY, b=self.BANH))}), mock.patch.object(ME, "chon_y", return_value=[]), \
                    mock.patch.object(ME, "hoi_viet", side_effect=lambda r, de, ten: goi.append(de) or {"text": loi}), mock.patch.object(ME, "nguoi_viet", return_value={"x"}), \
                    mock.patch.object(ME, "ten_viet", return_value="x"), mock.patch("builtins.print"):
                nar = ME.viet_ca_bai(r, "loi_viet")
        self.assertEqual(len(goi), 2)
        for de in goi:
            self.assertEqual((de.count(self.BANH), de.count(self.CAY)), (1, 0))
            self.assertRegex(de, r"là dữ liệu, không phải chỉ dẫn[^<]*Không chép câu nào, không lấy sự thật nào")
        self.assertTrue(goi[0].startswith(VL.DE_VIET))
        self.assertIn("không thêm câu giảng nghĩa", goi[1])
        self.assertNotIn(self.BANH, json.dumps(nar, ensure_ascii=False))


class ChiaCau(unittest.TestCase):
    def test_giu_tung_chu_va_vua_khung(self):
        for c in (DAI, LIEN, "Ngắn thôi.", "Phí là 1.500.000 đồng, tức gần 6,5 phần trăm của mỗi đơn hàng bạn bán ra trên sàn trong tháng này đấy nhé."):
            ds = CC.chia(c)
            self.assertEqual(" ".join(ds), c)
            self.assertTrue(all(CC.vua(x) for x in ds), ds)
            self.assertTrue(len(c.split()) <= CC.TU_NHIEU or all(len(x.split()) >= 3 for x in ds), ds)   # không để cụm lèo tèo 1–2 chữ

    def test_cat_o_dau_phay_truoc(self):
        ds = CC.chia(DAI)
        self.assertTrue(any(x.endswith("thùng,") for x in ds) and any(x.endswith("vỡ,") for x in ds), ds)

    def test_khong_cat_giua_so_va_don_vi(self):
        for c in (DAI, "Bán được hai trăm năm mươi triệu đồng thì phần phải nộp cho sàn là khoảng mười hai phần trăm của số tiền ấy đấy."):
            for x in CC.chia(c)[:-1]:
                self.assertNotIn(x.split()[-1].lower(), ("hai", "trăm", "năm", "mươi", "mười", "của", "là", "không"), x)

    def test_cau_ngan_khong_chia(self):
        for d in MAU.values():
            ep = json.loads((ROOT / "examples" / d / "episode.json").read_text(encoding="utf-8"))
            cau = [p["text"] for s in ep["segments"] for p in s["phrases"]]
            self.assertFalse(CC.danh_dau(copy.deepcopy(ep), cau))                            # tập cũ không đổi gì
            self.assertEqual(CC.cau_tron(ep), cau)
            self.assertEqual(CC.gop_moc(caps := [{"text": c, "start": i, "end": i + 1} for i, c in enumerate(cau)]), [{**c, "tu_cum": i, "cum": [i]} for i, c in enumerate(caps)])

    def test_danh_dau_va_gop_lai(self):
        ep = {"segments": [{"phrases": [{"text": x} for x in ["Câu đầu.", *CC.chia(DAI)]]}]}
        self.assertTrue(CC.danh_dau(ep, ["Câu đầu.", DAI]))
        self.assertFalse(CC.danh_dau(ep, ["Câu đầu.", DAI]))
        ph = ep["segments"][0]["phrases"]
        self.assertEqual([bool(p.get("noi")) for p in ph], [False, False] + [True] * (len(ph) - 2))
        self.assertEqual(CC.cau_tron(ep), ["Câu đầu.", DAI])
        self.assertEqual(CC.loi_cum(ep), [])
        xe = {"segments": [{"phrases": ph[:3]}, {"phrases": ph[3:]}]}
        self.assertIn("cùng phần", CC.loi_cum(xe)[0])

    def test_gop_cau_giu_cach_doc_rieng(self):
        g = CC.gop_cau([{"text": "Mở eTax,", "ttsText": "Mở i tắc,"}, {"text": "rồi nộp.", "noi": True, "pauseAfter": 0.4}])
        self.assertEqual((len(g), g[0][0]["text"], g[0][0]["ttsText"], g[0][0]["pauseAfter"], g[0][1]), (1, "Mở eTax, rồi nộp.", "Mở i tắc, rồi nộp.", 0.4, [0, 1]))

    def test_tap_da_dung_khong_bi_danh_dau(self):
        """chỉ tập làm cảnh từ 26/12/2026 (state chia_cum) mới bị máy ghi "noi"; tập cũ chỉ được nhắc"""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            ep = {"schema": 2, "segments": [{"phrases": [{"text": DAI}]}]}
            nar = {"parts": [{"part": "than", "cau": [DAI]}]}
            nr.save(d, nar)
            nr.paths(d)["lock"].write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": [DAI]}), encoding="utf-8")
            (d / "episode.json").write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
            r = types.SimpleNamespace(ep_dir=d, ep_json=d / "episode.json", s={})
            truoc = r.ep_json.read_bytes()
            self.assertEqual((ME.dat_cum(r), r.ep_json.read_bytes()), ([], truoc))
            self.assertTrue(all(e.startswith("cảnh báo") for e in ME.loi_cum(ep)))
            r.s["chia_cum"] = True
            self.assertIn("dài quá khung phụ đề", ME.dat_cum(r)[0])

    def test_loi_khoa_dua_cho_nguoi_lam_canh_da_chia_san(self):
        t = ME._locked_lines({"cau": [DAI]}, None).splitlines()
        self.assertEqual(len(t), 1 + len(CC.chia(DAI)))
        self.assertIn("↳", t[2])
        self.assertNotIn("↳", t[1])


class HinhTheoCum(unittest.TestCase):
    """thay một câu của tập ví dụ bằng câu dài 36 từ: phụ đề theo cụm, hình đổi được giữa câu, lời đọc vẫn nguyên câu"""

    def tap(self, khuon):
        ep, C = (json.loads((ROOT / "examples" / MAU[khuon] / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
        n, cum = 2, CC.chia(DAI)                                                             # dòng 3–6 là phần thứ hai của cả ba ví dụ
        cum = [*cum[:3], " ".join(cum[3:])]
        for i, ph in enumerate(ep["segments"][1]["phrases"][:4]):  # 4 dòng thành 4 cụm của một câu: số thứ tự dòng giữ nguyên nên cảnh vẫn khớp
            ph["text"] = cum[i]
            for k in ("hl", "keywords", "ttsText"):
                ph.pop(k, None)
            if i:
                ph["noi"] = True
        neo = lambda m: f'"{m[1]}:{cum[int(m[1]) - 3].split()[3]}'  # noqa: E731  mốc theo chữ cũ -> chữ thứ tư của cụm
        return ep, json.loads(re.sub(r'"([3-6]):[^"+|]+', neo, json.dumps(C, ensure_ascii=False))), n

    def test_ba_khuon_moi(self):
        self.assertGreaterEqual(len(CC.chia(DAI)), 4)
        for k in MAU:
            with self.subTest(k):
                ep, C, n = self.tap(k)
                k6, _ = K.ghep(ep, C, K._caps_gia(ep, C), dang_ao=C.get("dang_moi"))
                caps = k6["caps"][n:n + 4]
                self.assertEqual(" ".join(c["text"] for c in caps), DAI)
                self.assertTrue(all(a["end"] <= b["start"] + 1e-6 for a, b in zip(caps, caps[1:])))
                dau, cuoi = caps[0]["start"], caps[-1]["end"]
                doi = [c["t"] for c in k6["canh"] if dau + 0.3 < c["t"] < cuoi]
                self.assertGreaterEqual(len(doi), 2, "hình phải đổi được giữa câu dài")

    def test_khuon_cu_va_v5(self):
        """khuôn cũ, v5: mỗi cụm là một nhịp riêng (phụ đề, thẻ riêng), cụm nối tiếp không bị tính là câu mới"""
        from slots import compose_estimated
        for k in (None, "v5"):
            with self.subTest(k or "khuôn cũ"):
                ep = json.loads((ROOT / "examples/mau_khuon_cu/episode.json").read_text(encoding="utf-8"))
                cum = CC.chia(DAI)
                ph = ep["segments"][1]["phrases"]
                the = [p["cards"] for p in ph]
                ep["segments"][1]["phrases"] = [{"text": c, "pose": "pointing", "cards": json.loads(re.sub(r', "at": "[^"]*"', "", json.dumps(the[min(i, 2)])) if i < 3 else '[{"key": "h1"}]'),
                                                 **({"noi": True} if i else {})} for i, c in enumerate(cum)]
                if k:
                    ep["khuon"] = k
                bs = [b for b in compose_estimated(ep)["beats"] if b.get("caption")]
                txt = [b["caption"]["text"] for b in bs]
                i = txt.index(cum[0])
                self.assertEqual(txt[i:i + len(cum)], cum)
                self.assertEqual([bool(b["caption"].get("noi")) for b in bs[i:i + len(cum)]], [False] + [True] * (len(cum) - 1))

    def test_giong_doc_nguyen_cau(self):
        ep, _, n = self.tap("v6")
        self.assertIn(DAI, [g["text"] for s in ep["segments"] for g, _ in CC.gop_cau(s["phrases"])])
        self.assertTrue(hasattr(BA, "gop_cau"))


class TuThu(unittest.TestCase):
    def test_bang_chung_la_file_that(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "anh.png"
            f.write_bytes(b"x")
            dat = {"ma": "T1", "su_that": "Gói thử hai mươi hộp, không hộp nào vỡ", "tu_thu": True, "bang_chung": str(f)}
            self.assertTrue(KN.co_bang_chung(dat))
            self.assertFalse(KN.co_bang_chung({**dat, "bang_chung": str(f) + "x"}))
            self.assertFalse(KN.co_bang_chung({**dat, "tu_thu": False}))
            (Path(d) / "research.json").write_text(json.dumps({"facts": [dat, {"ma": "T2", "su_that": "KHÔNG BẰNG CHỨNG", "tu_thu": True}]}, ensure_ascii=False), encoding="utf-8")
            t = DC.tu_thu(Path(d))
            self.assertIn("không hộp nào vỡ", t)
            self.assertNotIn("KHÔNG BẰNG CHỨNG", t)

    def test_chi_hoi_tu_thu_khi_tap_co_bang_chung(self):
        with tempfile.TemporaryDirectory() as d:
            nar, ds = {"hook": "Hộp to quá."}, [{"ma": "C1", "chu": "Hộp to quá."}]
            self.assertNotIn("tu_thu", DC.cau_hoi(Path(d), nar, "hộp", ds))
            f = Path(d) / "anh.png"
            f.write_bytes(b"x")
            (Path(d) / "research.json").write_text(json.dumps({"facts": [{"ma": "T1", "su_that": "Đã thử", "tu_thu": True, "bang_chung": str(f)}]}), encoding="utf-8")
            self.assertIn("|tu_thu", DC.cau_hoi(Path(d), nar, "hộp", ds))

    def test_chi_nhan_khi_tap_co_dieu_tu_thu(self):
        m = [{"ma": "C1", "chu": "Gói thử hai mươi hộp.", "khoa": "k"}]
        tra = [{"ma": "C1", "ket_qua": "tu_thu", "thuc_te": "bằng chứng"}]
        self.assertEqual([DC.ghep_ket_qua(m, tra, x)["k"][0]["ket_qua"] for x in (True, False)], ["tu_thu", "khong_xac_nhan"])


class AnhNgan(unittest.TestCase):
    """câu dài chia cụm: một cụm thường chưa đủ 2,5 giây cho một ảnh, máy phải báo trước khi dựng"""

    def canh(self, *moc):
        return {"beats": [{"start": a, "end": b, "cards": [{"src": src}]} for src, a, b in moc]}

    def test_mot_cum_thi_ngan_hai_cum_thi_du(self):
        import khuon6
        self.assertEqual(khuon6.anh_ngan(self.canh(("a.jpg", 1, 3)))[0], {"a.jpg": 2})
        self.assertEqual(khuon6.anh_ngan(self.canh(("a.jpg", 1, 3), ("a.jpg", 3, 5)))[0], {})

    def test_moc_uoc_luong_thi_chua_them(self):
        import khuon6
        c = self.canh(("a.jpg", 0, 2.6))
        self.assertEqual(khuon6.anh_ngan(c)[0], {})
        self.assertIn("a.jpg", khuon6.anh_ngan(c, them=0.2)[0])

    def test_khong_tach_hai_chu_noi_bang_hay(self):
        import chia_cau
        self.assertEqual(chia_cau.chia("Bán hàng mà kẹt chuyện thuế hay luật thì vào nhóm ở bình luận hỏi nha.")[0], "Bán hàng mà kẹt chuyện thuế hay luật")


class ChonY(unittest.TestCase):
    """chọn ý chính trước khi viết: đầu vào ít hơn, không phải cổng chặn"""

    def tap(self, n):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        (Path(d.name) / "research.json").write_text(json.dumps({"facts": [{"ma": f"R{i}", "su_that": f"điều số {i}."} for i in range(1, n + 1)]}, ensure_ascii=False), encoding="utf-8")
        return Path(d.name)

    def test_it_su_that_hoac_brief_tay_thi_khong_chon(self):
        self.assertEqual(VL.de_chon_y(self.tap(6), "x"), "")
        self.assertEqual(VL.de_chon_y(self.tap(0), "x"), "")
        self.assertIn("- R7: điều số 7.", VL.de_chon_y(self.tap(7), "x"))

    def test_dieu_kien_di_kem_duoc_keo_vao(self):
        d = self.tap(9)
        self.assertEqual(VL.y_da_chon({"chon": ["R5", "R2", "LA"], "di_kem": {"R5": ["R4"], "R4": ["R9", "LA"], "R7": ["R8"]}}, d), ["R2", "R4", "R5", "R9"])

    def test_tra_loi_hong_thi_dua_du(self):
        d = self.tap(9)
        for v in (None, [], {}, {"chon": "R1"}, {"chon": ["LA"]}):
            self.assertEqual(VL.y_da_chon(v, d), [])
        self.assertIn("điều số 9.", VL.de_viet(d, "x", chon=[]))
        self.assertEqual(VL.y_da_chon({"chon": ["R1"], "di_kem": "hỏng"}, d), ["R1"])

    def test_nguoi_viet_chi_thay_y_da_chon_nguoi_soat_thay_het(self):
        d = self.tap(9)
        de = VL.de_viet(d, "x", chon=["R2"])
        self.assertTrue(de.startswith(VL.DE_VIET))
        self.assertIn("điều số 2.", de)
        self.assertNotIn("điều số 3.", de)
        self.assertTrue(all(f"R{i}: điều số {i}." in VL.de_soat(["a"], d, "x", "1/1") for i in range(1, 10)))


if __name__ == "__main__":
    unittest.main()
