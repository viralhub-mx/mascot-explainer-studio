"""Luật độ dài Sếp chốt 26/12/2026, mọi khuôn: 45–60 giây là ưu tiên; trên 60 và dưới 120 giây chỉ nhắc; từ 120 giây thì chặn. Không mạng, không giọng, không render."""
import contextlib
import io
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
import compose_scene as CS  # noqa: E402
import dry_check  # noqa: E402
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import nhac  # noqa: E402
import ngoai_le as NL  # noqa: E402
import qa_safe  # noqa: E402
import run_qa  # noqa: E402
from bang_so import BS  # noqa: E402
from script_lint import lint_script  # noqa: E402

MOC = {44: "ngan", 45: "dat", 60: "dat", 61: "nhac", 119: "nhac", 120: "chan"}
HO_V6 = {"v6": "mau_v6_dong_goi", "cu_ga": "mau_cu_ga_gio_qua", "cu_ke": "mau_cu_ke_quay_banh"}
KHUON = (None, "v5", *HO_V6)
VUA = "Bạn mở kênh rồi đăng một video cho người xem."  # 10 từ


def im(f, *a, **k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        return f(*a, **k), o.getvalue()


class MocGiay(unittest.TestCase):
    def moi(self, khuon=KHUON):
        for k in khuon:
            for giay, kq in MOC.items():
                with self.subTest(khuon=k or "khuôn cũ", giay=giay):
                    yield k, giay, kq

    def test_luat(self):
        for _, giay, kq in self.moi((None,)):
            self.assertEqual((NL.trong(giay), NL.qua_tran(giay), bool(NL.nhac_dai(giay))), (kq in ("dat", "nhac"), kq == "chan", kq == "nhac"))
        self.assertTrue(NL.trong(119.97) and NL.nhac_dai(119.97))

    def test_soat_canh_ho_v6(self):
        """bộ dựng v6, cu_ga, cu_ke: soat() báo lỗi thì dung_v6 dừng, dòng «(nhắc)» thì chạy tiếp"""
        for k, giay, kq in self.moi(HO_V6):
            ep, C = (json.loads((ROOT / "examples" / HO_V6[k] / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
            k6, mix = K.ghep(ep, C, K._caps_gia(ep, C))
            k6["dur"] = giay
            ds = [x for x in K.soat(k6, mix) if x.removeprefix("(nhắc) ").startswith("video ")]
            self.assertEqual([x.startswith("(nhắc)") for x in ds], {"dat": [], "nhac": [True]}.get(kq, [False]), ds)
            self.assertEqual(any(NL.QUA_TRAN in x for x in ds), kq == "chan")

    def test_cong_s8(self):
        for k, giay, kq in self.moi():
            self.assertEqual(NL.trong(giay, qa_safe.khung_dai({"khuon": k} if k else {})), kq in ("dat", "nhac"))
        self.assertNotIn("S8", qa_safe.CANH_BAO)  # S8 là cổng chặn

    def test_d1_va_g3_khuon_cu(self):
        for _, giay, kq in self.moi((None, "v5")):
            self.assertEqual(dry_check.d1(giay)["pass"], kq in ("dat", "nhac"))
            g = run_qa.g3_do_dai(giay)
            self.assertEqual((g["pass"], g["qua_tran"], bool(g["nhac"])), (kq in ("dat", "nhac"), kq == "chan", kq == "nhac"))
            self.assertEqual(ME.is_word_gate("G3_length", g), kq in ("ngan", "chan"))

    def test_g3_chan_tu_120(self):
        """G3 vốn chỉ cảnh báo: quá trần thì phải vào nhóm chặn, dưới sàn thì vẫn như cũ"""
        s = (ROOT / "scripts" / "run_qa.py").read_text(encoding="utf-8")
        self.assertRegex(s, r'if k == "G3_length" and g\["qua_tran"\]:\n\s+g\["blocking"\] = True')
        self.assertFalse(any("G3_length" in x for x in run_qa.CORE_GATES.values()))

    def test_c2_ma_thoat_3(self):
        """compose_scene (khuôn cũ, v5): từ 120 giây luôn thoát 3; dưới 45 giây chỉ khi VH_STRICT_RULES=1"""
        for strict in ("", "1"):
            for k, giay, kq in self.moi((None, "v5")):
                scene = {"beats": [], "probes": [], "durationSec": giay, "lastSpeechEnd": giay - 2, **({"_length_error": NL.loi_dai(giay)} if NL.loi_dai(giay) else {})}
                with tempfile.TemporaryDirectory() as d:
                    for f in ("e.json", "t.json"):
                        (Path(d) / f).write_text(json.dumps({"id": "zz"}), encoding="utf-8")
                    ma = 0
                    with mock.patch.object(CS, "compose", return_value=scene), mock.patch.object(CS, "RULE_WARNINGS", []), mock.patch.dict(os.environ, VH_STRICT_RULES=strict), \
                            mock.patch.object(sys, "argv", ["x", f"{d}/e.json", "--timings", f"{d}/t.json", "--out", f"{d}/s.json"]):
                        try:
                            im(CS.main)
                        except SystemExit as e:
                            ma = e.code
                    self.assertEqual(ma, 3 if kq == "chan" or (kq == "ngan" and strict) else 0)
                    canh_bao = json.loads((Path(d) / "s.json").read_text(encoding="utf-8"))["_warnings"]
                    self.assertEqual(bool(canh_bao), kq != "dat")

    def test_loi_uoc(self):
        for _, giay, kq in self.moi((None,)):
            e = ME.kiem_uoc(giay, 30)
            self.assertEqual([x.startswith("cảnh báo: ") for x in e], {"dat": [], "nhac": [True]}.get(kq, [False]), e)
            self.assertTrue(all(ME.is_word_error(x) for x in e if not x.startswith("cảnh báo: ")))

    def test_script_lint(self):
        """trên 60 giây: có nhắc mà không trừ điểm; quá trần: không đạt"""
        def bai(n):
            return lint_script("\n".join([VUA.replace("Bạn mở", "Nhưng mở")] * n))  # có «nhưng» để không vướng luật giữ người xem
        for n, dau, dat in ((18, None, True), (30, "(nhac)", True), (46, "(nhac)", True), (47, "Qua dai", False)):
            r = bai(n)
            dai = [x for x in r["issues"] if x.startswith(("(nhac)", "Qua "))]
            self.assertEqual([x.split(" (")[0].startswith(dau) for x in dai] if dau else dai, [True] if dau else [], r)
            self.assertEqual(r["verdict"] == "PASS", dat, r)


class SoCau(unittest.TestCase):
    def test_tang_theo_do_dai(self):
        self.assertEqual([NL.so_cau(x) for x in (None, 45, 60, 75, 90, 120)], [(15, 20), (15, 20), (15, 20), (21, 26), (27, 32), (39, 44)])


class LoiNhac(unittest.TestCase):
    def test_chu_de_va_nghien_cuu(self):
        import research
        import topics
        for t in (topics.NEON_PROMPT, topics.CUA_PROMPT, topics.CHAM_PROMPT, research.PROMPT):
            self.assertIn("{do_dai}", t)
            self.assertNotIn("45–60", t)
        self.assertEqual(NL.do_dai_chu(), "nhắm 45–60 giây, dài nhất dưới 120 giây")

    def test_khong_con_so_45_60_viet_cung_trong_cong(self):
        for f in ("compose_scene", "dry_check", "run_qa", "qa_safe", "khuon6", "khuon_cu_ga", "script_lint", "make_episode"):
            s = (ROOT / "scripts" / f"{f}.py").read_text(encoding="utf-8")
            self.assertFalse(re.search(r"target_m(in|ax)_sec|\(45, 6[02]\)|dai_max\"\]", s), f)

    def test_cho_phep_rieng_so_tu_van_nham_45_60(self):
        k = NL.khoang({"khuon": "v6", "ngoaiLe": {"tiengMoiCau": [5, 25], "choPhep": {"nguoi": "Sếp", "ngay": "2026-12-26", "nguyenVan": "được"}}})
        t = NL.theo("45–60 giây, 15–20 câu, 7–12 từ", k)
        self.assertTrue(t.startswith("45–60 giây, 15–20 câu, 5–25 từ"), t)


class LuongQuaTran(unittest.TestCase):
    def test_kho_cu_bao_ro_khi_thoat_3(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "episode.json"
            p.write_text("{}", encoding="utf-8")
            r = types.SimpleNamespace(v6=False, ep_json=p, mk=Path(d), cap_time=lambda: None, step=lambda *a: None)
            with mock.patch.object(ME, "ai_images", return_value=[]), mock.patch.object(ME, "build", return_value=3), \
                    mock.patch.object(ME, "stop", side_effect=InterruptedError) as st, self.assertRaises(InterruptedError):
                ME._stills_and_dry(r, [1, 1])
            self.assertIn("dưới 120", st.call_args[0][2])


class NhacDai(unittest.TestCase):
    def test_uu_tien_bai_du_dai(self):
        kho = {b["file"]: max(map(nhac._dai, b["doan"])) for b in K.doc_kho("nhac")["bai"]}
        for kk in K.doc_kho("nhac")["khong_khi"]:
            cung = [b["file"] for b in K.doc_kho("nhac")["bai"] if b["khong_khi"] == kk]
            self.assertEqual(nhac.chon_bai(kk, [], BS["video"]["dai_max"]), nhac.chon_bai(kk, []))  # bài tới 60 giây: chọn y như trước
            for dai in (75, 100, 119):
                if any(kho[f] >= dai for f in cung):
                    self.assertGreaterEqual(kho[nhac.chon_bai(kk, [], dai)["file"]], dai, (kk, dai))


if __name__ == "__main__":
    unittest.main()
