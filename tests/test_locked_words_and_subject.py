"""Tests for the two rules Sếp approved on 20/12/2026.

1. "subject" of an image slot = ONE main object (scripts/subject_rule.py): warning in --validate, automatic shortening for
   the image search / vision judge, and the "keyword group found nothing" cache keyed on the subject + main query, with a TTL.
2. Locked words (script_sha approved): an error only a word change can fix is not blocking for dry_fix / gate_fix / qc_fix
   (nor the writer's "_fix" pass): it is reported ("lời đã khoá, chỉ báo cho Sếp") and costs no Opus fix pass.

Run: .venv/bin/python -m unittest discover -s tests -v      (stdlib only, no network, no Opus / Neon call)
"""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import make_episode as me  # noqa: E402
import subject_rule as sr  # noqa: E402


class FakeRun:
    """the parts of make_episode.Run the fix steps use, in a temp folder (never under outputs/ of the repo)"""

    def __init__(self, tmp: Path, locked: bool):
        self.id = "zz_test"
        self.ep_dir = tmp / "episodes" / self.id
        self.ep_json = self.ep_dir / "episode.json"
        self.out = tmp / "outputs" / self.id
        self.mk = self.out / "_make"
        self.mk.mkdir(parents=True)
        self.ep_dir.mkdir(parents=True)
        self.ep_json.write_text("{}", encoding="utf-8")
        self.s = {"steps": [], "qc": [], "ai_calls": {"neon": 0, "opus": 0}}
        if locked:
            self.s["locked_sha"] = "faf6ed67e3a3"
        self.saves = 0

    def save(self):
        self.saves += 1

    def step(self, name, sec, note=""):
        self.s["steps"].append({"step": name, "sec": sec, "note": note})


# ------------------------------------------------------------------------------------------------ 1. subject
class SubjectRule(unittest.TestCase):
    def test_main_subject_keeps_one_object(self):
        cases = {
            "nến thơm trên bàn gỗ buộc dây gai": "nến thơm",
            "len đan + gốm + vòng hạt": "len đan",
            "MỘT hộp carton đóng gói gọn gàng dán băng keo, đặt trên bàn gỗ": "MỘT hộp carton",
            "Thẻ ngân hàng / thẻ thanh toán, thẻ là tâm điểm": "Thẻ ngân hàng",
            "Áo thun (trơn hoặc in hình, không chữ)": "Áo thun",
            "Một nhãn giá bằng giấy kraft trơn buộc dây gai": "Một nhãn giá",
        }
        for raw, want in cases.items():
            self.assertEqual(sr.main_subject(raw), want, raw)

    def test_simple_subject_unchanged_and_single(self):
        for s in ("nến thơm", "một hộp carton", "thẻ ngân hàng", "áo in hình hoa", "Vài hũ nến thơm thủ công", ""):
            self.assertEqual(sr.main_subject(s), " ".join(s.split()))
            self.assertTrue(sr.is_single(s), s)

    def test_too_many_words_is_not_single(self):
        self.assertFalse(sr.is_single("hộp quà gỗ sồi khắc tên cô dâu chú rể"))
        self.assertFalse(sr.is_single("nến thơm trên bàn gỗ"))

    def test_subject_issues_finds_nested_slots(self):
        ep = {"segments": [{"phrases": [{"cards": [{"type": "split", "left": {"image": {"src": "a.jpg", "subject": "nến thơm"}},
                                                     "right": {"image": {"src": "b.jpg",
                                                                         "subject": "nến thơm trên bàn gỗ buộc dây gai"}}}]}]}]}
        iss = sr.subject_issues(ep)
        self.assertEqual(len(iss), 1)
        self.assertTrue(iss[0].startswith("cảnh báo"), "must be a warning, never a blocking error")
        self.assertIn("b.jpg", iss[0])
        self.assertIn("«nến thơm»", iss[0])

    def test_validate_reports_subject_as_warning(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "zz" / "episode.json"
            p.parent.mkdir()
            p.write_text(json.dumps({"schema": 2, "id": "zz", "segments": [{"phrases": [{"text": "Một câu.", "cards": [
                {"type": "image", "image": {"src": "x.jpg", "subject": "len đan + gốm + vòng hạt"}}]}]}]}), encoding="utf-8")
            errs = me.validate(p)
        hits = [e for e in errs if "subject ô" in e]
        self.assertEqual(len(hits), 1, errs)
        self.assertTrue(hits[0].startswith("cảnh báo"))

    def test_writer_prompt_has_one_object_rule(self):
        self.assertIn("SAI: \"nến thơm trên bàn gỗ buộc dây gai\"", me.WRITER_STATIC)


class NoHitCache(unittest.TestCase):
    def setUp(self):
        import pixabay_media as pm
        import vh_cache
        self.pm, self.vc = pm, vh_cache
        self.tmp = tempfile.TemporaryDirectory()
        self.p_dir = mock.patch.object(vh_cache, "DIR", Path(self.tmp.name))
        self.p_dir.start()
        self.spec = {"pixabay": "scented candle", "pixabayAlt": ["candle jar"], "meaning": "nến thơm handmade",
                     "subject": "nến thơm trên bàn gỗ buộc dây gai", "forbid": ["người"]}

    def tearDown(self):
        self.p_dir.stop()
        self.tmp.cleanup()

    def key(self, **chg):
        return self.pm._nohit_key({**self.spec, **chg}, "nến thơm", "câu 4", "stock")

    def test_key_changes_with_subject_and_main_query(self):
        k = self.key()
        self.assertNotEqual(k, self.key(subject="nến thơm"), "a new subject must retry the real-photo stage")
        self.assertNotEqual(k, self.key(pixabay="candle"), "v2 bug: main query was not part of the key")
        self.assertEqual(k, self.key())

    def test_vision_prompt_uses_main_subject(self):
        seen = {}

        def fake_get(ns, k):
            return None

        with mock.patch.object(self.vc, "get", fake_get):
            # stop right after the prompt is built: the cache lookup key carries the prompt text
            with mock.patch.object(self.vc, "key", side_effect=lambda *a: seen.setdefault("q", a[1]) and (_ for _ in ()).throw(RuntimeError)):
                with self.assertRaises(RuntimeError):
                    self.pm.vision_ok(None, self.spec, cache_id="c")
        self.assertIn("VẬT CHÍNH bắt buộc: nến thơm\n", seen["q"])
        self.assertNotIn("dây gai", seen["q"])

    def test_nohit_expires(self):
        nk = self.key()
        self.assertFalse(self.pm._nohit_fresh(nk))
        self.vc.put("img_nohit", nk, {"at": time.time(), "words": "x"})
        self.assertTrue(self.pm._nohit_fresh(nk))
        self.assertFalse(self.pm._nohit_fresh(nk, now=time.time() + self.pm.NOHIT_TTL_H * 3600 + 1))
        with mock.patch.object(self.pm, "NOHIT_TTL_H", 0):
            self.assertFalse(self.pm._nohit_fresh(nk), "TTL 0 = never trust a remembered miss")


# ------------------------------------------------------------------------------------------------ 2. locked words
class WordErrorClassifiers(unittest.TestCase):
    def test_validate_word_errors(self):
        self.assertTrue(me.is_word_error("từ VieNeu hay đọc sai «đều» (docs/GIONG_DOC.md mục 7) — dùng: cùng"))
        self.assertTrue(me.is_word_error("độ dài ước lượng 62.0 s ngoài 45–60 s (17 câu)"))
        self.assertTrue(me.is_word_error("câu 4: giọng không đọc được «xyz» (config/tts_lexicon.json) — đổi lời: abc"))
        self.assertFalse(me.is_word_error("ghép cảnh lỗi: KeyError 'at'"))
        self.assertFalse(me.is_word_error("thẻ không được dùng (chữ to trên nền trơn, không hình): kinetic (k1)"))

    def test_dry_word_errors(self):
        self.assertTrue(me.is_word_dry("D1 thời lượng 61.2s ngoài 45–60s"))
        self.assertFalse(me.is_word_dry("D3 sp1b.left: slot is 271x300 = 0.90:1 but declared 3:4"))

    def test_gate_word_errors(self):
        self.assertTrue(me.is_word_gate("G3_length", {"pass": False, "duration": 62.0, "range": [45, 60]}))
        self.assertFalse(me.is_word_gate("G3_length", {"pass": False, "duration": 50.0, "range": [45, 60], "tail_after_last_word": 3}),
                         "tail hold alone is a layout fix")
        self.assertFalse(me.is_word_gate("G4_voice_wer", {"pass": False}), "pronunciation is fixed with ttsText")

    def test_qc_word_issues(self):
        self.assertTrue(me.is_word_qc({"loi": "câu hơi dài", "phan": "loi"}))
        self.assertFalse(me.is_word_qc({"loi": "đổi lời câu 3", "phan": "hinh"}), "Neon tag wins")
        self.assertTrue(me.is_word_qc({"loi": "Câu 16 lặp ý câu 2", "de_xuat": "Viết lại câu thoại cho gọn"}))
        self.assertFalse(me.is_word_qc({"loi": "Giọng đọc 'bị treo' nghe như 'bị trèo'",
                                        "de_xuat": "Retake câu 15 và bỏ dấu phẩy trong ttsText"}))
        self.assertFalse(me.is_word_qc({"loi": "pill tràn đè dải FOLLOW", "de_xuat": "bỏ pl5"}))

    def test_k5_prompt_asks_for_tag(self):
        self.assertIn('"phan": "hinh|am_thanh|loi"', me.K5_PROMPT.format(id="x", extra=""))


class LockedFixSteps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_split_unlocked_keeps_everything(self):
        r = FakeRun(self.t, locked=False)
        items = ["D1 thời lượng 61s ngoài 45–60s", "D3 thiếu ảnh x"]
        self.assertEqual(me.locked_split(r, "dry", items, me.is_word_dry), items)
        self.assertNotIn("locked_word_notes", r.s)

    def test_split_locked_reports_word_errors_once(self):
        r = FakeRun(self.t, locked=True)
        items = ["D1 thời lượng 61s ngoài 45–60s", "D3 thiếu ảnh x"]
        self.assertEqual(me.locked_split(r, "dry", items, me.is_word_dry), ["D3 thiếu ảnh x"])
        me.locked_split(r, "dry", items, me.is_word_dry)
        self.assertEqual(r.s["locked_word_notes"], [{"step": "dry", "text": "D1 thời lượng 61s ngoài 45–60s"}])

    def test_writer_fix_pass_not_spent_on_locked_words(self):
        r = FakeRun(self.t, locked=True)
        calls = []
        errs = ["độ dài ước lượng 121.0 s ngoài khung", "từ VieNeu hay đọc sai «đều» — dùng: cùng", "cảnh báo: x"]
        with mock.patch.object(me, "call_opus", side_effect=lambda r_, task, name, model=None: calls.append(name) or (True, "")), \
                mock.patch.object(me, "validate", return_value=errs), mock.patch.object(me, "enforce_lock"):
            me.writer(r, "sửa bố cục", "qc_fix1")
        self.assertEqual(calls, ["qc_fix1"], "no extra qc_fix1_fix pass for errors in the locked words")
        self.assertEqual(len(r.s["locked_word_notes"]), 2)

    def test_writer_fix_pass_still_runs_for_layout_errors(self):
        r = FakeRun(self.t, locked=True)
        calls = []
        with mock.patch.object(me, "call_opus", side_effect=lambda r_, task, name, model=None: calls.append((name, task)) or (True, "")), \
                mock.patch.object(me, "validate", return_value=["ghép cảnh lỗi: KeyError", "độ dài ước lượng 121.0 s ngoài khung"]), \
                mock.patch.object(me, "enforce_lock"):
            me.writer(r, "sửa bố cục", "dry_fix1")
        self.assertEqual([c[0] for c in calls], ["dry_fix1", "dry_fix1_fix"])
        self.assertIn("ghép cảnh lỗi", calls[1][1])
        self.assertNotIn("độ dài", calls[1][1], "the locked-word error is not sent to the fixer")

    def test_qc_fix_only_word_issues_spends_nothing(self):
        r = FakeRun(self.t, locked=True)
        q = {"round": 1, "diem": 82, "issues": [{"giay": 45, "cau": 16, "loi": "câu dài 13 từ", "phan": "loi"}]}
        with mock.patch.object(me, "writer") as w, mock.patch.object(me, "ensure_c0") as c0:
            self.assertFalse(me.qc_fix(r, q))
        w.assert_not_called()
        c0.assert_not_called()
        self.assertEqual(r.s["fixed_after_qc"], 1)
        self.assertIn("câu dài 13 từ", r.s["locked_word_notes"][0]["text"])

    def test_qc_fix_sends_only_layout_issues(self):
        r = FakeRun(self.t, locked=True)
        q = {"round": 1, "diem": 82, "issues": [{"giay": 45, "cau": 16, "loi": "câu dài 13 từ", "phan": "loi"},
                                                {"giay": 45.5, "cau": 17, "loi": "pill pl5 đè dải FOLLOW", "phan": "hinh"}]}
        with mock.patch.object(me, "writer") as w, mock.patch.object(me, "ensure_c0"):
            self.assertTrue(me.qc_fix(r, q))
        task = w.call_args[0][1]
        self.assertIn("pl5", task)
        self.assertNotIn("câu dài 13 từ", task)

    def test_qc_fix_unlocked_sends_everything(self):
        r = FakeRun(self.t, locked=False)
        q = {"round": 1, "diem": 82, "issues": [{"giay": 45, "cau": 16, "loi": "câu dài 13 từ", "phan": "loi"}]}
        with mock.patch.object(me, "writer") as w, mock.patch.object(me, "ensure_c0"):
            self.assertTrue(me.qc_fix(r, q))
        self.assertIn("câu dài 13 từ", w.call_args[0][1])

    def _qa(self, r, gates):
        (r.out / "qc").mkdir(parents=True, exist_ok=True)
        (r.out / "qc" / "qa_report.json").write_text(json.dumps({"gates": gates}), encoding="utf-8")

    def test_gate_fix_only_length_gate_spends_nothing(self):
        r = FakeRun(self.t, locked=True)
        self._qa(r, {"G3_length": {"pass": False, "duration": 62.0, "range": [45, 60]}, "G6_format": {"pass": True}})
        with mock.patch.object(me, "writer") as w, mock.patch.object(me, "ensure_c0"):
            self.assertFalse(me.gate_fix(r))
        w.assert_not_called()
        self.assertNotIn("gate_fixes", r.s)
        self.assertTrue(r.s["locked_word_notes"][0]["text"].startswith("G3_length"))

    def test_gate_fix_g4_still_fixed(self):
        r = FakeRun(self.t, locked=True)
        self._qa(r, {"G3_length": {"pass": False, "duration": 62.0, "range": [45, 60]},
                     "G4_voice_wer": {"pass": False, "both_models_wrong": [{"text": "Etsy …"}]}})
        with mock.patch.object(me, "writer") as w, mock.patch.object(me, "ensure_c0"):
            self.assertTrue(me.gate_fix(r))
        task = w.call_args[0][1]
        self.assertIn("G4_voice_wer", task)
        self.assertNotIn("\"G3_length\"", task)
        self.assertEqual(r.s["gate_fixes"], 1)
        r.s["loi_khung"] = True  # khung tĩnh trước khi dựng: ô đếm riêng
        with mock.patch.object(me, "writer"), mock.patch.object(me, "ensure_c0"):
            self.assertTrue(me.gate_fix(r))
        self.assertEqual((r.s["gate_fixes"], r.s["khung_fixes"]), (1, 1))

    def test_report_lists_locked_notes(self):
        r = FakeRun(self.t, locked=True)
        r.s["locked_word_notes"] = [{"step": "qc1", "text": "45s câu 16: câu dài 13 từ"}]
        with mock.patch("builtins.print"):
            me.write_report(r)
        txt = (r.mk / "BAO_CAO.md").read_text(encoding="utf-8")
        self.assertIn(me.LOCKED_TAG, txt)
        self.assertIn("[qc1] 45s câu 16: câu dài 13 từ", txt)


if __name__ == "__main__":
    unittest.main()
