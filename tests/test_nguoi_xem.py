"""Cổng người xem độc lập trên lời (Sếp chốt 24/12/2026, đổi 26/12/2026). Không mạng, không gọi model thật. Nội dung bịa, trung tính, không phải tập nào."""
import contextlib
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ["VH_CAM_GOI_MODEL"], os.environ["VH_THU_LAI_CHO"] = "1", "0"
os.environ.setdefault("VH_MODE", "edit")
import doi_chieu as DC  # noqa: E402
import doi_model as DM  # noqa: E402
import make_batch as MB  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import neon  # noqa: E402
import nguoi_xem as NX  # noqa: E402
from bang_so import BS  # noqa: E402
from gia_nguoi_xem import ke_lai_dung, phieu  # noqa: E402
from test_7_cho_2412 import BAN, CTA, THAN, Nen, Tap, loi3, tra_c0  # noqa: E402

BAO_CAO = ME.write_report
NN, VA, DM_ = "NGÔ NGHÊ", "VĂN AI", "ĐỨT MẠCH"
LY_DO = "Que tre nhỏ là tên vật thật, đổi chữ thì sai cách buộc cây."


def mot_ban() -> dict:
    d = loi3()
    d.pop("mo_dau")
    return d


def cau_so(de: str) -> list[str]:
    """lời trong đề bài, bỏ số câu"""
    return [x.split(". ", 1)[1] for x in de.split("LỜI VIDEO:\n")[1].split("\n\n")[0].splitlines() if x]


class Cong(Nen):
    """cả bước lời, chỉ giả người viết, C0, đối chiếu và các phiên người xem"""

    def setUp(self):
        super().setUp()
        self.r = Tap(self.tmp)
        self.r.so = DM.So(self.r.mk / "model_dung.jsonl")
        self.r.step = lambda ten, giay, ghi="": self.r.s["steps"].append({"step": ten, "sec": giay, "note": ghi})
        self.va(ME, "write_report")
        self.va(ME, "narration_style", side_effect=lambda r, nar: nar)
        self.dc = self.va(DC, "tra", side_effect=lambda nar, can, *a: ({m["khoa"]: [{"ket_qua": "khong_can", "khang_dinh": "", "thuc_te": "", "link": ""}] for m in can}, {"sec": 1, "usd": 0.1}))
        self.lan_viet = 0
        self.opus = self.va(ME, "call_opus", side_effect=self.viet)
        self.c0 = self.va(ME, "neon_call", side_effect=self.soat)
        self.de = []                      # (tên, đề bài) từng phiên
        self.tra = lambda ten, de: phieu()
        self.ke = lambda ten, de: ke_lai_dung()
        self.xu = lambda ten, de: {"cau": []}
        self.va(neon, "hoi_buoc", side_effect=self.hoi)
        self.thay, self.khai = {}, []     # người viết: đổi câu nào thành câu nào, khai gì

    def viet(self, *a, **k):
        """mặc định mỗi lần sửa đổi 1 câu thân bài, nên lời là lời mới"""
        d = loi3() if self.lan_viet == 0 else json.loads(json.dumps(ME._de_sua(nr.load(self.r.ep_dir))))
        if self.lan_viet and not self.thay and not self.khai:
            for p in d["parts"]:
                p["cau"] = [f"Bọc kín mặt chậu {['một', 'hai', 'ba', 'bốn', 'năm', 'sáu'][self.lan_viet]} lớp để đất không đổ." if c.startswith("Bọc kín") else c for c in p["cau"]]
        for p in [*d["parts"], *d.get("mo_dau", {}).get("ban", [])]:
            p["cau"] = [self.thay.get(c, c) if self.lan_viet else c for c in p["cau"]]
        self.lan_viet += 1
        return True, json.dumps({**(ME._de_sua(d) if self.lan_viet == 1 else d), "xu_ly": self.khai}, ensure_ascii=False)

    def soat(self, r, name, p, f, **k):
        nar = nr.load(r.ep_dir)
        v = tra_c0(nar)
        if not nr.cac_ban(nar):
            v.pop("mo_dau")
        return {"parsed": v, "stem": str(self.tmp / name), "seconds": 1}

    def hoi(self, step, ep_id, ten, de, files, khi_xong=None, **k):
        self.assertEqual((step, files), ("nguoi_xem", []))
        self.de.append((ten, de))
        kq = {"parsed": {"nguoi_xem_ke_lai": self.ke, "nguoi_xem_trong_tai": self.xu}.get(ten, self.tra)(ten, de), "sec": 1, "model": "neon"}
        khi_xong(DM.model("neon"), kq)
        return kq

    def cham(self) -> int:
        """số phiên chấm (không tính đối chiếu lời kể, trọng tài)"""
        return sum(t.startswith("nguoi_xem_b") for t, _ in self.de)

    def dung(self):
        self.chu = io.StringIO()
        with contextlib.redirect_stdout(self.chu), self.assertRaises(SystemExit) as cm:
            ME.narration_step(self.r)
        return cm.exception.code

    def md(self):
        return (self.r.ep_dir / "narration.md").read_text(encoding="utf-8")

    def dat_loi(self, nar):
        nr.save(self.r.ep_dir, nar)
        return nar

    def che(self, *cau, nhan=NN, b=8):
        """người xem chê đúng các câu này mỗi khi thấy"""
        self.tra = lambda ten, de: phieu(2, b, [(i, nhan) for i, c in enumerate(cau_so(de), 1) if c in cau])

    # ---- ba điều kiện để qua
    def test_qua_thi_trinh_va_hien_phieu(self):
        self.assertEqual(self.dung(), 9)
        self.assertEqual(sorted(t for t, _ in self.de), ["nguoi_xem_b1", "nguoi_xem_b2", "nguoi_xem_b3", "nguoi_xem_ke_lai"])
        self.assertEqual((self.c0.call_count, self.opus.call_count, self.r.s["ai_calls"]["neon"]), (1, 1, 4))
        md = self.md()
        self.assertIn("CHỜ SẾP DUYỆT", md)
        self.assertNotIn("CHƯA QUA", md)
        self.assertEqual(md.count("Người xem thử: **QUA · 7/10 (người lướt giải trí 2/10, góp ý)**"), 3)
        for x in ("## Người xem thử", "Dễ lướt nhất: câu 4 «", "Kể lại: Gói cây đúng ba chỗ", "vòng 1: bản 1 7/10"):
            self.assertIn(x, md)
        with contextlib.redirect_stdout(io.StringIO()):
            BAO_CAO(self.r)
        self.assertIn("## Người xem thử", (self.r.mk / "BAO_CAO.md").read_text(encoding="utf-8"))

    def test_du_ba_dieu_moi_qua(self):
        nar = self.dat_loi(mot_ban())
        for ten, tra, ke, thieu in (("đủ", phieu(0, 7), True, ""), ("điểm khán giả", phieu(10, 6.9), True, "khán giả của tập 6,9/10, cần 7"),
                                    ("câu gắn nhãn", phieu(10, 10, [(5, VA)]), True, "1 câu bị gắn nhãn chưa xử lý (câu 5)"), ("kể lại", phieu(10, 10), False, "kể lại sai nội dung chính: nhầm nguyên do")):
            with self.subTest(ten):
                NX._ghi(self.r.ep_dir, {"ket_qua": {}})
                p = NX.cham(self.r.ep_dir, nar, [1], lambda t, de: (ke_lai_dung(ke) if t == "nguoi_xem_ke_lai" else tra, "neon"))[1]
                self.assertEqual("; ".join(NX.con_thieu(self.r.ep_dir, nar, 1, p)), thieu)

    def test_moi_ban_mot_phien_khong_biet_ban_khac_khong_thay_diem_cu(self):
        self.tra = lambda ten, de: phieu(4, 4) if self.cham() <= 3 else phieu()
        self.assertEqual((self.dung(), self.cham()), (9, 6))
        for ten, de in self.de:
            if ten == "nguoi_xem_ke_lai":
                self.assertNotIn("/10", de)
                continue
            i = int(ten[-1]) - 1
            self.assertIn("1. " + BAN[i]["cau"][0], de)
            for k in {0, 1, 2} - {i}:
                self.assertNotIn(BAN[k]["cau"][0], de)
            for x in ("kể dài dòng", "4/10", "C0", "bản mở đầu", "gói chậu cây", "zz_cay", "Opus"):
                self.assertNotIn(x, de)

    def test_de_bai_du_ba_phan_va_hai_vai(self):
        de = NX.de_bai(["Một câu."], "Người trồng cây.")
        for x in ("mặc định là LƯỚT", "A. " + BS["nguoi_xem"]["vai_a"], "B. Người trồng cây.", "Phần 1, với mỗi người", "Phần 2, đọc to TỪNG câu", "Phần 3: kể lại", *NX.NHAN.values(), "1. Một câu."):
            self.assertIn(x, de)

    def test_mot_ban_qua_la_trinh_ban_truot_ghi_ro_diem(self):
        self.tra = lambda ten, de: phieu() if ten.endswith("3") else phieu(10, 6.5)
        self.assertEqual((self.dung(), self.opus.call_count), (9, 1))
        self.assertEqual(self.md().count("Người xem thử: **CHƯA QUA · 6,5/10 (người lướt giải trí 10/10, góp ý)"), 2)
        self.assertRegex(self.md(), r"\*\*Bản 3\*\*[^\n]*KHUYÊN DÙNG")
        ok, msg = nr.approve(self.r.ep_dir, "Sếp", 1)                    # Sếp vẫn được chọn bản trượt
        self.assertTrue(ok, msg)
        self.assertIn("CHƯA QUA · 6,5/10", msg)

    # ---- chưa qua: sửa rồi soát lại từ đầu
    def test_khan_gia_duoi_7_thi_sua_roi_chay_lai_c0_doi_chieu_va_cong(self):
        self.tra = lambda ten, de: phieu(10, 6) if "chậu một lớp" not in de and "chậu hai lớp" not in de else phieu()
        self.assertEqual(self.dung(), 9)
        self.assertEqual((self.opus.call_count, self.c0.call_count, self.cham()), (2, 2, 6))
        self.assertEqual(self.dc.call_count, 2)
        viec = self.opus.call_args[0][1]
        for x in ("khán giả của tập 6/10, cần 7", "bỏ ở câu 4: kể dài dòng", "Nên sửa câu 9: lỗi 9 → sửa 9", "KHÔNG chép câu người xem gợi ý", "không thêm câu hẹn"):
            self.assertIn(x, viec)
        self.assertLess(viec.index("- Khán giả của tập, SỬA THEO"), viec.index("- Người lướt giải trí, chỉ tham khảo"))
        self.assertNotIn("CHƯA QUA", self.md())
        self.assertIn("- vòng 1: bản 1 6/10", self.md())
        self.assertIn("- vòng 2: bản 1 7/10", self.md())

    def test_cau_gan_nhan_viet_lai_thi_qua_va_hien_cho_sep(self):
        self.che(THAN[0])
        self.thay = {THAN[0]: "Bạn tìm một chiếc hộp vừa khít chậu cây."}
        self.khai = [{"ma": "C3", "cach": "viet_lai", "thanh": self.thay[THAN[0]]}]
        self.assertEqual((self.dung(), self.opus.call_count, self.c0.call_count), (9, 2, 2))
        self.assertNotIn("CHƯA QUA", self.md())
        self.assertIn(f"«{THAN[0]}» → «{self.thay[THAN[0]]}»", self.md())

    def test_nguoi_viet_khai_da_sua_ma_chu_con_nguyen_thi_giao_lai_roi_treo(self):
        """máy so chữ, không tin lời khai; phiên sau không chê nữa thì câu vẫn còn treo"""
        self.va(NX, "SO_VONG", 2)
        self.tra = lambda ten, de: phieu(2, 8, [(3, NN)] if self.cham() <= 3 else [])
        self.thay = {THAN[8]: "Lắc thử, hộp im re là gói đạt rồi đấy."}
        self.khai = [{"ma": "C3", "cach": "viet_lai", "thanh": "Câu này không hề có trong lời."}]
        self.assertEqual((self.dung(), self.opus.call_count), (9, 3))    # viết, sửa, giao lại
        self.assertIn("KHÔNG được giữ", self.opus.call_args[0][1])
        self.assertIn("CHƯA QUA cổng người xem", self.md())
        self.assertIn(f"- câu 3 «{THAN[0]}» · NGÔ NGHÊ", self.md())
        self.assertIn("vòng trước đã chê mà chưa sửa", self.md())

    def test_dut_mach_thi_duoc_sua_cau_dung_truoc(self):
        self.tra = lambda ten, de: phieu(2, 8, [(5, DM_)] if THAN[1] in de else [])
        self.thay = {THAN[1]: "Hộp mà rộng thì cây lắc suốt đường."}
        self.khai = [{"ma": "C5", "cach": "viet_lai", "thanh": THAN[2]}]
        self.assertEqual((self.dung(), self.opus.call_count), (9, 2))
        self.assertNotIn("CHƯA QUA", self.md())
        self.assertIn("đã viết lại câu đứng trước cho liền mạch", self.md())

    # ---- hết vòng: vẫn trình, không giấu
    def test_het_vong_van_trinh_loi_diem_cao_nhat_voi_diem_that(self):
        self.tra = lambda ten, de: phieu(9, 6.5 if "chậu hai lớp" in de else 5)
        self.assertEqual(self.dung(), 9)
        self.assertEqual((self.cham(), self.c0.call_count, self.opus.call_count), (3 * NX.SO_VONG, NX.SO_VONG, NX.SO_VONG))
        self.assertIn("CHƯA QUA cổng người xem (đủ 3 vòng; trình lời của vòng 2", self.md())
        self.assertIn("chậu hai lớp", self.md())
        for x in ("vòng 1: bản 1 5/10", "vòng 2: bản 1 6,5/10", "vòng 3: bản 1 5/10"):
            self.assertIn(x, self.md())
        self.assertIn("CHƯA QUA · 6,5/10", self.chu.getvalue())
        n = len(self.de), self.opus.call_count, self.c0.call_count
        self.assertEqual(self.dung(), 9)                                 # --resume: không chấm lại, không sửa thêm
        self.assertEqual((len(self.de), self.opus.call_count, self.c0.call_count), n)
        self.assertIn("CHƯA QUA cổng người xem", self.md())
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])             # lời trình ra có đủ phiếu C0 của chính nó

    def test_loi_sua_bi_c0_chan_thi_lui_ve_loi_truoc_van_trinh(self):
        self.tra = lambda ten, de: phieu(9, 5)
        that = self.soat

        def soat(r, name, p, f, **k):
            kq = that(r, name, p, f, **k)
            if self.cham():
                kq["parsed"].update(ket_luan="KHONG_QUA", verdict="KHONG_QUA")
                kq["parsed"]["sentences"] = [{"i": i, "van_de": ["G1: sai"], "de_xuat": ""} for i in (5, 6)]
                for b in kq["parsed"].get("mo_dau") or []:
                    b.update(dat=False)
            return kq
        self.c0.side_effect = soat
        self.assertEqual(self.dung(), 9)
        self.assertIn("lời sửa ở vòng 1 hỏng", self.md())
        self.assertIn(THAN[4], self.md())
        self.assertEqual(self.cham(), 3)
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])

    def test_sep_sua_lai_thi_tinh_vong_tu_dau(self):
        self.tra = lambda ten, de: phieu(5, 5)
        self.dung()
        i = self.md().index(nr.MD_BEGIN)
        (self.r.ep_dir / "narration.md").write_text(self.md()[:i] + self.md()[i:].replace(THAN[8], "Bạn lắc thử hộp, im re là đạt rồi đấy."), encoding="utf-8")
        self.tra = lambda ten, de: phieu()
        self.assertEqual(self.dung(), 9)
        self.assertNotIn("CHƯA QUA", self.md())
        self.assertIn("đợt 2, vòng 1:", self.md())
        self.assertIn("đợt 1, vòng 3:", self.md())

    def test_nguoi_viet_tra_lai_y_loi_cu_thi_thoi_khong_cham_lai(self):
        self.tra = lambda ten, de: phieu(5, 5)
        self.thay = {"không có câu này": "x"}
        self.assertEqual((self.dung(), self.cham(), self.opus.call_count), (9, 3, 2))
        self.assertIn("người viết không đổi được lời", self.md())

    # ---- lời của Sếp
    def test_loi_da_khoa_chi_ghi_nhan_xet(self):
        nar = self.dat_loi(mot_ban())
        (self.r.ep_dir / "narration.lock.json").write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": nr.sentences(nar), "approved_by": "Sếp", "approved_at": "x"}), encoding="utf-8")
        self.tra = lambda ten, de: phieu(3, 4, [(5, VA)])
        with contextlib.redirect_stdout(io.StringIO()):
            ME.narration_step(self.r)                                    # không dừng
            ME.narration_step(self.r)
        self.assertEqual((self.cham(), self.opus.call_count, self.c0.call_count), (1, 0, 0))
        self.assertEqual(nr.load(self.r.ep_dir)["parts"], nar["parts"])
        self.assertTrue(nr.lock_valid(self.r.ep_dir))
        for x in ("4/10 (người lướt giải trí 3/10", "ĐÃ KHOÁ", "**Chỉ góp ý, máy không sửa:**"):
            self.assertIn(x, self.md())

    def test_loi_da_khoa_cham_loi_van_di_tiep(self):
        nar = self.dat_loi(mot_ban())
        (self.r.ep_dir / "narration.lock.json").write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": nr.sentences(nar)}), encoding="utf-8")
        self.tra = lambda ten, de: {}
        with contextlib.redirect_stdout(io.StringIO()):
            ME.narration_step(self.r)

    def test_sep_dan_giu_nguyen_van(self):
        nar = self.dat_loi({**mot_ban(), nr.GIU: "cứ để y lời này"})
        self.tra = lambda ten, de: phieu(3, 4)
        self.assertEqual((self.dung(), self.opus.call_count, self.cham()), (9, 0, 1))
        self.assertEqual(nr.load(self.r.ep_dir)["parts"], nar["parts"])
        self.assertIn("giữ nguyên lời Sếp, chỉ ghi nhận xét", self.md())
        self.tra = lambda ten, de: {}
        NX._ghi(self.r.ep_dir, {"ket_qua": {}, "dot": 1, "vong": []})
        self.assertEqual(self.dung(), 9)                                 # chấm lỗi cũng không chặn lời Sếp dặn giữ
        self.assertIn("chưa chấm được", self.md())

    def test_nguoi_viet_khong_tu_bat_duoc_co_giu_nguyen_van(self):
        self.opus.side_effect = lambda *a, **k: (True, json.dumps({**ME._de_sua(loi3()), nr.GIU: "x"}, ensure_ascii=False))
        self.dung()
        self.assertNotIn(nr.GIU, nr.load(self.r.ep_dir))

    def test_cau_sep_sua_tay_khong_bi_doi(self):
        nar = self.dat_loi({**mot_ban(), "sep_viet": [THAN[3]]})
        self.lan_viet, self.thay = 1, {THAN[3]: "Đất trong chậu chỉ cần ẩm nhẹ thôi nhé."}
        self.tra = lambda ten, de: phieu(5, 5)
        self.assertEqual(self.dung(), 9)
        self.assertIn("phải đổi câu Sếp đã duyệt", self.md())
        self.assertEqual(nr.load(self.r.ep_dir)["parts"], nar["parts"])

    def test_cau_moi_nhom_chi_gop_y(self):
        self.che(CTA[0])
        self.assertEqual((self.dung(), self.opus.call_count), (9, 1))
        self.assertNotIn("CHƯA QUA", self.md())
        self.assertIn("lời mời vào nhóm, bắt buộc của kênh", self.md())

    # ---- lỗi và kết quả đã lưu
    def test_thieu_phan_la_loi_khong_phai_qua(self):
        """thiếu điểm khán giả, thiếu Phần 2, thiếu lời kể lại: mã 6, --resume chỉ hỏi lại bản lỗi"""
        self.tra = lambda ten, de: {**phieu(), "phan_2": None} if ten.endswith("2") else phieu()
        self.assertEqual((self.dung(), self.opus.call_count), (6, 1))
        self.assertIn("thiếu Phần 2", self.chu.getvalue())
        self.assertIn("CHƯA CHẤM ĐƯỢC", self.md())
        self.tra, n = lambda ten, de: phieu(), len(self.de)
        self.assertEqual(self.dung(), 9)
        self.assertEqual([t for t, _ in self.de[n:]], ["nguoi_xem_b2", "nguoi_xem_ke_lai"])

    def test_chua_doi_chieu_duoc_loi_ke_thi_khong_qua(self):
        self.ke = lambda ten, de: {"ban": [{"ban": 1, "dung": True}]}
        self.assertEqual(self.dung(), 6)
        self.ke, n = lambda ten, de: ke_lai_dung(), len(self.de)
        self.assertEqual(self.dung(), 9)
        self.assertEqual([t for t, _ in self.de[n:]], ["nguoi_xem_ke_lai"])

    def test_doc_phieu_hong(self):
        p = phieu()
        b = p["phan_1"]["B"]
        for d in (None, [], {}, {"phan_1": "x"}, {**p, "phan_1": {"A": p["phan_1"]["A"]}}, {**p, "phan_3": {}}, {**p, "phan_2": "không"}, {**p, "phan_2": [{"cau": "cả bài", "nhan": VA}]},
                  *({**p, "phan_1": {**p["phan_1"], "B": {**b, "diem": x}}} for x in ("9", True, 11, None))):
            with self.subTest(d=str(d)[:60]), self.assertRaises(NX.LoiCham):
                NX.doc_phieu(d, 17)

    def test_doc_phieu_de_dai(self):
        """vai góp ý thiếu, số câu viết kiểu chữ hay khoảng, nhãn không dấu: vẫn đọc được"""
        p = phieu()
        p["phan_1"]["A"] = None
        p["phan_2"] = [{"cau": "câu 2-3", "nhan": "van ai"}, {"cau": "7", "nhan": "KHÓ HIỂU / ĐỨT MẠCH"}]
        d = NX.doc_phieu(p, 17)
        self.assertEqual([(x["cau"], x["nhan"]) for x in d["cau_loi"]], [(2, VA), (3, VA), (7, "KHÓ HIỂU")])
        self.assertIn("thiếu điểm", NX.diem(d))

    def test_cung_chu_thi_dung_ket_qua_da_luu(self):
        self.dung()
        n = len(self.de)
        self.tra = lambda ten, de: phieu(1, 1)
        self.assertEqual((self.dung(), len(self.de)), (9, n))
        (self.r.ep_dir / "research.json").write_text('{"khan_gia": {"mo_ta": "người trồng cây"}}', encoding="utf-8")  # đổi khán giả thì là đề bài khác
        self.assertFalse(any(NX.tra_cuu(self.r.ep_dir, nr.load(self.r.ep_dir)).values()))

    def test_moi_khuon_deu_qua_cong(self):
        """không khuôn nào được miễn: cổng nằm trên đường chung của bước lời"""
        for khuon in ({"v6": True}, {"v6": True, "cu_ke": True}, {"v6": False}):
            with self.subTest(khuon):
                self.r = Tap(self.tmp / str(sorted(khuon.items())))
                self.r.__dict__.update(khuon)
                self.r.so, self.r.step, self.lan_viet, self.de = None, lambda *a: None, 0, []
                self.va(ME, "thoi_cu_hua", side_effect=lambda rv: rv)
                self.dat_loi(loi3())
                self.assertEqual((self.dung(), self.cham()), (9, 3))


class GiuCau(Cong):
    """chặn việc giữ hết để qua. Lời 1 bản, xử lý thẳng bằng xet_xu_ly"""

    def xet(self, che, khai, moi=None, tt="nhan"):
        nar = self.dat_loi(mot_ban())
        NX._ghi(self.r.ep_dir, {"ket_qua": {}})
        self.goi = []

        def goi(ten, de):
            self.goi.append((ten, de))
            return {"nguoi_xem_ke_lai": ke_lai_dung(), "nguoi_xem_trong_tai": {"cau": [{"ma": x["ma"], "quyet": tt, "vi_sao": "đã xét"} for x in khai]}}.get(ten, phieu(2, 9, [(i, NN) for i in che])), "neon"
        NX.cham(self.r.ep_dir, nar, [1], goi)
        NX.ghi_vong(self.r.ep_dir, nar, [1])
        rows = NX.xet_xu_ly(self.r.ep_dir, nar, moi or nar, NX.chua_xu_ly(self.r.ep_dir, nar), khai, goi)
        NX.ghi_xu_ly(self.r.ep_dir, 1, rows)
        return nar, {x["ma"]: x for x in rows}

    def xin(self, *ma, ly_do=None):
        return [{"ma": m, "cach": "giu", "ly_do": ly_do or f"{LY_DO} ({m})"} for m in ma]

    def test_giu_co_ly_do_duoc_trong_tai_nhan_thi_qua_va_sep_doc_duoc(self):
        nar, x = self.xet([9], self.xin("C9"))
        self.assertEqual((x["C9"]["cach"], x["C9"]["trong_tai"]), ("giu", "đã xét"))
        self.assertTrue(NX.ket_luan(self.r.ep_dir, nar, 1).startswith("QUA"))
        md = "\n".join(NX.muc_md(self.r.ep_dir, nar))
        self.assertIn("**Câu bị chê nhưng giữ, kèm lý do:**", md)
        self.assertIn(LY_DO, md)

    def test_trong_tai_bac_hay_im_lang_thi_chua_xu_ly(self):
        for tt in ("bac", "", "có lẽ"):
            with self.subTest(tt):
                nar, x = self.xet([9], self.xin("C9"), tt=tt)
                self.assertEqual(x["C9"]["cach"], "chua")
                self.assertTrue(NX.ket_luan(self.r.ep_dir, nar, 1).startswith("CHƯA QUA"))

    def test_ly_do_ngan_dung_chung_hay_khong_ghi_thi_khong_toi_trong_tai(self):
        _, x = self.xet([9], self.xin("C9", ly_do="nghe ổn mà"))
        self.assertIn("quá ngắn", x["C9"]["trong_tai"])
        _, x = self.xet([3, 5, 6, 7, 8, 9], self.xin("C8", "C9", ly_do=LY_DO))
        self.assertEqual((x["C8"]["cach"], x["C9"]["cach"]), ("giu", "chua"))
        self.assertIn("dùng chung", x["C9"]["trong_tai"])
        _, x = self.xet([9], [])
        self.assertEqual((x["C9"]["cach"], "nguoi_xem_trong_tai" in [t for t, _ in self.goi]), ("chua", False))

    def test_giu_toi_da_mot_phan_ba(self):
        _, x = self.xet([3, 4, 5, 6, 7, 8], self.xin(*(f"C{i}" for i in range(3, 9))))
        self.assertEqual([m for m, r in x.items() if r["cach"] == "giu"], ["C3", "C4"])
        self.assertIn("quá 1/3", x["C8"]["trong_tai"])

    def test_hai_phien_cung_che_thi_khong_duoc_giu(self):
        self.che(THAN[0])
        self.khai = self.xin("C3")
        self.xu = lambda ten, de: {"cau": [{"ma": "C3", "quyet": "nhan", "vi_sao": "ừ"}]}
        self.assertEqual(self.dung(), 9)                                 # 3 phiên đọc 3 bản mở đầu đều chê câu 3 của thân
        self.assertNotIn("nguoi_xem_trong_tai", [t for t, _ in self.de])
        self.assertIn("CHƯA QUA", self.md())
        self.assertIn("3 phiên riêng biệt cùng chê câu này", self.opus.call_args[0][1])

    def test_da_giu_ma_phien_sau_che_lai_thi_het_duoc_giu(self):
        nar, x = self.xet([9], self.xin("C9"))
        moi = json.loads(json.dumps(nar))
        moi["parts"][-2]["cau"][0] = "Bạn tìm chiếc hộp vừa khít chậu cây."
        NX.cham(self.r.ep_dir, moi, [1], lambda ten, de: (ke_lai_dung() if ten == "nguoi_xem_ke_lai" else phieu(2, 9, [(9, VA)]), "neon"))
        self.assertIn("C9", NX.chua_xu_ly(self.r.ep_dir, moi))

    def test_doi_moi_dau_cau_van_la_cau_cu(self):
        moi = mot_ban()
        moi["parts"] = json.loads(json.dumps(moi["parts"]).replace(json.dumps(THAN[6])[1:-1], json.dumps(THAN[6].replace(".", "!"))[1:-1]))
        _, x = self.xet([9], [{"ma": "C9", "cach": "viet_lai", "thanh": THAN[6].replace(".", "!")}], moi)
        self.assertEqual(x["C9"]["cach"], "chua")


# lớp GiuCau mượn đồ nghề của Cong, không chạy lại các test của nó
for _t in [t for t in dir(Cong) if t.startswith("test_")]:
    setattr(GiuCau, _t, None)


class DuPhong(Nen):
    def test_het_gemini_sang_opus_phien_moi(self):
        r = Tap(self.tmp)
        r.so = DM.So(r.mk / "model_dung.jsonl")
        nar = mot_ban()
        nr.save(r.ep_dir, nar)
        self.va(neon.vh_paths, "out_root", return_value=self.tmp / "outputs")
        p = mock.patch("proc_slot.slot", lambda *a: contextlib.nullcontext())  # đừng xếp hàng sau các phiên Gemini thật trên máy
        p.start()
        self.addCleanup(p.stop)
        gem = self.va(neon, "run", return_value=(4, {"parsed": None, "stem": "x", "meta": {"loai_loi": DM.HET, "error_verbatim": "Individual quota reached"}}))
        opus = self.va(DM, "hoi", side_effect=[{"text": "", "parsed": d, "sec": 3, "usd": .05, "usage": {}, "id_that": "claude-opus-5-6", "workdir": "x"} for d in (phieu(8, 6), ke_lai_dung())])
        with contextlib.redirect_stdout(io.StringIO()):
            p = ME.goi_nguoi_xem(r, lambda goi: NX.cham(r.ep_dir, nar, [1], goi))[1]
        self.assertEqual((opus.call_count, p["model"]), (2, "opus"))
        self.assertEqual(gem.call_args[1]["model"], "gemini-4-neon-medium")
        self.assertEqual((opus.call_args[0][0].khoa, opus.call_args[0][4], opus.call_args[1]["web"]), ("opus", [], False))
        self.assertEqual((r.s["ai_calls"]["neon"], round(r.s["opus_cost_usd"], 2)), (0, .1))
        self.assertIn("Người chấm: Opus 5.6", "\n".join(NX.muc_md(r.ep_dir, nar)))
        self.assertIn("**DỰ PHÒNG**", "\n".join(DM.bang_md(r.so)))

    def test_het_ca_hai_thi_la_loi(self):
        r = Tap(self.tmp)
        nar = mot_ban()
        self.va(neon, "hoi_buoc", side_effect=DM.DungModel("nguoi_xem", [("Gemini Neon", "hết"), ("Opus 5.6", "hết")]))
        with self.assertRaises(NX.LoiCham) as c:
            ME.goi_nguoi_xem(r, lambda goi: NX.cham(r.ep_dir, nar, [1], goi))
        self.assertIn("bước 6c", str(c.exception))
        self.assertFalse(NX.doc(r.ep_dir)["ket_qua"])


class CauHinh(Nen):
    def test_muc_va_so_vong_sep_chot(self):
        self.assertEqual((BS["nguoi_xem"]["muc_qua"], BS["nguoi_xem"]["vong"], BS["nguoi_xem"]["giu_mot_tren"]), ({"B": 7}, 3, 3))
        self.assertEqual((DM.buoc_cfg("nguoi_xem")["thu_tu"], DM.muc("nguoi_xem")), (["neon", "opus"], "medium"))

    def test_vai_thu_hai_theo_khan_gia(self):
        mac = BS["nguoi_xem"]["vai_b_mac_dinh"]
        self.assertEqual(NX.vai_b(self.tmp), mac)
        for kg, dung in (({"mo_ta": "người trồng cây"}, "Người trồng cây, cũng đang lướt giải trí."), ("người gói hàng.", "Người gói hàng, cũng đang lướt giải trí."), ({"nhom": "quoc_te"}, mac), (None, mac)):
            (self.tmp / "research.json").write_text(json.dumps({"khan_gia": kg}), encoding="utf-8")
            self.assertEqual(NX.vai_b(self.tmp), dung)

    def test_cac_loi_dan_cung_mot_y(self):
        """người viết, C0 và người xem không được chỉ ngược nhau: hứa nằm trong chuyện, không hẹn suông, không úp mở giả"""
        self.assertIn("úp mở giả", NX.DE_BAI)
        self.assertIn("không thêm câu hẹn hay úp mở", ME.NGUOI_XEM_SUA)
        for x in (ME.CU_HUA, ME.CU_HUA_C0):
            self.assertRegex(x.lower(), "hẹn")
            self.assertRegex(x.lower(), "úp mở")


class TrangLo(Nen):
    def test_trang_duyet_loi_hien_diem_va_cau_yeu(self):
        r = Tap(self.tmp)
        nar = mot_ban()
        nr.save(r.ep_dir, nar)
        NX.cham(r.ep_dir, nar, [1], lambda t, de: (ke_lai_dung() if t == "nguoi_xem_ke_lai" else phieu(1, 5, [(9, VA)]), "neon"))
        self.va(MB, "ROOT", self.tmp)
        self.va(MB.vh_paths, "out_root", return_value=self.tmp / "outputs")
        b = MB.Batch("zz_lo_nx")
        b.s["episodes"] = [{"id": "zz_cay", "topic": "t", "plan": {}, "phase": "cho_duyet_loi"}]
        with contextlib.redirect_stdout(io.StringIO()):
            f = MB.gate_loi_page(b)
        h = f.read_text(encoding="utf-8")
        for x in ("Người xem thử: CHƯA QUA · 5/10", "Câu còn yếu, chưa xử lý", THAN[6]):
            self.assertIn(x, h)


del Nen  # lớp nền mượn của test khác, đừng chạy lại ở đây

if __name__ == "__main__":
    unittest.main()
