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
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import ngoai_le as NL  # noqa: E402

NLE = {"thoiLuong": [45, 125], "tiengMoiCau": [5, 25], "soCau": [30, 30],
       "choPhep": {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "Video có thể dài hơn quy định thông thường nếu cần"}}
DAI = "Nếu bạn gói bình gốm bằng ba lớp giấy và chèn kín bốn góc thùng, kiện hàng có thể đi đường xa mà không vỡ."  # 25 tiếng
VUA = "Bạn mở kênh rồi đăng một video mỗi tuần."


def mau():
    d = ROOT / "examples" / "mau_v6_dong_goi"
    return tuple(json.loads((d / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


class Khai(unittest.TestCase):
    def test_khong_khai_la_so_cu(self):
        for d in (None, {}, {"khuon": "v6"}):
            self.assertEqual(NL.khoang(d), ((45, 120), False))
        self.assertEqual(NL.nhac({"khuon": "v6"}), [])

    def test_khai_du(self):
        k = NL.khoang({"khuon": "v6", "ngoaiLe": NLE})
        self.assertEqual(k, ((45, 125), True))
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
        self.assertEqual(k, ((45, 120), True))  # [45, 90] nằm trong luật chung: không siết


class CongLoi(unittest.TestCase):
    def lint(self, cau, nl=None, v6=True):
        with tempfile.TemporaryDirectory() as d:
            nar = {"parts": [{"part": "hook", "cau": cau[:2]}, {"part": "than", "cau": cau[2:-1]}, {"part": "cta", "cau": cau[-1:]}], **({"ngoaiLe": nl} if nl else {})}
            return [e for e in ME.narration_lint(types.SimpleNamespace(id="zz", v6=v6, ep_dir=Path(d)), nar)]

    def test_ngoai_le_van_co_tran(self):
        dai = [DAI + " Hết.", *[DAI] * 20, VUA]
        self.assertIn("ngoài khung 45–125 s", " | ".join(self.lint(dai, NLE)))
        self.assertIn("ngoài khung từ 45 tới dưới 120 s", " | ".join(self.lint(dai)))

    def test_so_tu_so_cau_khong_con_la_luat(self):
        cau = [DAI, *[VUA] * 28, VUA]
        for nl, v6 in ((None, True), (NLE, True), ({**NLE, "choPhep": {}}, True), (NLE, False)):
            self.assertFalse([e for e in self.lint(cau, nl, v6) if "câu ngoài" in e or "chuẩn" in e or not e.startswith("cảnh báo")], nl)


class HieuLuc(unittest.TestCase):
    def test_theo_narration_json(self):
        """episode.json tự khai mà narration.json không khai thì không có hiệu lực, và ngược lại"""
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "episode.json"

            def dai(ep_nl, nar_nl):
                for f, nl in (("episode.json", ep_nl), ("narration.json", nar_nl)):
                    (Path(d) / f).write_text(json.dumps({"khuon": "v6", "parts": [], **({"ngoaiLe": nl} if nl else {})}), encoding="utf-8")
                return NL.khoang(NL.theo_loi(json.loads(p.read_text(encoding="utf-8")), Path(d))).dai
            self.assertEqual([dai(None, None), dai(NLE, None), dai(None, NLE)], [(45, 120), (45, 120), (45, 125)])
            self.assertTrue(NL.dong_bo(p))
            self.assertEqual(json.loads(p.read_text())["ngoaiLe"], NLE)
            self.assertFalse(NL.dong_bo(p))


class DungKhuonCuaTap(unittest.TestCase):
    """lỗi 26/12/2026: tập khai ngoaiLe bị gán cứng khuôn v6, canh.json của cu_ga / cu_ke bị quét thô, mốc "S15+1.3" thành số trên màn hình"""
    MAU = {"v6": "mau_v6_dong_goi", "cu_ga": "mau_cu_ga_gio_qua", "cu_ke": "mau_cu_ke_quay_banh"}
    KHAI = {"thoiLuong": [45, 120], "lyDo": "cắt nữa thì người xem làm sai bước"}

    def tap(self, d, khuon, nl, sua=None):
        """file của tập ví dụ đặt trong thư mục tạm -> số lạ trên màn hình"""
        ep, C = (json.loads((ROOT / "examples" / self.MAU[khuon] / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
        if khuon != "v6":  # mốc có hai chữ số, như tập thật
            next(c for c in C["canh"] if c.get("cau") == 15)["lop"].append({"hoi": "?", "x": 900, "y": 640, "luc": "S15+1.3"})
        if sua:
            sua(C)
        for f, o in (("canh.json", C), ("research.json", {"facts": []}), ("narration.json", {"parts": [], **({"ngoaiLe": nl} if nl else {})})):
            (Path(d) / f).write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
        return [e for e in ME.lint_numbers(NL.theo_loi(ep, Path(d)), Path(d)) if "số trên màn" in e]

    def test_kiem_loi_khong_nham_moc_thanh_so(self):
        """3 khuôn × không khai, khai kiểu cũ (lyDo), Sếp cho phép"""
        for khuon in self.MAU:
            for nl in (None, self.KHAI, NLE):
                with self.subTest(khuon=khuon, ngoaiLe=nl and sorted(nl)), tempfile.TemporaryDirectory() as d:
                    self.assertEqual(self.tap(d, khuon, nl), [])

    def test_so_khong_nguon_van_bi_chan(self):
        """sửa nhầm khuôn không được làm mất cổng: số thật trên cảnh, không nguồn, không VÍ DỤ thì vẫn báo"""
        def so_la(C):
            c = next(c for c in C["canh"] if c.get("cau") == 3)
            c.pop("viDu", None)
            c["lop"].append({"the": "Phí 77 đô", "x": 540, "y": 600})
        for khuon in ("cu_ga", "cu_ke"):
            with self.subTest(khuon=khuon), tempfile.TemporaryDirectory() as d:
                self.assertTrue([e for e in self.tap(d, khuon, NLE, sua=so_la) if "Phí 77 đô" in e and "«77»" in e])


class LoiNhac(unittest.TestCase):
    def test_khong_tap_thi_luat_chung(self):
        self.assertEqual(ME.khoang_tap(types.SimpleNamespace(v6=True, ep_dir=Path("/khong/co"), ep_json=Path("/khong/co/e.json"))), NL.CU)

    def test_viet_lai_khong_lam_mat_ngoai_le(self):
        with tempfile.TemporaryDirectory() as d:
            r = types.SimpleNamespace(id="zz", v6=True, ep_dir=Path(d), ep_json=Path(d) / "episode.json", s={"topic": "x"})
            with mock.patch.object(ME, "hoi_viet", return_value={"text": " ".join([VUA] * 8)}):
                self.assertNotIn("ngoaiLe", ME.viet_ca_bai(r, "n"))
                self.assertEqual(ME.viet_ca_bai(r, "n", cu={"parts": [], "ngoaiLe": NLE})["ngoaiLe"], NLE)

    def test_narration_md(self):
        nar = {"id": "zz", "parts": [{"part": "hook", "cau": [VUA]}], "ngoaiLe": NLE}
        self.assertIn("video 45–125 s", nr.to_md(nar, {"v6": True}))
        nar.pop("ngoaiLe")
        self.assertNotIn("NGOẠI LỆ", nr.to_md(nar, {"v6": True}))


class Dung(unittest.TestCase):
    def test_do_dai_video(self):
        ep, C = mau()
        for nl, dur, dat in ((None, 119.9, True), (None, 120, False), (NLE, 124, True), (NLE, 125.5, False)):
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
                         [(45, 120), (45, 120), (45, 120), (45, 125)])


if __name__ == "__main__":
    unittest.main()
