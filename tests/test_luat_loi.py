"""Luật viết lời Sếp chốt 23/12/2026: độ dài mới + ngoại lệ dài người viết tự khai, 4 chỗ trái ý, 6 cải thiện. Không mạng, không gọi Opus / Neon."""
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
import ai_style  # noqa: E402
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import ngoai_le as NL  # noqa: E402
import qa_safe  # noqa: E402
from bang_so import BS  # noqa: E402
from script_lint import lint_script  # noqa: E402

# bài minh hoạ Sếp khen đúng kiểu viết (không phải lời tập nào)
MAU = """Bán hàng cả năm chưa tới một tỷ, khỏi nộp thuế?
Đúng, nhưng bạn vẫn còn một việc phải làm.
Đó là báo doanh thu cả năm cho cơ quan thuế.
Báo thôi nhé, không phải đóng thêm đồng nào.
Hạn chót là ba mươi mốt tháng một tới đây.
Đầu tiên, bạn gom tiền bán hàng của cả năm.
Bán trên Shopee, trên Facebook hay ở nhà, cộng hết.
Tiền hoa hồng giới thiệu sản phẩm cũng phải tính.
Bạn bán Shopee ba trăm triệu, Facebook hai trăm triệu.
Thêm hoa hồng năm mươi triệu nữa.
Vậy con số cần báo là năm trăm năm mươi triệu.
Xong thì mở ứng dụng eTax Mobile trên điện thoại.
Bạn điền con số đó vào mẫu thông báo doanh thu.
Nhớ lưu lại bản đã gửi, sau này cần còn có.
Làm sớm đi, đừng để sát ngày mới mở máy.
Vừa bán Shopee vừa nhận tiền nước ngoài thì tính thế nào?
Mỗi người một kiểu, vào nhóm ở bình luận hỏi nhé.
Trong đó có cao thủ chỉ cho từng trường hợp.""".splitlines()
LY_DO = {"thoiLuong": [45, 120], "lyDo": "Cắt bước ba thì người xem nộp thiếu mẫu"}
CAU = "Bạn mở kênh rồi đăng một video mỗi tuần để người xem nhớ."  # 13 từ


def loi(cau, **kw):
    return {"parts": [{"part": "hook", "cau": cau[:2]}, {"part": "than", "cau": cau[2:-2]}, {"part": "cta", "cau": cau[-2:]}], **kw}


def chay(d, v6=True):
    return types.SimpleNamespace(id="zz", v6=v6, ep_dir=Path(d), ep_json=Path(d) / "episode.json", s={"topic": "x"})


def lint(nar, v6=True):
    with tempfile.TemporaryDirectory() as d, mock.patch.object(ME, "_loi_moi_cu", return_value={}):
        return ME.narration_lint(chay(d, v6), nar)


def nang(ds):
    return [e for e in ds if not e.startswith("cảnh báo")]


VUA = "Bạn mở kênh rồi đăng một video cho người xem."  # 10 từ


class DoDai(unittest.TestCase):
    def test_so_o_mot_noi(self):
        self.assertEqual(NL.CU, ((BS["video"]["dai_min"], BS["video"]["dai_max"]), (7, 12), 14, (15, 20), False))
        prof = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))
        self.assertEqual((prof["target_min_sec"], prof["target_max_sec"]), NL.CU.dai)
        import dry_check
        self.assertEqual((dry_check.MIN_SEC, dry_check.MAX_SEC), NL.CU.dai)
        self.assertEqual(ME.CAP_USD, float(os.environ.get("VH_CAP_USD") or "inf"))  # Sếp bỏ trần tiền 24/12/2026

    def test_bai_mau_qua_lint(self):
        self.assertEqual(lint(loi(MAU, giu=[8])), [])
        r = lint_script("\n".join(MAU))
        self.assertEqual((r["verdict"], ai_style.scan(MAU)), ("PASS", []))

    def test_20_cau_khong_bi_nhac(self):
        self.assertFalse([e for e in lint(loi([VUA] * 20)) if "câu (chuẩn" in e or "độ dài" in e])
        self.assertTrue(any("21 câu (chuẩn 15–20)" in e for e in lint(loi([VUA] * 21))))

    def test_khai_ly_do(self):
        dai = loi([VUA] * 40)                                    # ước ~104 s
        self.assertTrue(any("ngoài 45–60 s" in e for e in nang(lint(dai))))
        self.assertEqual(nang(lint({**dai, "ngoaiLe": LY_DO})), [])
        self.assertTrue(any("ngoài 45–60 s" in e for e in nang(lint({**dai, "ngoaiLe": LY_DO}, v6=False))))
        t = " | ".join(nang(lint(loi([VUA] * 46, ngoaiLe=LY_DO))))  # ước ~119 s: video chưa quá 120 nhưng lời ước quá 115
        self.assertIn("ngoài 45–115 s", t)
        self.assertIn("câu ngoài 7–12 từ", " | ".join(nang(lint(loi([CAU] + [VUA] * 39, ngoaiLe=LY_DO)))))

    def test_khai_sai_thi_khong_ap(self):
        for x in ({"lyDo": " "}, {"lyDo": 5}, {**LY_DO, "thoiLuong": [45, 121]}, {**LY_DO, "thoiLuong": [30, 100]}, {**LY_DO, "thoiLuong": "120"},
                  {**LY_DO, "tiengMoiCau": [5, 25]}, {**LY_DO, "soCau": 40}, {**LY_DO, "choPhep": {}}):
            self.assertEqual(NL.khoang({"ngoaiLe": x}, True), NL.CU, x)
        self.assertEqual(NL.khoang({"ngoaiLe": {"lyDo": "x"}}, True).dai, (45, 120))

    def test_cho_phep_rieng_van_dung_nhu_cu(self):
        k = NL.khoang({"khuon": "v6", "ngoaiLe": {"thoiLuong": [45, 125], "tiengMoiCau": [5, 25], "soCau": [30, 30],
                                                  "choPhep": {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "được"}}})
        self.assertEqual((k.dai, k.uoc, k.tieng, k.khai), ((45, 125), (45, 125), (5, 25), True))

    def test_cong_dung_va_qa_theo_ly_do(self):
        d = ROOT / "examples" / "mau_v6_dong_goi"
        ep, C = (json.loads((d / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
        for nl, dur, dat in ((None, 63, False), (LY_DO, 119, True), (LY_DO, 121, False)):
            e = {**ep, **({"ngoaiLe": nl} if nl else {})}
            k6, mix = K.ghep(e, C, K._caps_gia(e))
            k6["dur"] = dur
            self.assertEqual(not [x for x in K.soat(k6, mix) if x.startswith("video ")], dat)
            lo, hi = qa_safe.khung_dai(e)
            self.assertEqual(lo <= dur <= hi, dat)

    def test_narration_md_hien_ly_do(self):
        md = nr.to_md({"id": "zz", **loi([VUA] * 40, ngoaiLe=LY_DO)}, {"v6": True, "est_sec": 104.0})
        for x in ("DÀI HƠN KHUÔN", "104.0 s", LY_DO["lyDo"], "duyệt luôn độ dài"):
            self.assertIn(x, md)
        self.assertNotIn("DÀI HƠN KHUÔN", nr.to_md({"id": "zz", **loi(MAU)}, {"v6": True}))

    def test_opus_chi_khai_duoc_ly_do(self):
        with tempfile.TemporaryDirectory() as d:
            r = chay(d)
            def tra(nl):
                return mock.patch.object(ME, "call_opus", return_value=(True, json.dumps(loi([VUA] * 5, ngoaiLe=nl), ensure_ascii=False)))
            with tra({**LY_DO, "ghiChu": "x"}):
                self.assertEqual(ME.opus_narration(r, "t", "n")["ngoaiLe"], LY_DO)
                self.assertNotIn("ngoaiLe", ME.opus_narration(chay(d, False), "t", "n"))
            with tra({**LY_DO, "thoiLuong": [45, 300]}):
                self.assertNotIn("ngoaiLe", ME.opus_narration(r, "t", "n"))

    def test_c0_va_cham_biet_tap_dai(self):
        t = NL.ghi_chu(NL.khoang({"ngoaiLe": LY_DO}, True))
        for x in (LY_DO["lyDo"], "115 giây", "tách tập", "20–25 giây"):
            self.assertIn(x, t)


class LoiNhac(unittest.TestCase):
    def setUp(self):
        self.viet = ME.NARRATION_HEAD + ME.WRITING_RULES + ME.hooks_excerpt() + ME.NARRATION_TAIL + ME.NARRATION_WRITE
        self.moi = {"viết": self.viet, "kịch bản": ME.WRITER_STATIC, "C0": ME.C0_FORMAT, "văn phong": ai_style.PROMPT}

    def test_khong_con_luat_cu(self):
        for ten, t in self.moi.items():
            self.assertNotRegex(t, r"<<\w+>>", ten)
            self.assertNotRegex(t, r"miễn phí về thuế|15–17|~50 giây|theo Mỹ|LUÔN là câu hỏi|luôn là CÂU HỎI|câu hỏi người mới thắc mắc", ten)
            self.assertNotRegex(t, r"KHÔNG (lấy )?ví dụ Shopee", ten)
            self.assertNotRegex(t, r'"Ví dụ:", "Nhưng"', ten)

    def test_luat_moi_co_mat(self):
        for x in ("15–20 câu", "7–12 từ", "10–12 từ", "115 giây", "32 câu cho 90 giây", "44 câu cho 120 giây", "tách tập", "cao thủ", "đề xuất hay đã áp dụng",
                  "KHÔNG làm tròn", "trường hợp riêng", "TikTok Shop Việt Nam", '"lyDo"'):
            self.assertIn(x, self.viet, x)
        for x in ("như thể ĐÃ áp dụng", "KHÔNG bắt buộc là câu hỏi", "RIÊNG chủ đề này", "SẾP ĐÃ DUYỆT", "KHÔNG đòi phải nhắc thuế"):
            self.assertIn(x, ME.C0_FORMAT, x)

    def test_nhung(self):
        self.assertEqual(ai_style.scan(["Nhưng tiền về tới bạn thì còn ít hơn."]), [])
        ba = MAU[:2] + ["Nhưng bạn vẫn phải báo cho cơ quan thuế."] * 2 + MAU[4:]
        self.assertTrue(any("«nhưng» lặp nhiều (câu 2, 3, 4)" in e for e in lint(loi(ba))))

    def test_tai_lieu(self):
        for f in ("DNA.md", "LUONG_MOT_LENH.md"):
            t = (ROOT / "docs" / f).read_text(encoding="utf-8")
            self.assertNotRegex(t, r"JNT liếc|15–17 câu|Không lấy ví dụ Shopee|không Shopee/TikTok Shop VN|Hook là câu người mới thắc mắc", f)
            self.assertIn("lyDo", t, f)
        self.assertRegex((ROOT / "docs" / "DNA.md").read_text(encoding="utf-8"), r"\*\*15–20 câu\*\*")
        self.assertTrue(re.search(r"X7 .*ngoaiLe", (ROOT / "docs" / "RUBRIC_CHECKER.md").read_text(encoding="utf-8")))


class LoiSepDuyet(unittest.TestCase):
    def test_cau_da_duyet(self):
        with tempfile.TemporaryDirectory() as d:
            nar = loi(MAU)
            self.assertEqual(nr.da_duyet(Path(d), nar), [])
            (Path(d) / "narration.lock.void-20261223-100000.json").write_text(json.dumps({"cau": MAU[:3]}), encoding="utf-8")
            self.assertEqual(nr.da_duyet(Path(d), nar), [1, 2, 3])
        self.assertIn("câu 1, 2, 3", ME.cau_da_duyet([1, 2, 3]))
        self.assertEqual(ME.cau_da_duyet([]), "")

    def test_c0_chan_o_cau_da_duyet_thi_bao(self):
        dat = {"cong": {g: {"dat": True} for g in ME.LOI_GATES}, "bon_diem": {k: {"ok": True} for k in ME.BON_DIEM}}
        rv = {**dat, "sentences": [{"n": 2, "ok": False}, {"n": 3, "ok": True}]}
        self.assertTrue(ME.c0_loi_o_cau_duyet(rv, [1, 2]))
        self.assertFalse(ME.c0_loi_o_cau_duyet(rv, [1]))
        self.assertFalse(ME.c0_loi_o_cau_duyet({**rv, "cong": {**dat["cong"], "G4": {"dat": False}}}, [1, 2]))  # không rõ câu nào: sửa như thường
        self.assertFalse(ME.c0_loi_o_cau_duyet({**dat, "sentences": []}, [1, 2]))

    def test_loi_moi_khac_tap_truoc(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ME, "_loi_moi_cu", return_value={"tap_cu": ["Mỗi người một kiểu, vào nhóm ở bình luận hỏi nhé!"]}):
            e = ME.trung_loi_moi(chay(d), loi(MAU))
            self.assertEqual(len(e), 1)
            self.assertFalse(e[0].startswith("cảnh báo"))
            with mock.patch.object(nr, "lock_valid", return_value={"sha": "x"}):
                self.assertTrue(ME.trung_loi_moi(chay(d), loi(MAU))[0].startswith("cảnh báo"))


if __name__ == "__main__":
    unittest.main()
