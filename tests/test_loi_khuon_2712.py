"""Hai lỗi khuôn sửa ngày 27/12/2026: worktree mới tinh chưa có src/active_episode/, và máy nghe chép sai tên riêng mà giọng đọc đúng.
Chạy: .venv/bin/python -m unittest tests.test_loi_khuon_2712      (không mạng, không giọng, không render)"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402

import active  # noqa: E402
import asr  # noqa: E402
import build_audio as BA  # noqa: E402
import dung_v6 as DV  # noqa: E402
import image_check  # noqa: E402
import run_qa as RQ  # noqa: E402
import slots  # noqa: E402
import vi_text as VT  # noqa: E402

FILE_IMPORT = {"scene.json", "lipsync.json", "beats.json"}  # các file MascotExplainer.tsx import thẳng


class WorktreeMoi(unittest.TestCase):
    """app Remotion giả chỉ có bản mẫu, như vừa clone"""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.app = Path(t.name) / "remotion-app"
        self.act = self.app / "src" / "active_episode"
        shutil.copytree(ROOT / "remotion-app" / "src" / "active_episode.template", self.app / "src" / "active_episode.template")
        for m, ten, gia in ((active, "APP", self.app), (os, "environ", {**os.environ, "VH_ACTIVE_BASE": t.name, active.ENV: "tap_gia"})):
            p = mock.patch.object(m, ten, gia)
            p.start()
            self.addCleanup(p.stop)

    def du_file_luc_goi(self, cmd, **_):
        self.assertEqual(cmd[1], "remotion")
        self.assertLessEqual(FILE_IMPORT, {f.name for f in self.act.glob("*.json")}, "Remotion được gọi khi chưa có file")
        self.goi.append(cmd[2])
        return mock.Mock(returncode=0, stdout="")

    def test_moi_khuon_co_file_truoc_khi_dong_goi(self):
        """v6, cu_ga, cu_ke: render và ảnh tĩnh; khuôn cũ, v5: ảnh dò ô"""
        def ve(khuon):
            f = self.app / "props.json"
            f.write_text(json.dumps({"k6": {"khuon": khuon}, "activeEp": "tap_gia"}), encoding="utf-8")
            return f
        k6 = {"caps": [{"start": 0, "end": 1}], "bua": {"go": 0.4}}
        viec = {f"{k} {ten}": g for k in ("v6", "cu_ga", "cu_ke") for ten, g in (
            ("render", lambda k=k: DV.ve_hinh(ve(k), self.app / "a.mp4")), ("ảnh tĩnh", lambda k=k: DV.anh_tinh(ve(k), k6, self.app / "anh")))}
        viec |= {"dò ô": lambda: slots.render_probe(self.app / "o"), "kiểm ảnh": lambda: image_check.render_probe(self.app / "k")}
        for ten, g in viec.items():
            with self.subTest(ten):
                self.goi = []
                if self.act.exists():
                    self.act.rename(self.app / f"cu_{len(list(self.app.iterdir()))}")
                with mock.patch("subprocess.run", self.du_file_luc_goi):
                    g()
                self.assertTrue(self.goi)

    def test_khong_script_nao_goi_remotion_duong_khac(self):
        for f in sorted((ROOT / "scripts").glob("*.py")):
            if f.name != "active.py":
                self.assertIsNone(re.search(r"""["']remotion["']\s*,""", f.read_text(encoding="utf-8")), f"{f.name}: gọi Remotion phải qua active.remotion")

    def test_khong_ghi_de_file_dang_co(self):
        self.act.mkdir()
        (self.act / "scene.json").write_text("cảnh đang dựng", encoding="utf-8")
        made = active.tao_mau()
        self.assertNotIn("scene.json", made)
        self.assertLessEqual({"lipsync.json", "beats.json"}, set(made))
        self.assertEqual((self.act / "scene.json").read_text(encoding="utf-8"), "cảnh đang dựng")
        self.assertEqual(active.tao_mau(), [])

    def test_tien_trinh_khac_tao_truoc_mot_nhip(self):
        """file xuất hiện giữa lúc kiểm và lúc ghi: giữ file của tiến trình kia, không để lại file tạm"""
        that = os.link

        def chen(a, b):
            Path(b).write_text("của tiến trình kia", encoding="utf-8")
            that(a, b)
        with mock.patch("os.link", chen):
            self.assertEqual(active.tao_mau(), [])
        self.assertEqual({f.read_text(encoding="utf-8") for f in self.act.iterdir()}, {"của tiến trình kia"})


CAU = "Bạn mở Claude rồi dán bảng giá vào."


class NgheClaude(unittest.TestCase):
    def sai(self, cau, nghe, ep=None):
        return VT.both_wrong(cau, nghe, nghe, VT.load_pron(ep))

    def test_dung_cho_thi_dat(self):
        for x in ("Claude", "clot", "Cloth"):
            self.assertEqual(self.sai(CAU, f"Bạn mở {x} rồi dán bảng giá vào."), [], x)
        self.assertEqual(self.sai("Claude đọc file. Bạn hỏi Claude.", "Clot đọc file. Bạn hỏi cloth."), [])

    def test_cho_khac_van_la_doc_sai(self):
        for x in ("clot", "cloth"):
            self.assertEqual(self.sai("Bạn mở cửa hàng rồi dán bảng giá.", f"Bạn mở {x} hàng rồi dán bảng giá."), ["cửa"], x)
            self.assertEqual(self.sai(CAU, f"Bạn mở Claude rồi dán {x} giá vào."), ["bảng"], x)  # câu có Claude nhưng chữ sai ở chỗ khác
            self.assertEqual(self.sai(CAU, f"Bạn mở {x} rồi dán {x} giá vào."), ["bảng"], x)

    def test_thieu_claude_hoac_nghe_chu_khac_van_chan(self):
        for x in ("", "cờ", "cloud", "lốt"):
            self.assertEqual(self.sai(CAU, f"Bạn mở {x} rồi dán bảng giá vào."), ["claude"], x)
        self.assertIn("claude", self.sai(CAU, "Bạn mở rồi dán bảng giá vào clot."))

    def test_alias_chung_khong_doi(self):
        self.assertFalse({"clot", "cloth"} & set(VT.load_pron()["asr_alias"]))

    def test_moc_chu_theo_dung_cho_may_nghe(self):
        nghe = [(w, i * 1.0, i + 1.0) for i, w in enumerate("Bạn mở clot rồi dán bảng giá vào".split())]
        words, khop = VT.align_caption(CAU, nghe, 8.0)
        self.assertEqual((khop, words[2]["start"], words[2]["end"]), (1.0, 2.0, 3.0))


class AliasTheoTap(unittest.TestCase):
    CAU = "Bạn mở Zimbo Pro rồi dán bảng giá vào."
    NGHE = "Bạn mở dim bô rô rồi dán bảng giá vào."
    ALIAS = {"dim bô rô": "Zimbo Pro"}

    def ep(self, **k):
        return {"id": "tap_gia", "segments": [{"phrases": [{"text": self.CAU}]}], **k}

    def test_chi_tap_khai_moi_co(self):
        ep = self.ep(asr_alias=self.ALIAS)
        self.assertEqual(VT.both_wrong(self.CAU, self.NGHE, self.NGHE, VT.load_pron(ep)), [])
        self.assertTrue(VT.both_wrong(self.CAU, self.NGHE, self.NGHE, VT.load_pron()))
        self.assertTrue(VT.both_wrong("Bạn mở cửa hàng ra.", "Bạn mở dim bô rô ra.", "Bạn mở dim bô rô ra.", VT.load_pron(ep)))
        self.assertIn("clot", VT.load_pron(ep)["asr_alias_theo_loi"])  # alias chung vẫn còn

    def test_khai_sai_thi_bao(self):
        self.assertEqual(VT.loi_asr_alias(self.ep()), [])
        self.assertEqual(VT.loi_asr_alias(self.ep(asr_alias=self.ALIAS)), [])
        for a in (["x"], {"dim": 1}, {"": "Zimbo"}, {"dim": "Zimbô"}):
            self.assertEqual(len(VT.loi_asr_alias(self.ep(asr_alias=a))), 1, a)
        with tempfile.TemporaryDirectory() as t, self.assertRaises(BA.GE.GiongTruot):
            f = Path(t) / "episode.json"
            f.write_text(json.dumps(self.ep(asr_alias={"dim": "Zimbô"})), encoding="utf-8")
            BA.build_audio_pack(f, Path(t), Path(t), Path(t))

    def test_cong_nghe_lai_nhan_alias(self):
        tm = {"segments": [{"captions": [{"text": self.CAU, "start": 0.2, "end": 0.8}]}]}
        with mock.patch.object(RQ.subprocess, "run", return_value=mock.Mock(stdout=np.zeros(16000, np.float32).tobytes())), \
                mock.patch.object(asr, "transcribe", return_value={"text": self.NGHE, "words": []}):
            self.assertTrue(RQ.wer_gate(Path("x"), tm)[0]["both_wrong"])
            self.assertEqual(RQ.wer_gate(Path("x"), tm, pron=VT.load_pron(self.ep(asr_alias=self.ALIAS)))[0]["both_wrong"], [])

    def test_moi_cho_cham_giong_deu_doc_alias_cua_tap(self):
        """cu_ga, cu_ke, v6 (qa_v6, dung_v6), khuôn cũ (run_qa) và bước đọc giọng đều nạp từ điển kèm tập"""
        ma = {f: (ROOT / "scripts" / f).read_text(encoding="utf-8") for f in ("build_audio.py", "dung_v6.py", "qa_v6.py", "run_qa.py")}
        for f, x in ma.items():
            self.assertIn("load_pron(ep)", x, f)
            for goi in re.findall(r"(?<!def )wer_gate(?:, |\()(?:mp4|voice|wav).*", x):
                self.assertIn("pron=", goi, f"{f}: {goi}")
        self.assertNotIn("load_pron()", ma["build_audio.py"])

    def test_khuon_ke_chuyen_giu_alias_qua_buoc_soat(self):
        import make_episode as ME
        for khuon in ("cu_ga", "cu_ke"):
            mau = next(d for d in sorted((ROOT / "examples").iterdir()) if (d / "episode.json").exists()
                       and json.loads((d / "episode.json").read_text(encoding="utf-8")).get("khuon") == khuon)
            with tempfile.TemporaryDirectory() as t:
                d = Path(t) / mau.name
                shutil.copytree(mau, d)
                ep = json.loads((d / "episode.json").read_text(encoding="utf-8"))
                goc = ME.validate(d / "episode.json")
                chu = ep["segments"][0]["phrases"][0]["text"].split()[0]
                for alias, them in (({"zzz": chu}, 0), ({"zzz": "khôngcótronglời"}, 1)):
                    (d / "episode.json").write_text(json.dumps({**ep, "asr_alias": alias}, ensure_ascii=False), encoding="utf-8")
                    self.assertEqual(len(ME.validate(d / "episode.json")) - len(goc), them, (khuon, alias))


if __name__ == "__main__":
    unittest.main()
