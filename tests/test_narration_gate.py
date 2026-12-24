"""Tests for item 37 (Sếp chốt 20/12/2026): LỜI THUYẾT MINH tách trước KỊCH BẢN, Sếp duyệt lời (lần 1/2).

1. Cổng dừng sau bước lời: make_episode dừng mã 9 với narration.md, không viết episode.json, không gọi người viết kịch bản.
2. So khớp lời chặn khi lệch: kịch bản (episode.json) phải là lời đã khoá đúng từng chữ (bỏ qua khoảng trắng / xuống dòng);
   lệch -> dừng mã 11, lời không bị sửa.
3. Bước kịch bản không chạy khi lời chưa khoá (hoặc lời bị sửa sau khi khoá -> khoá mất hiệu lực, quay lại bước lời).

Run: .venv/bin/python -m unittest discover -s tests -v      (stdlib only, no network, no Opus / Neon call)
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import doi_chieu  # noqa: E402
import make_episode as me  # noqa: E402
import narration as nr  # noqa: E402

LOI = {
    "hookType": "cau_hoi",
    "parts": [
        {"part": "hook", "cau": ["Gửi hàng dễ vỡ đi xa thì ai chịu tiền vỡ?",
                                 "Tin vui là bạn gói kỹ thì ít vỡ luôn."]},
        {"part": "than", "cau": ["Thùng hàng của bạn phải kín, không còn chỗ trống.",
                                 "Bạn để riêng cỡ bảy phần trăm tiền hàng đóng gói.",
                                 "Tiền đó mua thùng dày, băng keo và giấy lót."]},
        {"part": "cta", "cau": ["Muốn hỏi kỹ cách gói, vào nhóm ở bình luận nhé."]},
    ],
    "nguon": [{"cau": 4, "so": "7%", "ma": "R2", "ghi_chu": "mức trung bình"}],
}
RESEARCH = {"facts": [{"ma": "R1", "su_that": "thùng kín thì ít vỡ"}, {"ma": "R2", "su_that": "tiền đóng gói trung bình 7%"}]}


class FakeRun:
    """the parts of make_episode.Run the narration / script steps use, in a temp folder"""

    def __init__(self, tmp: Path):
        self.id = "zz_loi"
        self.ep_dir = tmp / "episodes" / self.id
        self.ep_json = self.ep_dir / "episode.json"
        self.out = tmp / "outputs" / self.id
        self.mk = self.out / "_make"
        self.mk.mkdir(parents=True)
        self.ep_dir.mkdir(parents=True)
        (self.ep_dir / "research.json").write_text(json.dumps(RESEARCH, ensure_ascii=False), encoding="utf-8")
        self.s = {"steps": [], "qc": [], "ai_calls": {"neon": 0, "opus": 0}, "elapsed_sec": 0, "topic": "đóng gói hàng dễ vỡ"}

    def save(self):
        pass

    def step(self, name, sec, note=""):
        self.s["steps"].append({"step": name, "sec": sec, "note": note})

    def cap_time(self):
        pass


def fake_c0(verdict="QUA"):
    def _c0(r, nar, rnd):
        nr.save(r.ep_dir, nar)
        rv = {"narration_sha": nr.narration_sha(nar), "verdict": verdict, "reviewer": "neon (test)", "writer": "opus (test)",
              "sentences": [], "bon_diem": {k: {"ok": verdict == "QUA"} for k in me.BON_DIEM}}
        nr.paths(r.ep_dir)["review"].write_text(json.dumps(rv, ensure_ascii=False), encoding="utf-8")
        r.s["ai_calls"]["neon"] += 1
        return rv
    return _c0


def fake_tra(nar, can, topic, mk, ten):
    """Opus đối chiếu: câu nào cũng ổn"""
    return {m["khoa"]: [{"khang_dinh": "", "ket_qua": "khong_can", "thuc_te": "", "trich": "", "link": ""}] for m in can}, {"sec": 1, "usd": 0.1}


def nguoi_xem_qua(r, ban, nar):
    """cổng người xem: cả hai vai 9 điểm (cổng thật thử ở test_nguoi_xem.py)"""
    vai = {"diem": 9.0, "dung": True, "xem_het": True}
    return {k: {"vai": {"A": vai, "B": vai}} for k in ban}


def episode_from(lines: list[str]) -> dict:
    return {"schema": 2, "id": "zz_loi", "segments": [{"phrases": [{"text": t} for t in lines[:2]]},
                                                      {"phrases": [{"text": t} for t in lines[2:]]}]}


class NarrationBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.r = FakeRun(self.tmp)
        self.patches = [mock.patch.object(me, "opus_narration", side_effect=lambda r, task, name, current=None:
                                          {**json.loads(json.dumps(LOI)), "id": r.id}),
                        mock.patch.object(me, "narration_style", side_effect=lambda r, nar: nar),
                        mock.patch.object(me, "narration_c0", side_effect=fake_c0()),
                        mock.patch.object(me, "narration_lint", return_value=[]),
                        mock.patch.object(doi_chieu, "tra", side_effect=fake_tra),
                        mock.patch.object(me, "goi_nguoi_xem", side_effect=nguoi_xem_qua),
                        mock.patch("research.dam_bao_da_kiem", return_value=0),
                        mock.patch.object(me, "write_report"),
                        mock.patch("script_review.ROOT", self.tmp)]  # check() prints paths relative to the repo root
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self._tmp.cleanup()

    def gate(self) -> int:
        with self.assertRaises(SystemExit) as cm:
            me.narration_step(self.r)
        return cm.exception.code


# ------------------------------------------------------------------------------------------------ 1. gate after narration
class GateAfterNarration(NarrationBase):
    def test_stops_with_code_9_and_writes_narration_md(self):
        with mock.patch.object(me, "writer") as w:
            self.assertEqual(self.gate(), 9)
            w.assert_not_called()
        md = (self.r.ep_dir / "narration.md").read_text(encoding="utf-8")
        self.assertIn("CHỜ SẾP DUYỆT", md)
        self.assertIn("--approve-narration", md)
        self.assertIn("ước tính", md)
        self.assertIn("| 4 | 7% | R2 |", md, "source of every number is listed")
        self.assertIn(LOI["parts"][0]["cau"][0], md)
        self.assertFalse(self.r.ep_json.exists(), "no scene file before the narration is approved")
        self.assertFalse((self.r.ep_dir / "narration.lock.json").exists())
        self.assertEqual(self.r.s["stopped"]["code"], 9)

    def test_c0_fail_three_rounds_stops_3_without_lock(self):
        with mock.patch.object(me, "narration_c0", side_effect=fake_c0("KHONG_QUA")):
            self.assertEqual(self.gate(), 3)
        self.assertEqual(me.opus_narration.call_count, 1 + me.CAP_C0 - 1, "1 write + Opus fix between C0 rounds")
        ok, msg = nr.approve(self.r.ep_dir, "Sếp")
        self.assertFalse(ok, "a narration without C0 QUA cannot be locked")

    def test_approve_then_step_passes_through(self):
        self.gate()
        ok, msg = nr.approve(self.r.ep_dir, "Sếp Test")
        self.assertTrue(ok, msg)
        lk = json.loads((self.r.ep_dir / "narration.lock.json").read_text(encoding="utf-8"))
        self.assertEqual(lk["sha"], nr.narration_sha(nr.load(self.r.ep_dir)))
        self.assertEqual(lk["approved_by"], "Sếp Test")
        me.narration_step(self.r)  # locked: returns, no stop
        self.assertIn("ĐÃ KHOÁ", (self.r.ep_dir / "narration.md").read_text(encoding="utf-8"))

    def test_md_edit_after_lock_voids_lock_and_gates_again(self):
        self.gate()
        nr.approve(self.r.ep_dir, "Sếp")
        md = self.r.ep_dir / "narration.md"
        md.write_text(md.read_text(encoding="utf-8").replace("cỡ bảy phần trăm", "tầm bảy phần trăm"), encoding="utf-8")
        ok, msg = nr.approve(self.r.ep_dir, "Sếp")
        self.assertFalse(ok, "hand edit not yet re-checked cannot be approved")
        self.assertEqual(self.gate(), 9, "edited narration goes back to step 1 and waits for approval again")
        self.assertIn("tầm bảy phần trăm", " ".join(nr.sentences(nr.load(self.r.ep_dir))))
        self.assertIsNone(nr.lock_valid(self.r.ep_dir))
        self.assertTrue(list(self.r.ep_dir.glob("narration.lock.void-*.json")), "old lock kept beside (no rm)")

    def test_main_stops_at_gate_without_writing_script(self):
        """whole make_episode.main(): new episode -> narration -> exit 9, the scene writer is never called"""
        os.environ.setdefault("VH_MODE", "edit")
        ep_dir = self.tmp / "episodes" / "zz_main"
        ep_dir.mkdir(parents=True)
        (ep_dir / "research.json").write_text(json.dumps(RESEARCH), encoding="utf-8")
        argv = ["make_episode.py", "--id", "zz_main", "--topic", "đóng gói", "--series", "bh"]
        with mock.patch.object(me, "ROOT", self.tmp), mock.patch.object(sys, "argv", argv), \
                mock.patch.object(me, "writer") as w, mock.patch.object(me, "build") as b:
            with self.assertRaises(SystemExit) as cm:
                me.main()
        self.assertEqual(cm.exception.code, 9)
        w.assert_not_called()
        b.assert_not_called()
        self.assertTrue((ep_dir / "narration.md").exists())
        self.assertFalse((ep_dir / "episode.json").exists())


# ------------------------------------------------------------------------------------------------ 2. text match blocks
class TextMatch(unittest.TestCase):
    lines = nr.sentences(LOI)

    def test_whitespace_and_line_breaks_ignored(self):
        joined = "  ".join(self.lines)
        self.assertIsNone(nr.mismatch(self.lines, [joined]))
        self.assertIsNone(nr.mismatch(self.lines, [t.replace(" ", "\n ") for t in self.lines]))
        self.assertIsNone(nr.mismatch(self.lines, self.lines[:2] + [" ".join(self.lines[2:4])] + self.lines[4:]))

    def test_one_letter_or_punctuation_differs(self):
        bad = list(self.lines)
        bad[3] = bad[3].replace("bảy", "tám")
        m = nr.mismatch(self.lines, bad)
        self.assertIsNotNone(m)
        self.assertTrue(m.startswith(nr.MISMATCH_TAG))
        self.assertIn("câu 4", m)
        bad = list(self.lines)
        bad[0] = bad[0].rstrip("?") + "."
        self.assertIsNotNone(nr.mismatch(self.lines, bad), "punctuation counts")
        self.assertIsNotNone(nr.mismatch(self.lines, self.lines[:-1]), "a missing sentence counts")

    def test_mismatch_is_a_word_error_after_the_word_lock(self):
        self.assertTrue(me.is_word_error(nr.mismatch(self.lines, self.lines[:-1])))


class ScriptStep(NarrationBase):
    def lock(self):
        self.gate()
        ok, msg = nr.approve(self.r.ep_dir, "Sếp")
        self.assertTrue(ok, msg)

    def test_script_not_run_when_narration_not_locked(self):
        self.gate()  # narration waiting for approval
        with mock.patch.object(me, "writer") as w:
            with self.assertRaises(SystemExit) as cm:
                me.script_step(self.r)
        self.assertEqual(cm.exception.code, 9)
        w.assert_not_called()
        self.assertFalse(self.r.ep_json.exists())

    def test_writer_changing_a_word_is_blocked_11_and_narration_untouched(self):
        self.lock()
        before = (self.r.ep_dir / "narration.json").read_text(encoding="utf-8")

        def bad_writer(r, task, name, model=None):
            lines = nr.sentences(LOI)
            lines[2] = lines[2].replace("Thùng hàng", "Kiện hàng")
            r.ep_json.write_text(json.dumps(episode_from(lines), ensure_ascii=False), encoding="utf-8")
        with mock.patch.object(me, "writer", side_effect=bad_writer):
            with self.assertRaises(SystemExit) as cm:
                me.script_step(self.r)
        self.assertEqual(cm.exception.code, 11)
        self.assertEqual((self.r.ep_dir / "narration.json").read_text(encoding="utf-8"), before, "lời không bị tự sửa")
        self.assertIsNotNone(nr.lock_valid(self.r.ep_dir), "the lock stays")

    def test_exact_words_pass_and_light_c0_writes_review(self):
        self.lock()

        def good_writer(r, task, name, model=None):
            self.assertIn(nr.load_lock(r.ep_dir)["sha"], task)
            r.ep_json.write_text(json.dumps(episode_from(nr.sentences(LOI)), ensure_ascii=False), encoding="utf-8")
        with mock.patch.object(me, "writer", side_effect=good_writer), mock.patch.object(me, "lock_words") as lw:
            self.assertEqual(me.script_step(self.r), "viết mới")
            me.ensure_c0(self.r)
        lw.assert_called_once()
        rv = json.loads((self.r.ep_dir / "script_review.json").read_text(encoding="utf-8"))
        self.assertEqual(rv["verdict"], "QUA")
        self.assertEqual(rv["narration_sha"], nr.load_lock(self.r.ep_dir)["sha"])
        from script_review import check
        self.assertTrue(check(self.r.ep_json)[0], "build_episode.py's C0 check accepts the inherited review")
        with mock.patch.object(me, "writer") as w:  # resume: matching episode.json is reused
            self.assertIn("dùng lại", me.script_step(self.r))
            w.assert_not_called()

    def test_light_c0_blocks_card_number_without_source(self):
        self.lock()
        ep = episode_from(nr.sentences(LOI))
        ep["segments"][1]["phrases"][1]["cards"] = [{"type": "bigstat", "key": "s1", "value": "38%"}]
        self.r.ep_json.write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(SystemExit) as cm:
            me.ensure_c0(self.r)
        self.assertEqual(cm.exception.code, 11)
        self.assertFalse((self.r.ep_dir / "script_review.json").exists())

    def test_validate_reports_mismatch_against_lock(self):
        self.lock()
        lines = nr.sentences(LOI)
        lines[1] = lines[1].replace("luôn", "")
        self.r.ep_json.write_text(json.dumps(episode_from(lines), ensure_ascii=False), encoding="utf-8")
        errs = me.validate(self.r.ep_json)
        self.assertTrue(any(e.startswith(nr.MISMATCH_TAG) for e in errs), errs)


class BatchSkipsUnlocked(NarrationBase):
    def test_phase_c_builds_only_locked_episodes(self):
        import make_batch as mb
        self.gate()  # zz_loi: narration waiting for approval
        with mock.patch.object(mb, "ROOT", self.tmp):
            b = mb.Batch("zz_lo")
            b.s["episodes"] = [{"id": "zz_loi", "topic": "t", "plan": {"hookType": "cau_hoi"}, "phase": "loi_khoa"}]
            with mock.patch.object(mb, "build_one") as bo:
                mb.phase_c(b, None, par=2)
                bo.assert_not_called()
            self.assertEqual(b.s["episodes"][0]["phase"], "gate_loi")
            self.assertTrue(mb.gate_loi_page(b).exists())
            nr.approve(self.r.ep_dir, "Sếp")
            b.s["episodes"][0]["phase"] = "loi_khoa"
            with mock.patch.object(mb, "build_one") as bo:
                mb.phase_c(b, None, par=2)
                bo.assert_called_once()


# ------------------------------------------------------------------------------------------------ helpers
class Helpers(unittest.TestCase):
    def test_sha_matches_script_review_formula(self):
        from script_review import script_sha
        lines = nr.sentences(LOI)
        self.assertEqual(nr.narration_sha(LOI), script_sha({"segments": [{"phrases": [{"text": t} for t in lines]}]}))

    def test_md_round_trip_and_edit_detection(self):
        md = nr.to_md({**LOI, "id": "x"}, {"status": "test"})
        parts, sha = nr.parse_md(md)
        self.assertEqual([p["cau"] for p in parts], [p["cau"] for p in LOI["parts"]])
        self.assertEqual(sha, nr.narration_sha(LOI))
        self.assertFalse(nr.md_edited(md))
        self.assertTrue(nr.md_edited(md.replace("Tin vui", "Tin tốt")))

    def test_narration_lint_rules(self):
        with tempfile.TemporaryDirectory() as t:
            r = FakeRun(Path(t))
            bad = json.loads(json.dumps(LOI))
            bad["parts"][2]["cau"] = ["Câu một mời bạn vào nhóm ở bình luận nhé.",
                                      "Câu hai mời bạn vào nhóm ở bình luận nhé.",
                                      "Câu ba mời bạn vào nhóm ở bình luận nhé."]
            bad["nguon"] = [{"cau": 4, "so": "38%", "ma": "R9"}]
            errs = me.narration_lint(r, bad)
            self.assertTrue(any("lời mời cuối 3 câu" in e for e in errs), errs)
            self.assertTrue(any("«38%»" in e for e in errs), errs)
            self.assertTrue(any("mã «R9»" in e for e in errs), errs)
            swapped = {**LOI, "parts": [LOI["parts"][1], LOI["parts"][0], LOI["parts"][2]]}
            self.assertTrue(any("hook -> than -> cta" in e for e in me.narration_lint(r, swapped)))


if __name__ == "__main__":
    unittest.main()
