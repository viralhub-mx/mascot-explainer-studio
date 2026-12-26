"""Trang tham khảo viết kịch bản trong prompt viết lời (Sếp chốt 26/12/2026): đủ 10 ý, không nguồn, không ví dụ, luật kênh giữ nguyên chữ, chỉ áp cho lời viết mới."""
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
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("VH_MODE", "edit")
import ai_style  # noqa: E402
import doi_chieu  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
from gia_nguoi_xem import nguoi_xem_qua  # noqa: E402
from test_narration_gate import LOI, FakeRun  # noqa: E402

TRANG = ME.THAM_KHAO.read_text(encoding="utf-8")


def prompt(**k) -> str:
    return ME.narration_system_file(**k).read_text(encoding="utf-8")


class Nen(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        p = mock.patch.dict(os.environ, {"VH_CACHE_DIR": str(self.tmp / "cache")})
        p.start()
        self.addCleanup(p.stop)

    def va(self, *a, **k):
        p = mock.patch.object(*a, **k)
        self.addCleanup(p.stop)
        return p.start()


class LoiNhac(Nen):
    def test_du_10_y_dung_chu_trong_trang(self):
        y, t = ME.y_tham_khao(), prompt(tham_khao=True)
        self.assertEqual([x.split(".")[0] for x in y], [str(i) for i in range(1, 11)])
        for x in y:
            self.assertIn(x, TRANG)
            self.assertIn(x, t)

    def test_khong_co_nguon_va_vi_du(self):
        khoi = ME.tham_khao_viet()
        cuoi = TRANG[TRANG.index("## Ví dụ minh hoạ"):]
        for x in [d.strip() for d in cuoi.splitlines() if d.strip()] + ["http", "## Nguồn", "lannieFaFa"]:
            self.assertNotIn(x, khoi)

    def test_noi_ro_la_tham_khao(self):
        for x in ("không phải luật", "Chọn ý hợp bài", "không cần dùng hết", "Luật của kênh, luật khuôn, lời Sếp", "đứng trên", "KHÔNG chép vào lời"):
            self.assertIn(x, ME.tham_khao_viet())

    def test_phan_con_lai_giu_nguyen_chu(self):
        """bỏ khối tham khảo ra thì prompt y hệt bản không có trang, ở cả ba khuôn; luật khuôn đứng sau khối nên vẫn thắng"""
        for k in ({}, {"cu_ke": True}, {"chu_ky": "Câu chữ ký thử."}):
            co, khong = prompt(tham_khao=True, **k), prompt(**k)
            self.assertEqual(co.replace(ME.tham_khao_viet(), ""), khong)
            self.assertNotIn("THAM KHẢO KHI VIẾT", khong)
            if k:
                self.assertLess(co.index("THAM KHẢO KHI VIẾT"), co.index("KHUÔN KỂ CHUYỆN"))

    def test_nguoi_soat_va_nguoi_viet_canh_khong_doc(self):
        for t in (ME.C0_FORMAT, ME.NARRATION_C0_NOTE, ME.WRITER_STATIC, ai_style.PROMPT, (ROOT / "docs/RUBRIC_CHECKER.md").read_text(encoding="utf-8"),
                  *(Path(ME.__file__).with_name(f).read_text(encoding="utf-8") for f in ("doi_chieu.py", "script_review.py"))):
            self.assertNotIn("THAM KHẢO KHI VIẾT", t)
            self.assertNotIn("THAM_KHAO_VIET_KICH_BAN", t)


class TrangHong(Nen):
    def test_canh_bao_va_viet_tiep(self):
        hong = {"thiếu file": None, "đổi tên mục": TRANG.replace("## Khi viết", "## Lúc viết"), "nhảy số": TRANG.replace("\n4. ", "\n14. "), "bỏ số": TRANG.replace("\n5. ", "\n- "),
                "ý xuống dòng": TRANG.replace("\n6. ", "\n6. Mở\n"), "mất tiêu đề ví dụ": TRANG.replace("## Ví dụ minh hoạ", "Ví dụ minh hoạ"), "trống": ""}
        for ten, chu in hong.items():
            f = self.tmp / f"{ten}.md"
            if chu is not None:
                self.assertNotEqual(chu, TRANG, ten)
                f.write_text(chu, encoding="utf-8")
            ra = io.StringIO()
            with mock.patch.object(ME, "THAM_KHAO", f), contextlib.redirect_stdout(ra):
                self.assertEqual(prompt(tham_khao=True), prompt(), ten)
            self.assertIn("cảnh báo", ra.getvalue(), ten)


class ChiLoiMoi(Nen):
    """chạy thật narration_step, chỉ giả các lượt gọi model"""

    def setUp(self):
        super().setUp()
        self.r = FakeRun(self.tmp)
        self.sys = []
        self.va(ME, "write_report")
        self.va(ME, "narration_style", side_effect=lambda r, nar: nar)
        self.va(ME, "narration_lint", return_value=[])
        self.va(ME, "goi_nguoi_xem", side_effect=nguoi_xem_qua)
        self.va(doi_chieu, "chay", return_value={})
        self.va(doi_chieu, "loi", return_value=[])
        self.va(ME, "call_opus", side_effect=self.opus)
        self.phieu = ["KHONG_QUA", "QUA"]
        self.va(ME, "narration_c0", side_effect=lambda r, nar, rnd: {"verdict": self.phieu.pop(0), "sentences": [{"n": 3, "text": "x", "ok": False, "issues": ["sửa"]}]})

    def opus(self, r, task, name, system_file=None, **k):
        self.sys.append((name, "THAM KHẢO KHI VIẾT" in system_file.read_text(encoding="utf-8")))
        return True, json.dumps(LOI, ensure_ascii=False)

    def chay(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            ME.narration_step(self.r)
        self.assertEqual(cm.exception.code, 9)

    def test_viet_moi_va_luot_sua_deu_doc(self):
        self.chay()
        self.assertEqual(self.sys, [("loi_viet", True), ("loi_c0_sua1", True)])

    def test_tap_dang_lam_sua_loi_khong_doc(self):
        nr.save(self.r.ep_dir, nr.clean(json.loads(json.dumps(LOI))))
        self.chay()
        self.assertEqual(self.sys, [("loi_c0_sua1", False)])

    def test_loi_da_khoa_khong_goi_nguoi_viet(self):
        nar = nr.clean(json.loads(json.dumps(LOI)))
        nr.save(self.r.ep_dir, nar)
        truoc = nr.load(self.r.ep_dir)
        with mock.patch.object(nr, "lock_valid", return_value={"sha": nr.narration_sha(nar)}), contextlib.redirect_stdout(io.StringIO()):
            ME.narration_step(self.r)
        self.assertEqual((self.sys, nr.load(self.r.ep_dir)), ([], truoc))


if __name__ == "__main__":
    unittest.main()
