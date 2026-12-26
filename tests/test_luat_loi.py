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
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import ngoai_le as NL  # noqa: E402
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
        self.assertEqual(NL.CU, ((BS["video"]["dai_min"], BS["video"]["dai_tran"]), (7, 12), 14, None, False))
        self.assertEqual((NL.UU_TIEN, NL.TRAN), ((45, 60), 120))
        prof = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))
        self.assertEqual((prof["target_min_sec"], prof["target_max_sec"]), NL.UU_TIEN)  # không cổng nào còn đọc hai số này
        self.assertEqual(ME.CAP_USD, float(os.environ.get("VH_CAP_USD") or "inf"))  # Sếp bỏ trần tiền 24/12/2026

    def test_bai_mau_qua_lint(self):
        self.assertEqual(lint(loi(MAU, giu=[8])), [])
        r = lint_script("\n".join(MAU))
        self.assertEqual((r["verdict"], ai_style.scan(MAU)), ("PASS", []))

    def test_20_cau_khong_bi_nhac(self):
        self.assertFalse([e for e in lint(loi([VUA] * 20)) if "câu (chuẩn" in e or "độ dài" in e])
        self.assertTrue(any("21 câu (chuẩn 15–20)" in e for e in lint(loi([VUA] * 21))))

    def test_dai_hon_60_giay_khong_phai_khai(self):
        dai = loi([VUA] * 40)                                    # ước ~104 s
        for v6 in (True, False):
            e = lint(dai, v6)
            self.assertEqual(nang(e), [])
            self.assertTrue(any("dài hơn mức ưu tiên 45–60 s" in x for x in e))
        self.assertTrue(any("sát trần 120 s" in x for x in lint(loi([VUA] * 45))))        # ước ~117 s: nhắc, không chặn
        self.assertEqual(nang(lint(loi([VUA] * 45))), [])
        self.assertIn("ngoài khung từ 45 tới dưới 120 s", " | ".join(nang(lint(loi([VUA] * 47)))))  # ước ~122 s
        self.assertIn("câu ngoài 7–12 từ", " | ".join(nang(lint(loi([CAU] + [VUA] * 39)))))

    def test_khai_kieu_cu_van_doc_duoc_va_theo_luat_chung(self):
        for x in (LY_DO, {"lyDo": "x"}, {**LY_DO, "thoiLuong": [45, 90]}, {**LY_DO, "thoiLuong": [45, 121]}, {**LY_DO, "soCau": [10, 60]}):
            d = {"khuon": "v6", "ngoaiLe": x}
            self.assertEqual(NL.khoang(d), NL.CU, x)
            self.assertIn("không còn cần", NL.nhac(d)[0])
        self.assertEqual(nang(lint(loi([VUA] * 40, ngoaiLe=LY_DO))), [])
        self.assertIn("dưới 120", " | ".join(nang(lint(loi([VUA] * 47, ngoaiLe={**LY_DO, "thoiLuong": [45, 130]})))))  # không có choPhep thì không vượt trần được

    def test_cho_phep_rieng_van_dung_nhu_cu(self):
        cp = {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "được"}
        k = NL.khoang({"khuon": "v6", "ngoaiLe": {"thoiLuong": [45, 125], "tiengMoiCau": [5, 25], "soCau": [30, 30], "choPhep": cp}})
        self.assertEqual((k.dai, k.tieng, k.khai), ((45, 125), (5, 25), True))
        self.assertEqual([NL.trong(x, k.dai) for x in (120, 125, 125.1)], [True, True, False])
        self.assertEqual(NL.khoang({"khuon": "v6", "ngoaiLe": {"thoiLuong": [45, 90], "choPhep": cp}}).dai, (45, 120))  # lời cho phép cũ không siết luật mới

    def test_narration_md(self):
        md = nr.to_md({"id": "zz", **loi([VUA] * 40)}, {"v6": True, "est_sec": 104.0})
        for x in ("Dài hơn mức ưu tiên 45–60 s", "104.0 s", "dưới 120 s"):
            self.assertIn(x, md)
        self.assertNotIn("Dài hơn mức", nr.to_md({"id": "zz", **loi(MAU)}, {"v6": True, "est_sec": 50.0}))

    def test_opus_khong_khai_duoc_gi(self):
        with tempfile.TemporaryDirectory() as d:
            tra = json.dumps(loi([VUA] * 5, ngoaiLe=LY_DO), ensure_ascii=False)
            with mock.patch.object(ME, "call_opus", return_value=(True, tra)):
                self.assertNotIn("ngoaiLe", ME.opus_narration(chay(d), "t", "n"))

    def test_loi_nhac_khong_cham_do_dai(self):
        self.assertIn("KHÔNG đánh trượt vì bài dài hơn 60 giây", ME.C0_FORMAT)
        x7 = next(x for x in (ROOT / "docs" / "RUBRIC_CHECKER.md").read_text(encoding="utf-8").splitlines() if x.startswith("| X7 "))
        for x in ("từ 120 s trở lên", "không phải lỗi chặn và không trừ điểm", "choPhep"):
            self.assertIn(x, x7)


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
        for x in ("15–20 câu", "7–12 từ", "10–12 từ", "115 giây", "DƯỚI 120 giây", "27–32 câu cho 90 giây", "39–44 câu cho sát trần", "tách tập", "cao thủ", "đề xuất hay đã áp dụng",
                  "KHÔNG làm tròn", "trường hợp riêng", "TikTok Shop Việt Nam"):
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
            self.assertIn("dưới 120 giây", t, f)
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
