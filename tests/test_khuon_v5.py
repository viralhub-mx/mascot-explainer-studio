"""Khuôn v5: chọn bố cục, bộ chỉnh nhịp, máy tự kiểm trên video dựng giả, kho chống lặp chung."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import khuon  # noqa: E402

ANH = {"id": "a", "cards": [{"type": "header"}, {"type": "image"}]}
SO = {"id": "b", "cards": [{"type": "header"}, {"type": "bigstat"}]}


class BoCuc(unittest.TestCase):
    def test_chon(self):
        w = []
        self.assertEqual(khuon.chon_bo_cuc({}, {}, ANH, "x", w.append), "B")
        self.assertEqual(khuon.chon_bo_cuc({"boCuc": "C"}, {}, ANH, "x", w.append), "C")
        self.assertEqual(w, [])
        self.assertEqual(khuon.chon_bo_cuc({"boCuc": "C"}, {}, SO, "x", w.append), "B")
        self.assertEqual(len(w), 1)
        with self.assertRaises(khuon.KhuonError):
            khuon.chon_bo_cuc({"boCuc": "D"}, {}, ANH, "x", w.append)


class Nhip(unittest.TestCase):
    def test_ve_dich(self):
        """tiếng giả đọc quá nhanh / quá chậm đều được kéo về, không câu nào vượt trần 4,5"""
        import soundfile as sf
        import build_audio as ba
        ff = ba.find_ffmpeg()
        cau = "Bạn bán được mười đơn, tiền về tay còn tám đơn."  # 11 tiếng
        with tempfile.TemporaryDirectory() as d:
            for giay in (2.2, 2.45, 2.7):
                sr = 48000
                t = np.arange(int(sr * giay)) / sr
                x = 0.3 * np.sin(2 * np.pi * 180 * t)
                x = np.concatenate([np.zeros(int(0.05 * sr)), x, np.zeros(int(0.08 * sr))])
                src, out = Path(d) / "a.wav", Path(d) / f"o{giay}.wav"
                sf.write(src, x, sr)
                r = ba.chinh_nhip(ff, src, cau, cau, out)
                v = ba.tieng_giay(cau, ba.get_duration(ff, out))
                self.assertLessEqual(v, 4.52, (giay, r))
                self.assertGreater(v, 3.8, (giay, r))


class MayTuKiem(unittest.TestCase):
    """video dựng giả: nền giấy + thẻ; thêm từng lỗi rồi xem đúng cổng đó có bắt không"""

    def dung(self, d, ten, day=False, trong=False):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (1080, 1920), (245, 241, 232))
        g = ImageDraw.Draw(im)
        if trong:
            g.rectangle((48, 285, 1032, 1030), fill=(255, 253, 249))
        else:
            for i in range(6):
                g.rectangle((48 + i * 164, 285, 48 + i * 164 + 150, 1030), fill=((79, 123, 166), (95, 127, 72), (204, 107, 73))[i % 3])
        if day:
            g.rectangle((400, 1600, 700, 1800), fill=(60, 60, 60))
        im.save(Path(d) / "k.png")
        out = Path(d) / f"{ten}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(Path(d) / "k.png"), "-t", "46", "-r", "6", "-pix_fmt", "yuv420p", str(out)],
                       check=True, stdin=subprocess.DEVNULL)
        return out

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "cần Apple Vision")
    def test_bat_dung_loi(self):
        import qa_safe
        with tempfile.TemporaryDirectory() as d:
            kq = {t: qa_safe.kiem(self.dung(d, t, **k), out=Path(d) / t)["cong"] for t, k in
                  (("sach", {}), ("day", {"day": True}), ("trong", {"trong": True}))}
        for c in ("S1", "S2", "S4b", "S6", "S6b", "S8", "S12"):
            self.assertIsNot(kq["sach"][c]["dat"], False, (c, kq["sach"][c]))
        self.assertFalse(kq["day"]["S1"]["dat"])
        self.assertTrue(kq["day"]["S6"]["dat"])
        self.assertFalse(kq["trong"]["S6"]["dat"])
        self.assertTrue(kq["trong"]["S1"]["dat"])


class KhoChung(unittest.TestCase):
    def test_hai_workspace_thay_nhau(self):
        import anti_repeat as ar
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"VH_FP_DIR": d}):
            (Path(d) / "tap_kia.json").write_text(json.dumps({"schema": 2, "id": "tap_kia", "made_at": "2026-12-20T00:00:00", "hook_type": "con_so", "bgm": "a.mp3",
                                                              "body": [], "media": [], "transitions": [], "end_frame": "cta"}), encoding="utf-8")
            self.assertIn("tap_kia", [f["id"] for f in ar.all_fingerprints()])
            self.assertEqual(ar.kho_ghi(), Path(d))


if __name__ == "__main__":
    unittest.main()
