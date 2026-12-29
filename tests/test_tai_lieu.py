"""Tài liệu: link còn sống, code không trỏ tới trang đã bỏ, không câu nào trái luật đang áp dụng.
Chạy: .venv/bin/python -m unittest tests.test_tai_lieu"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DANG_DUNG = [ROOT / f for f in ("README.md", "AGENTS.md", "SKILL.md")] + sorted((ROOT / "docs").glob("*.md"))


def tep_git():
    ds = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    return [ROOT / f for f in ds if f and (ROOT / f).is_file()] or [p for d in ("scripts", "tests", "config", "docs") for p in (ROOT / d).rglob("*") if p.is_file()]


class TaiLieu(unittest.TestCase):
    def test_link_con_song(self):
        for f in [*DANG_DUNG, *(ROOT / "docs" / "luu-tru").rglob("*.md")]:
            for x in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s#]+)", f.read_text(encoding="utf-8")):
                self.assertTrue((f.parent / x).exists(), f"{f.relative_to(ROOT)} -> {x}")

    def test_moi_cho_nhac_docs_deu_co_that(self):
        for f in tep_git():
            if f.suffix not in (".py", ".json", ".md", ".ts", ".tsx", ".mjs") or "luu-tru" in f.parts or "node_modules" in f.parts:
                continue
            for x in re.findall(r"docs/[A-Za-z0-9_\-/]+\.md", f.read_text(encoding="utf-8", errors="ignore")):
                self.assertTrue((ROOT / x).exists(), f"{f.relative_to(ROOT)} -> {x}")

    def test_gon(self):
        self.assertLessEqual(len(list((ROOT / "docs").glob("*.md"))), 13)
        self.assertLess(len((ROOT / "README.md").read_text(encoding="utf-8").split("\n")), 110)

    def test_trang_cu_co_nhan_luu_tru(self):
        for f in (ROOT / "docs" / "luu-tru").glob("*.md"):
            self.assertIn("không còn hiệu lực", f.read_text(encoding="utf-8")[:200], f.name)

    def test_khong_cau_nao_trai_luat(self):
        sai = re.compile(r"giọng nữ|hai giọng đọc|video-talkcraft|cờ Việt Nam|15[–-]20 phút|\"man_hinh\": *true|Bỏ cờ này là rơi|Number Counter", re.I)
        for f in DANG_DUNG:
            for i, d in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
                if f.name == "DOAN_PHIM.md" and "không nhận nữa" in d:
                    continue
                self.assertIsNone(sai.search(d), f"{f.name}:{i}: {d[:120]}")

    def test_du_sau_format(self):
        for f in ("README.md", "docs/QUY_TRINH_CHUAN.md"):
            t = (ROOT / f).read_text(encoding="utf-8")
            ke = [json.loads((ROOT / "assets" / "kho" / f"{k}.json").read_text(encoding="utf-8"))["ten_hien_thi"] for k in ("cu_ga", "cu_ke", "the_ke")]
            for ten in ("Cú Diễn", *ke, "Cú Soi Ảnh", "Cú Giảng Bài"):
                self.assertIn(ten, t, f)


class DuongDan(unittest.TestCase):
    def test_khong_duong_dan_cung(self):
        """đường dẫn riêng của máy chỉ nằm ngoài repo: VH_HOME, hoặc chỗ setup_tools.py nhớ cho máy"""
        for f in [*(ROOT / "scripts").glob("*.*"), *(ROOT / "config").rglob("*.json"), *(ROOT / "remotion-app" / "src").rglob("*.ts*")]:
            n = f.read_text(encoding="utf-8", errors="ignore").count("/Users/") if f.is_file() else 0
            self.assertEqual(n, 0, f)


if __name__ == "__main__":
    unittest.main()
