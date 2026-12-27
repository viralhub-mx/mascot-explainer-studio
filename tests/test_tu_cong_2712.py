"""Phần tự động và cổng kiểm (27/12/2026): rubric theo giọng, tiền Opus thay Gemini, chờ người chấm 15 phút, đếm hình thật, soát khung tĩnh sớm.
Mọi tên, số, câu trong file này là bịa."""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import doi_model as D  # noqa: E402
import make_episode as ME  # noqa: E402
from bang_so import BS, tran_toc_do  # noqa: E402


class Rubric(unittest.TestCase):
    T = (ROOT / "docs/RUBRIC_CHECKER.md").read_text(encoding="utf-8")

    def test_toc_do_theo_giong(self):
        self.assertNotIn("câu > 4,5", self.T)
        for k in ("eleven", "vieneu"):
            self.assertIn(f"{tran_toc_do(k):g}".replace(".", ","), self.T)

    def test_day_sach_moi_khuon(self):
        dong = next(x for x in self.T.splitlines() if x.startswith("| X12 |"))
        self.assertIn("mọi khuôn", dong)
        self.assertNotIn("chỉ chấm tập khai", dong)
        self.assertIn("bàn gỗ trơn", dong)

    def test_dan_nguoi_cham_dung_giong_da_doc(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "e.json").write_text("{}", encoding="utf-8")
            r = types.SimpleNamespace(out=d, ep_json=d / "e.json")
            self.assertIn("5.2", ME.ghi_chu_toc_do(r))  # chưa có giọng: theo giọng chính của kênh
            (d / "_work").mkdir()
            (d / "_work" / "voice_report.json").write_text(json.dumps({"summary": {"giong": {"khoa": "vieneu", "ten": "Hải Đăng"}}}), encoding="utf-8")
            self.assertRegex(ME.ghi_chu_toc_do(r), r"Hải Đăng.*4\.5")


class ChoNguoiCham(unittest.TestCase):
    def test_qua_15_phut_thi_chuyen_model(self):
        self.assertEqual(BS["gioi_han"]["cho_cham_giay"], 900)
        so, goi = D.So(), []

        def lam(m):
            goi.append(m.khoa)
            if m.khoa == "neon":
                raise D.LoiModel(D.QUA_GIO, "chậm")
            return {"text": "ok"}
        with mock.patch.object(D, "khong_goi", return_value=None), mock.patch.object(D, "can_nhuong", return_value=None):
            D.chay_buoc("cham_video", lam, so=so)
            self.assertEqual(goi, ["neon", "opus"])
            with self.assertRaises(D.DungModel):  # bước khác vẫn dừng như cũ
                D.chay_buoc("soat_loi", lam, so=D.So())

    def test_agy_bi_cat_dung_han(self):
        import neon
        with tempfile.TemporaryDirectory() as d, mock.patch.object(neon, "VH_HOME", Path(d)), mock.patch.object(neon.vh_paths, "out_root", return_value=Path(d)), \
                mock.patch.object(D, "_cam_goi"), mock.patch.object(D, "_chan_da_tat"), \
                mock.patch.object(neon.subprocess, "run", return_value=types.SimpleNamespace(returncode=0, stdout='{"status":"SUCCESS","response":"{}"}', stderr="")) as g:
            neon.run("zz", "k5", "x", [], timeout=900)
        self.assertEqual(g.call_args.kwargs["timeout"], 900)
        self.assertIn("870s", g.call_args.args[0])


class TienOpus(unittest.TestCase):
    def test_opus_soat_nguon_thay_gemini_duoc_tinh_mot_lan(self):
        so = D.So()
        with mock.patch.object(D, "khong_goi", side_effect=lambda m, s: "hết" if m.khoa == "neon" else None), mock.patch.object(D, "can_nhuong", return_value=None):
            D.chay_buoc("nghien_cuu", lambda m: {"text": "x", "usd": 0.4, "id_that": "claude-opus-5-6"}, so=so, ten="research")
            D.chay_buoc("soat_loi", lambda m: {"text": "x", "usd": 0.1}, so=so, ten="c0", viet={"x"})  # bước này luồng tự ghi
            D.chay_buoc("doi_chieu", lambda m: {"text": "x", "usd": 0.2}, so=so, ten="truoc_dang", viet={"x"})
        r = types.SimpleNamespace(s={"ai_calls": {"opus": 0, "neon": 0}}, so=so)
        ME.chi_them(r)
        ME.chi_them(r)
        self.assertEqual(r.s["opus_cost_usd"], 0.6)
        self.assertEqual([c["name"] for c in r.s["claude_calls"]], ["nghien_cuu:research", "doi_chieu:truoc_dang"])
        self.assertIn("~$0.40", next(x for x in D.bang_md(so) if "Nghiên cứu" in x))

    def test_nghien_cuu_chay_rieng_truoc_khong_mat_so(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ME.vh_paths, "out_root", return_value=Path(d)):
            mk = Path(d) / "zz_so" / "_make"
            mk.mkdir(parents=True)
            D.So(mk / "model_dung.jsonl").ghi(viec="goi", buoc="nghien_cuu", model="opus", id="opus", ten="research", ket="ok", sec=3, usd=0.5)
            r = ME.Run("zz_so", False)
            ME.chi_them(r)
            self.assertEqual(r.s["opus_cost_usd"], 0.5)
            r.save()
            self.assertEqual(ME.Run("zz_so", False).so.doc(), [])  # chạy mới lần hai: sổ cũ cất đi như trước


class BangSo(unittest.TestCase):
    def test_muc_cu_len_the(self):
        self.assertEqual(BS["cu"]["tuong_tac_toi_da_v6"], 8)
        self.assertNotIn('"tuong_tac_toi_da": 8', (ROOT / "scripts/qa_safe.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
