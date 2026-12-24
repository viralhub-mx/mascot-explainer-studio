"""Cổng đóng vai người xem trên lời (Sếp chốt 24/12/2026). Không mạng, không gọi model thật. Nội dung bịa, trung tính, không phải tập nào."""
import contextlib
import io
import json
import os
import sys
import tempfile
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
from test_7_cho_2412 import BAN, Nen, Tap, loi3, tra_c0  # noqa: E402


BAO_CAO = ME.write_report


def phieu(a=2, b=7, **sua) -> dict:
    """câu trả lời của người chấm; mặc định vừa đủ qua: B đúng mức 7, A chê. Điểm dưới 7 thì vai đó lướt, bỏ ở câu 4"""
    def vai(d):
        het = isinstance(d, (int, float)) and d >= 7
        return {"sau_cau_2": "DỪNG" if het else "LƯỚT", "nghi_gi": "hộp gì đây", "xem_het": het, "bo_o_cau": None if het else 4, "vi_sao": "kể dài dòng",
                "cau_muon_luot": [4], "cau_giu_lai": [1], "nho_gi": "hộp vừa", "gui_cho_ai": "không", "diem": d}
    return {"vai": {"A": vai(a), "B": vai(b)}, "kho_hieu": [], "nen_sua": [{"cau": i, "van_de": f"lỗi {i}", "de_xuat": f"sửa {i}"} for i in (1, 4, 9)], **sua}


def mot_ban() -> dict:
    d = loi3()
    d.pop("mo_dau")
    return d


class Cong(Nen):
    """cả bước lời, chỉ giả người viết, C0, đối chiếu và người chấm"""

    def setUp(self):
        super().setUp()
        self.r = Tap(self.tmp)
        self.r.so = DM.So(self.r.mk / "model_dung.jsonl")
        self.r.step = lambda ten, giay, ghi="": self.r.s["steps"].append({"step": ten, "sec": giay, "note": ghi})
        self.va(ME, "write_report")
        self.va(ME, "narration_style", side_effect=lambda r, nar: nar)
        self.va(DC, "tra", side_effect=lambda nar, can, *a: ({m["khoa"]: [{"ket_qua": "khong_can", "khang_dinh": "", "thuc_te": "", "link": ""}] for m in can}, {"sec": 1, "usd": 0.1}))
        self.lan_viet = 0
        self.opus = self.va(ME, "call_opus", side_effect=self.viet)
        self.c0 = self.va(ME, "neon_call", side_effect=self.soat)
        self.de = []                      # (tên, đề bài) từng phiên người xem
        self.tra = lambda ten, de: phieu()
        self.va(neon, "hoi_buoc", side_effect=self.hoi)

    def viet(self, *a, **k):
        """mỗi lần sửa đổi 1 câu thân bài, nên lời là lời mới"""
        d = loi3()
        d["parts"][1]["cau"][4] = f"Bọc kín mặt chậu {['một', 'hai', 'ba', 'bốn', 'năm'][self.lan_viet]} lớp để đất không đổ."
        self.lan_viet += 1
        return True, json.dumps(ME._de_sua(d), ensure_ascii=False)

    def soat(self, r, name, p, f, **k):
        nar = nr.load(r.ep_dir)
        v = tra_c0(nar)
        if not nr.cac_ban(nar):
            v.pop("mo_dau")
        return {"parsed": v, "stem": str(self.tmp / name), "seconds": 1}

    def hoi(self, step, ep_id, ten, de, files, khi_xong=None, **k):
        self.assertEqual((step, files), ("nguoi_xem", []))
        self.de.append((ten, de))
        kq = {"parsed": self.tra(ten, de), "sec": 1, "model": "neon"}
        khi_xong(DM.model("neon"), kq)
        return kq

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

    # ---- qua
    def test_qua_thi_trinh_va_hien_diem(self):
        self.assertEqual(self.dung(), 9)
        self.assertEqual(sorted(t for t, _ in self.de), ["nguoi_xem_b1", "nguoi_xem_b2", "nguoi_xem_b3"])
        self.assertEqual((self.c0.call_count, self.r.s["ai_calls"]["neon"]), (1, 3))
        md = self.md()
        self.assertIn("**CHỜ SẾP DUYỆT", md.replace("Trạng thái:** ", "**"))
        self.assertEqual(md.count("Người xem: **B 7/10: QUA (A 2/10, góp ý)**"), 3)
        self.assertIn("## Cổng người xem", md)
        with contextlib.redirect_stdout(io.StringIO()):
            BAO_CAO(self.r)
        bc = (self.r.mk / "BAO_CAO.md").read_text(encoding="utf-8")
        self.assertIn("## Cổng người xem", bc)
        self.assertIn("vòng 1: bản 1 B 7/10: QUA (A 2/10, góp ý)", bc)

    def test_moi_ban_mot_phien_khong_biet_ban_khac_khong_thay_diem_cu(self):
        lan = []

        def tra(ten, de):
            lan.append(1)
            return phieu(4, 4) if len(lan) <= 3 else phieu()
        self.tra = tra
        self.assertEqual(self.dung(), 9)
        self.assertEqual(len(self.de), 6)
        for ten, de in self.de:
            i = int(ten[-1]) - 1
            self.assertIn("1. " + BAN[i]["cau"][0], de)
            for k in {0, 1, 2} - {i}:
                self.assertNotIn(BAN[k]["cau"][0], de)
            for x in ("kể dài dòng", "4/10", "C0", "bản mở đầu", "gói chậu cây", "zz_cay"):
                self.assertNotIn(x, de)

    def test_mot_ban_qua_la_trinh_ban_truot_ghi_ro_diem(self):
        self.tra = lambda ten, de: phieu() if ten.endswith("3") else phieu(10, 6.5)
        self.assertEqual((self.dung(), self.opus.call_count), (9, 1))
        md = self.md()
        self.assertEqual(md.count("Người xem: **B 6,5/10: TRƯỢT (A 10/10, góp ý)**"), 2)
        self.assertRegex(md, r"\*\*Bản 3\*\*[^\n]*KHUYÊN DÙNG")          # C0 khuyên bản 2, nhưng chỉ bản 3 qua cổng người xem
        ok, msg = nr.approve(self.r.ep_dir, "Sếp", 1)                    # Sếp vẫn được chọn bản trượt
        self.assertTrue(ok, msg)
        self.assertIn("B 6,5/10: TRƯỢT", msg)

    # ---- trượt
    def test_khan_gia_duoi_7_thi_sua_roi_chay_lai_c0_va_cong(self):
        self.tra = lambda ten, de: phieu(10, 6) if "chậu một lớp" in de else phieu()
        self.assertEqual(self.dung(), 9)
        self.assertEqual((self.opus.call_count, self.c0.call_count, len(self.de)), (2, 2, 6))
        viec = self.opus.call_args[0][1]
        for x in ("B 6/10: TRƯỢT (A 10/10, góp ý)", "LƯỚT", "bỏ ở câu 4: kể dài dòng", "Nên sửa câu 9: lỗi 9 → sửa 9", "từ 7/10", "ưu tiên nhận xét của vai B"):
            self.assertIn(x, viec)
        self.assertLess(viec.index("- Vai B"), viec.index("- Vai A"))
        self.assertIn("- vòng 1: bản 1 B 6/10: TRƯỢT (A 10/10, góp ý)", self.md())
        self.assertIn("- vòng 2: bản 1 B 7/10: QUA (A 2/10, góp ý)", self.md())

    def test_chi_xet_diem_khan_gia(self):
        """lướt, bỏ giữa chừng, vai giải trí 0 điểm: vẫn qua, vẫn ghi ra cho Sếp đọc"""
        p = phieu(0, 7)
        p["vai"]["B"].update(sau_cau_2="LƯỚT", xem_het=False, bo_o_cau=12)
        self.assertTrue(NX.qua(NX.doc_phieu(p, 17)))
        self.assertFalse(NX.qua(NX.doc_phieu(phieu(10, 6.9), 17)))
        self.tra = lambda ten, de: p
        self.assertEqual((self.dung(), self.opus.call_count), (9, 1))
        self.assertIn("| B | 7 | LƯỚT | bỏ ở câu 12 |", self.md())
        self.assertIn("| A (góp ý) | 0 | LƯỚT | bỏ ở câu 4 |", self.md())

    def test_gop_y_rieng_cua_vai_giai_tri_xep_cuoi(self):
        p = NX.doc_phieu(phieu(1, 5, nen_sua=[{"cau": 2, "vai": "A", "van_de": "khô", "de_xuat": "pha trò"}, {"cau": 5, "vai": "B", "van_de": "thiếu số", "de_xuat": "thêm số"}]), 17)
        nx = NX.nhan_xet({1: p}, True)
        self.assertLess(nx.index("Nên sửa câu 5"), nx.index("Tham khảo (vai A) câu 2"))

    def test_phieu_cu_tinh_lai_theo_muc_moi_khong_goi_model(self):
        """phiếu chấm từ lúc mức còn khác (nen_sua chưa ghi vai): cùng lời đó giờ qua, không hỏi lại"""
        self.tra = lambda ten, de: phieu(1, 6)
        self.assertEqual(self.dung(), 14)
        n = len(self.de), self.opus.call_count, self.c0.call_count
        d = NX.doc(self.r.ep_dir)
        for x in d["ket_qua"].values():
            x["vai"]["B"]["diem"] = 7.0
            for s in x["nen_sua"]:
                s.pop("vai")
        NX._ghi(self.r.ep_dir, d)
        self.assertEqual(self.dung(), 9)
        self.assertEqual((len(self.de), self.opus.call_count), n[:2])
        self.assertIn("B 7/10: QUA (A 1/10, góp ý)", self.md())
        self.assertNotIn("TRƯỢT", self.md())

    def test_het_vong_thi_dung_bao_diem_tung_vong(self):
        self.tra = lambda ten, de: phieu(9, 5 if "chậu một lớp" in de else 6 if "chậu hai lớp" in de else 6.5)
        self.assertEqual(self.dung(), 14)
        self.assertEqual((len(self.de), self.opus.call_count, self.c0.call_count), (3 * NX.SO_VONG, NX.SO_VONG, NX.SO_VONG))
        for x in ("vòng 1: bản 1 B 5/10", "vòng 2: bản 1 B 6/10", "vòng 3: bản 1 B 6,5/10"):
            self.assertIn(x, self.md())
            self.assertIn(x, self.chu.getvalue())
        self.assertEqual(len(list(self.r.mk.glob("loi_nguoi_xem_dot1_vong*.json"))), 3)
        n = len(self.de), self.opus.call_count, self.c0.call_count
        self.assertEqual(self.dung(), 14)                                # --resume: không chấm lại, không sửa thêm, vẫn còn đủ điểm
        self.assertEqual((len(self.de), self.opus.call_count, self.c0.call_count), n)
        self.assertIn("vòng 1: bản 1 B 5/10", self.md())
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])             # Sếp có quyền dùng lời trượt

    def test_sep_sua_lai_thi_tinh_vong_tu_dau(self):
        self.tra = lambda ten, de: phieu(5, 5)
        self.dung()
        f = self.r.ep_dir / "narration.md"
        i = self.md().index(nr.MD_BEGIN)
        f.write_text(self.md()[:i] + self.md()[i:].replace("Lắc thử hộp, không nghe tiếng gì là đạt rồi.", "Bạn lắc thử hộp, im re là đạt rồi đấy."), encoding="utf-8")
        self.tra = lambda ten, de: phieu()
        self.assertEqual(self.dung(), 9)
        self.assertIn("đợt 2, vòng 1:", self.md())
        self.assertIn("đợt 1, vòng 3:", self.md())

    def test_nguoi_viet_tra_lai_y_loi_cu_thi_dung_khong_quay_vong(self):
        self.opus.side_effect = lambda *a, **k: (True, json.dumps(ME._de_sua(loi3()), ensure_ascii=False))
        self.tra = lambda ten, de: phieu(5, 5)
        self.assertEqual((self.dung(), len(self.de), self.opus.call_count), (14, 3, 2))

    # ---- lời Sếp giữ
    def test_loi_da_khoa_chi_ghi_nhan_xet(self):
        nar = self.dat_loi(mot_ban())
        (self.r.ep_dir / "narration.lock.json").write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": nr.sentences(nar), "approved_by": "Sếp", "approved_at": "x"}), encoding="utf-8")
        self.tra = lambda ten, de: phieu(3, 4)
        with contextlib.redirect_stdout(io.StringIO()):
            ME.narration_step(self.r)                                    # không dừng
            ME.narration_step(self.r)
        self.assertEqual((len(self.de), self.opus.call_count, self.c0.call_count), (1, 0, 0))
        self.assertEqual(nr.load(self.r.ep_dir)["parts"], nar["parts"])
        self.assertTrue(nr.lock_valid(self.r.ep_dir))
        self.assertIn("B 4/10: TRƯỢT (A 3/10, góp ý)", self.md())
        self.assertIn("ĐÃ KHOÁ", self.md())

    def test_loi_da_khoa_cham_loi_van_di_tiep(self):
        nar = self.dat_loi(mot_ban())
        (self.r.ep_dir / "narration.lock.json").write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": nr.sentences(nar)}), encoding="utf-8")
        self.tra = lambda ten, de: {}
        with contextlib.redirect_stdout(io.StringIO()):
            ME.narration_step(self.r)

    def test_sep_dan_giu_nguyen_van(self):
        nar = self.dat_loi({**mot_ban(), nr.GIU: "cứ để y lời này"})
        self.tra = lambda ten, de: phieu(3, 4)
        self.assertEqual((self.dung(), self.opus.call_count, len(self.de)), (9, 0, 1))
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
        nar = self.dat_loi({**mot_ban(), "sep_viet": ["Đất trong chậu phải ẩm nhẹ, không để ướt sũng."]})
        doi = json.loads(json.dumps(nar))
        doi["parts"][1]["cau"][3] = "Đất trong chậu chỉ cần ẩm nhẹ thôi nhé."
        self.opus.side_effect = lambda *a, **k: (True, json.dumps(doi, ensure_ascii=False))
        self.tra = lambda ten, de: phieu(5, 5)
        self.assertEqual(self.dung(), 14)
        self.assertEqual(nr.load(self.r.ep_dir)["parts"], nar["parts"])

    # ---- lỗi và kết quả đã lưu
    def test_thieu_diem_la_loi_khong_phai_qua(self):
        hong = phieu()
        del hong["vai"]["B"]["diem"]
        self.tra = lambda ten, de: hong if ten.endswith("2") else phieu()
        self.assertEqual((self.dung(), self.opus.call_count), (6, 1))
        self.assertIn("vai B (khán giả của tập) không có điểm", self.chu.getvalue())
        self.assertIn("CHƯA CHẤM ĐƯỢC", self.md())
        self.tra, n = lambda ten, de: phieu(), len(self.de)
        self.assertEqual(self.dung(), 9)
        self.assertEqual([t for t, _ in self.de[n:]], ["nguoi_xem_b2"])  # --resume chỉ hỏi lại bản lỗi

    def test_doc_phieu_hong(self):
        p = phieu()
        for d in (None, [], {}, {"vai": "x"}, {"vai": {"A": p["vai"]["A"]}}, *({**p, "vai": {**p["vai"], "B": {**p["vai"]["B"], "diem": x}}} for x in ("9", True, 11, None))):
            with self.subTest(d=str(d)[:60]), self.assertRaises(NX.LoiCham):
                NX.doc_phieu(d, 17)

    def test_thieu_phan_vai_giai_tri_thi_ghi_ro_khong_chan(self):
        for a in (None, "x", {}, {"diem": "chín"}):
            with self.subTest(a=a):
                p = phieu()
                p["vai"]["A"] = a
                self.assertTrue(NX.qua(NX.doc_phieu(p, 17)))
        del p["vai"]["A"]
        self.tra = lambda ten, de: p
        self.assertEqual((self.dung(), self.opus.call_count), (9, 1))
        self.assertIn("B 7/10: QUA (A thiếu điểm, góp ý)", self.md())
        self.assertIn("| A (góp ý) | **thiếu** |", self.md())
        self.assertIn("người lướt giải trí, chỉ tham khảo: không có nhận xét", NX.nhan_xet({1: NX.doc_phieu(p, 17)}, True))

    def test_thieu_chi_tiet_khac_thi_ghi_khong_ro(self):
        p = phieu(nen_sua=None)
        p["vai"]["B"].update(sau_cau_2="chưa biết", xem_het=False, bo_o_cau=99)
        self.tra = lambda ten, de: p
        self.assertEqual(self.dung(), 9)
        self.assertIn("| B | 7 | không rõ | bỏ ở câu (không rõ) |", self.md())
        self.assertIn("Người chấm không nêu.", self.md())

    def test_cung_chu_thi_dung_ket_qua_da_luu(self):
        self.dung()
        n = len(self.de)
        self.tra = lambda ten, de: phieu(1, 1)
        self.assertEqual((self.dung(), len(self.de)), (9, n))
        nar = nr.load(self.r.ep_dir)
        with self.assertRaises(AssertionError):                          # đổi vai thứ hai thì là đề bài khác
            (self.r.ep_dir / "research.json").write_text('{"khan_gia": {"mo_ta": "người trồng cây"}}', encoding="utf-8")
            self.assertTrue(all(NX.tra_cuu(self.r.ep_dir, nar).values()))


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
        opus = self.va(DM, "hoi", return_value={"text": "", "parsed": phieu(8, 6), "sec": 3, "usd": .05, "usage": {}, "id_that": "claude-opus-5-6", "workdir": "x"})
        with contextlib.redirect_stdout(io.StringIO()):
            p = ME.goi_nguoi_xem(r, [1], nar)[1]
        self.assertEqual((gem.call_count, opus.call_count, p["model"]), (1, 1, "opus"))
        self.assertEqual(gem.call_args[1]["model"], "gemini-4-neon-medium")
        self.assertEqual((opus.call_args[0][0].khoa, opus.call_args[0][4], opus.call_args[1]["web"]), ("opus", [], False))
        self.assertEqual((r.s["ai_calls"]["neon"], r.s["opus_cost_usd"]), (0, .05))
        self.assertIn("người chấm: Opus 5.6", "\n".join(NX.muc_md(r.ep_dir, nar)))
        self.assertIn("**DỰ PHÒNG**", "\n".join(DM.bang_md(r.so)))

    def test_het_ca_hai_thi_la_loi(self):
        r = Tap(self.tmp)
        nar = mot_ban()
        self.va(neon, "hoi_buoc", side_effect=DM.DungModel("nguoi_xem", [("Gemini Neon", "hết"), ("Opus 5.6", "hết")]))
        with self.assertRaises(NX.LoiCham) as c:
            ME.goi_nguoi_xem(r, [1], nar)
        self.assertIn("bước 6c", str(c.exception))
        self.assertFalse((r.ep_dir / "nguoi_xem.json").exists() and NX.doc(r.ep_dir)["ket_qua"])


class CauHinh(Nen):
    def test_muc_va_so_vong_sep_chot(self):
        self.assertEqual((BS["nguoi_xem"]["muc_qua"], BS["nguoi_xem"]["vong"]), ({"B": 7}, 3))
        b = DM.buoc_cfg("nguoi_xem")
        self.assertEqual((b["thu_tu"], DM.muc("nguoi_xem")), (["neon", "opus"], "medium"))

    def test_vai_thu_hai_theo_khan_gia(self):
        self.assertEqual(NX.vai_b(self.tmp), BS["nguoi_xem"]["vai_b_mac_dinh"])
        for kg, dung in (({"mo_ta": "người trồng cây"}, "Người trồng cây, cũng đang lướt giải trí."), ("người gói hàng.", "Người gói hàng, cũng đang lướt giải trí."),
                         ({"nhom": "quoc_te"}, BS["nguoi_xem"]["vai_b_mac_dinh"]), (None, BS["nguoi_xem"]["vai_b_mac_dinh"])):
            (self.tmp / "research.json").write_text(json.dumps({"khan_gia": kg}), encoding="utf-8")
            self.assertEqual(NX.vai_b(self.tmp), dung)

    def test_lo_nhieu_tap_tap_truot_chi_khoa_khi_goi_dich_danh(self):
        self.va(MB.vh_paths, "out_root", return_value=self.tmp / "outputs")
        b = MB.Batch("zz_lo_nx")
        b.s["episodes"] = [{"id": "zz_cay", "topic": "t", "plan": {}, "phase": "truot_nguoi_xem"}]
        chay = self.va(MB, "run_logged", return_value=(0, 1))
        with contextlib.redirect_stdout(io.StringIO()):
            MB.approve_all(b, None, "Sếp")
            self.assertEqual(chay.call_count, 0)
            MB.approve_all(b, {"zz_cay"}, "Sếp")
        self.assertEqual((chay.call_count, b.s["episodes"][0]["phase"]), (1, "loi_khoa"))


del Nen  # lớp nền mượn của test khác, đừng chạy lại ở đây

if __name__ == "__main__":
    unittest.main()
