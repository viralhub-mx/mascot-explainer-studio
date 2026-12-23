"""Ngoại lệ khai theo tập (scripts/ngoai_le.py): tập khai đủ người, ngày, nguyên văn thì mọi cổng độ dài theo khoảng của tập;
tập không khai (hoặc khai thiếu) giữ y ngưỡng cũ. Không mạng, không gọi Opus / Neon."""
import copy
import json
import os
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
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import ngoai_le as NL  # noqa: E402

NLE = {"thoiLuong": [45, 125], "tiengMoiCau": [5, 25], "soCau": [30, 30],
       "choPhep": {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "Video có thể dài hơn quy định thông thường nếu cần"}}
DAI = "Từ năm trăm người đăng ký và đủ ba nghìn giờ xem trong một năm, kênh có thể nhận tiền ủng hộ từ khán giả."  # 25 tiếng
VUA = "Bạn mở kênh rồi đăng một video mỗi tuần."


def mau():
    d = ROOT / "examples" / "khuon_v6_thue_nha_thau"
    return tuple(json.loads((d / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


class Khai(unittest.TestCase):
    def test_khong_khai_la_so_cu(self):
        for d in (None, {}, {"khuon": "v6"}):
            self.assertEqual(NL.khoang(d), ((45, 60), (7, 12), 14, (15, 20), False))
        self.assertEqual(NL.nhac({"khuon": "v6"}), [])

    def test_khai_du(self):
        k = NL.khoang({"khuon": "v6", "ngoaiLe": NLE})
        self.assertEqual(k, ((45, 125), (5, 25), 25, (30, 30), True))
        self.assertIn("nếu cần", NL.nhac({"khuon": "v6", "ngoaiLe": NLE})[0])

    def test_thieu_hoac_sai_thi_coi_nhu_khong_khai(self):
        hong = []
        for k in ("nguoi", "ngay", "nguyenVan"):
            for v in (None, " "):
                x = copy.deepcopy(NLE)
                x["choPhep"][k] = v
                hong.append(x)
        hong += [{**NLE, "choPhep": None}, {**NLE, "choPhep": {**NLE["choPhep"], "ngay": "23/12"}}, {**NLE, "thoiLuong": [125, 45]},
                 {**NLE, "tiengMoiCau": 25}, {**NLE, "soCau": ["30", "30"]}, {"choPhep": NLE["choPhep"]}, "125"]
        for x in hong:
            d = {"khuon": "v6", "ngoaiLe": x}
            self.assertEqual(NL.khoang(d), NL.CU, x)
            self.assertTrue(NL.nhac(d)[0].startswith("cảnh báo: mục ngoaiLe không dùng được"), x)

    def test_chi_khuon_v6(self):
        self.assertEqual(NL.khoang({"khuon": "v5", "ngoaiLe": NLE}), NL.CU)

    def test_khai_mot_khoang_thi_khoang_khac_giu_nguyen(self):
        k = NL.khoang({"khuon": "v6", "ngoaiLe": {"thoiLuong": [45, 90], "choPhep": NLE["choPhep"]}})
        self.assertEqual(k, ((45, 90), (7, 12), 14, (15, 20), True))


class CongLoi(unittest.TestCase):
    def lint(self, cau, nl=None, v6=True):
        with tempfile.TemporaryDirectory() as d:
            nar = {"parts": [{"part": "hook", "cau": cau[:2]}, {"part": "than", "cau": cau[2:-1]}, {"part": "cta", "cau": cau[-1:]}], **({"ngoaiLe": nl} if nl else {})}
            return [e for e in ME.narration_lint(types.SimpleNamespace(id="zz", v6=v6, ep_dir=Path(d)), nar)]

    def test_30_cau_dai(self):
        cau = [DAI, *[VUA] * 28, VUA]
        self.assertFalse([e for e in self.lint(cau, NLE) if not e.startswith("cảnh báo")])
        self.assertFalse(any("chuẩn" in e for e in self.lint(cau, NLE)))
        for nl, v6 in ((None, True), ({**NLE, "choPhep": {}}, True), (NLE, False)):
            t = " | ".join(self.lint(cau, nl, v6))
            self.assertRegex(t, r"câu ngoài 7–12 từ: câu 1 \(25 từ\)")
            self.assertRegex(t, r"ngoài 45–60 s \(30 câu\)")
            self.assertIn("30 câu (chuẩn 15–20)", t)

    def test_ngoai_le_van_co_tran(self):
        t = " | ".join(self.lint([DAI + " Hết.", *[DAI] * 28, VUA], NLE))
        self.assertIn("câu ngoài 5–25 từ: câu 1 (26 từ)", t)
        self.assertIn("ngoài 45–125 s", t)
        self.assertTrue(ME.is_word_error("câu ngoài 5–25 từ: câu 1 (26 từ)") and ME.is_word_error("câu ngoài 7–12 từ: câu 1 (26 từ)"))

    def test_khong_noi_tu_kho(self):
        self.assertTrue(any("«đều»" in e and not e.startswith("cảnh báo") for e in self.lint(["Bạn nhớ đăng video đều mỗi tuần nhé.", *[VUA] * 29], NLE)))

    def test_validate_theo_narration_json(self):
        """episode.json tự khai mà narration.json không khai thì không có hiệu lực, và ngược lại"""
        with tempfile.TemporaryDirectory() as d:
            ep, C = mau()
            p = Path(d) / ep["id"]
            p.mkdir()
            ep["segments"][0]["phrases"][1]["text"] = DAI
            def loi(ep_nl, nar_nl):
                for f, o in (("episode.json", {**ep, **({"ngoaiLe": ep_nl} if ep_nl else {})}), ("canh.json", C), ("narration.json", {"parts": [], **({"ngoaiLe": nar_nl} if nar_nl else {})})):
                    (p / f).write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
                return any("câu ngoài" in e for e in ME.validate(p / "episode.json"))
            self.assertTrue(loi(None, None))
            self.assertTrue(loi(NLE, None))
            self.assertFalse(loi(None, NLE))
            self.assertTrue(NL.dong_bo(p / "episode.json"))
            self.assertEqual(json.loads((p / "episode.json").read_text())["ngoaiLe"], NLE)
            self.assertFalse(NL.dong_bo(p / "episode.json"))


class LoiNhac(unittest.TestCase):
    CU = r"7–12 (từ|TỪ)|45–60 (giây|s)\b|~50 (giây|s)\b|15–20 câu|cuối ≤ 14"

    def test_moi_loi_nhac_theo_ngoai_le(self):
        k = NL.khoang(NARR := {"ngoaiLe": NLE}, True)
        for f in (lambda x: ME.writer_system_file(True, x), ME.narration_system_file):
            cu, moi = f(NL.CU).read_text(encoding="utf-8"), f(k).read_text(encoding="utf-8")
            self.assertRegex(cu, self.CU)
            self.assertNotRegex(moi, self.CU)
            self.assertIn("KHÔNG rút ngắn", moi)
            self.assertNotIn("NGOẠI LỆ CỦA TẬP", cu)
        self.assertEqual(ME.khoang_tap(types.SimpleNamespace(v6=True, ep_dir=Path("/khong/co"), ep_json=Path("/khong/co/e.json"))), NL.CU)
        self.assertEqual(NL.theo("7–12 từ", NL.CU), "7–12 từ")
        self.assertTrue(NARR)

    def test_loc_van_phong(self):
        k = NL.khoang({"khuon": "v6", "ngoaiLe": NLE})
        moi = DAI.replace("có thể", "sẽ được")
        self.assertIsNone(ai_style.check_edit(1, 30, DAI, moi, False, None, k))
        self.assertIn("cần 7–12", ai_style.check_edit(1, 30, VUA, moi, False, None) or "")

    def test_opus_khong_tu_khai_va_khong_lam_mat(self):
        with tempfile.TemporaryDirectory() as d:
            r = types.SimpleNamespace(id="zz", v6=True, ep_dir=Path(d), ep_json=Path(d) / "episode.json", s={"topic": "x"})
            tra = json.dumps({"parts": [{"part": "hook", "cau": [VUA]}], "ngoaiLe": {**NLE, "thoiLuong": [1, 999]}}, ensure_ascii=False)
            with mock.patch.object(ME, "call_opus", return_value=(True, tra)):
                self.assertNotIn("ngoaiLe", ME.opus_narration(r, "t", "n"))
                self.assertEqual(ME.opus_narration(r, "t", "n", current={"parts": [], "ngoaiLe": NLE})["ngoaiLe"], NLE)

    def test_narration_md(self):
        nar = {"id": "zz", "parts": [{"part": "hook", "cau": [VUA]}], "ngoaiLe": NLE}
        self.assertIn("5–25 từ, câu cuối ≤ 25", nr.to_md(nar, {"v6": True}))
        nar.pop("ngoaiLe")
        self.assertIn("7–12 từ, câu cuối ≤ 14", nr.to_md(nar, {"v6": True}))


class Dung(unittest.TestCase):
    def test_do_dai_video(self):
        ep, C = mau()
        for nl, dur, dat in ((None, 62, True), (None, 62.5, False), (NLE, 110, True), (NLE, 125.5, False)):
            e = {**ep, **({"ngoaiLe": nl} if nl else {})}
            k6, mix = K.ghep(e, C, K._caps_gia(e))
            self.assertEqual("dai" in k6, bool(nl))
            k6["dur"] = dur
            loi = [x for x in K.soat(k6, mix) if x.startswith("video ")]
            self.assertEqual(not loi, dat, loi)

    def test_cong_s8(self):
        import qa_safe
        ep = mau()[0]
        self.assertEqual([qa_safe.khung_dai(x) for x in (None, ep, {**ep, "ngoaiLe": {**NLE, "choPhep": {}}}, {**ep, "ngoaiLe": NLE})],
                         [(45, 60), (45, 60), (45, 60), (45, 125)])


if __name__ == "__main__":
    unittest.main()
