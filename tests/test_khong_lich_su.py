"""Repo không giữ lịch sử video: log mẫu rỗng, file sinh ra khi làm tập đều bị git bỏ qua, chống lặp chạy được khi chưa có tập nào."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import anti_repeat as AR  # noqa: E402
import asset_library as AL  # noqa: E402

SINH_RA = ("episodes/x/episode.json", "episodes/x/fingerprint.json", "outputs/x/x-FINAL.mp4", "outputs/_topics/1/topics.txt",
           "remotion-app/public/episodes/x/a.jpg", "remotion-app/public/active/x/voice.mp3", "remotion-app/public/active_episode/voice.mp3",
           "remotion-app/src/active_episode/scene.json", "anti_repetition_log.local.json", "assets/LIBRARY.local.json")


class KhongLichSu(unittest.TestCase):
    def test_file_sinh_ra_deu_bi_git_bo_qua(self):
        if not (ROOT / ".git").exists():
            self.skipTest("bản chạy không có .git")
        for f in SINH_RA:
            self.assertEqual(subprocess.run(["git", "check-ignore", "-q", f], cwd=ROOT).returncode, 0, f)

    def test_file_trong_git_khong_co_tap(self):
        self.assertEqual(json.loads((ROOT / "anti_repetition_log.json").read_text(encoding="utf-8"))["recent_episodes"], [])
        for e in json.loads(AL.LIB.read_text(encoding="utf-8"))["items"]:
            self.assertFalse("used_in" in e or e["file"].startswith("episodes/"), e["file"])

    def test_chua_co_tap_nao_van_chay_va_log_cuc_bo_duoc_doc(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"VH_FP_DIR": d}), \
                mock.patch.object(AR, "EPISODES", Path(d) / "episodes"), mock.patch.object(AR, "LOG_CUC_BO", Path(d) / "log.json"):
            self.assertEqual((AR.all_fingerprints(), AR.lich_su_gon()), ([], []))
            (Path(d) / "log.json").write_text('{"recent_episodes": [{"id": "mau_a", "hook_type": "cau_hoi", "cta_type": "nhom"}]}', encoding="utf-8")
            self.assertEqual(AR.lich_su_gon(), [{"id": "mau_a", "hook_type": "cau_hoi", "cta_type": "nhom"}])
            self.assertEqual(AR.lich_su_gon("mau_a"), [])

    def test_ghi_used_in_chi_vao_file_cuc_bo(self):
        truoc = AL.LIB.read_bytes()
        with tempfile.TemporaryDirectory() as d, mock.patch.object(AL, "LIB_CUC_BO", Path(d) / "l.json"):
            AL.mark_used("mau_a", ["logos/meta.svg"])
            self.assertEqual(AL.lookup("logos/meta.svg")["used_in"], ["mau_a"])
        AL._cache.clear()
        self.assertEqual(AL.LIB.read_bytes(), truoc)


if __name__ == "__main__":
    unittest.main()
