"""27/12/2026: các lỗi luồng người QC độc lập tìm ra. Câu mẫu tự bịa."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("VH_MODE", "edit")
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import build_audio as BA  # noqa: E402
import giong_eleven as GE  # noqa: E402
import make_episode as ME  # noqa: E402
import setup_tools  # noqa: E402
import vh_paths  # noqa: E402
import vi_text as VT  # noqa: E402
import test_giong_eleven as TG  # noqa: E402
from bang_so import BS  # noqa: E402


class NgheLai(unittest.TestCase):
    """cổng giọng: hai cách viết của cùng một cách đọc thì qua, đọc sai thật vẫn chặn"""

    def sai(self, loi, nghe):
        return VT.both_wrong(loi, nghe, nghe)

    def test_cho_dat_dau_thanh(self):
        for a, b in (("hoá", "hóa"), ("xoá", "xóa"), ("toà", "tòa"), ("thoả", "thỏa"), ("khoẻ", "khỏe"), ("thuỷ", "thủy"), ("hoạ", "họa"), ("uỷ", "ủy")):
            for loi, nghe in ((a, b), (b, a)):
                self.assertEqual(self.sai(f"Mình thấy {loi} rồi mới gửi.", f"mình thấy {nghe} rồi mới gửi"), [], (loi, nghe))
                self.assertEqual(BA.missing_keys(f"Mình thấy {loi} rồi mới gửi.", f"mình thấy {nghe} rồi mới gửi", [BA.norm_tokens(loi, VT.load_pron())], VT.load_pron()), [])

    def test_doc_sai_that_van_chan(self):
        for loi, nghe in (("hoá", "hoà"), ("hoá", "hoa"), ("hoá", "hoán"), ("toà", "tỏa"), ("khoẻ", "khoé"), ("thuỷ", "thuý"), ("sàn", "san"), ("của", "cũa"), ("mùa", "muà"), ("xoá", "xóe")):
            self.assertTrue(self.sai(f"Mình thấy {loi} rồi mới gửi.", f"mình thấy {nghe} rồi mới gửi"), (loi, nghe))

    def test_dia_chi_web(self):
        loi = "Bạn gõ kho chấm vidu chấm com rồi bấm."
        self.assertEqual(self.sai(loi, "Bạn gõ kho.vidu.com rồi bấm."), [])
        self.assertEqual(self.sai(loi, "Bạn gõ kho chấm Vidu.com rồi bấm."), [])
        self.assertEqual(self.sai("Bạn gõ kho.vidu.com rồi bấm.", "bạn gõ kho chấm vidu chấm com rồi bấm"), [])

    def test_dia_chi_doc_sai_van_chan(self):
        loi = "Bạn gõ kho chấm vidu chấm com rồi bấm."
        self.assertIn("chấm", self.sai(loi, "bạn gõ kho vidu com rồi bấm"))  # đọc thiếu chữ chấm
        self.assertTrue(self.sai(loi, "Bạn gõ kho.vidu.net rồi bấm."))
        self.assertTrue(self.sai(loi, "Bạn gõ khu.vidu.com rồi bấm."))
        self.assertEqual(self.sai("Món này 3.000 đồng.", "món này ba nghìn đồng"), [])

    def test_moc_chu_theo_ca_hai_cach_viet(self):
        w, khop = VT.align_caption("Gõ kho chấm vidu chấm com, mã hoá xong.", [("Gõ", 0, .2), ("kho.vidu.com,", .2, 1.2), ("mã", 1.2, 1.4), ("hóa", 1.4, 1.6), ("xong.", 1.6, 1.8)], 2.0)
        self.assertEqual(khop, 1)
        self.assertAlmostEqual(next(x for x in w if x["w"] == "hoá")["start"], 1.4)


class DemLuotDoc(TG.Nen):
    def test_them_dau_phay_khong_duoc_dem_lai_tu_dau(self):
        tran = GE.giong_doc("eleven")["tran_luot_doc"]
        self.sai = {k: ["quầy"] for k in range(9)}

        def phay(n):
            ep = TG.tap()
            if n:
                p = ep["segments"][0]["phrases"][0]
                p["ttsEleven"] = p["text"].replace(" ", ", ", n)
            return ep
        for n in range(4):
            with self.assertRaises(TG.DM.DungModel) as e:
                self.chay(phay(n))
        self.assertEqual(len(self.may.nhan), tran)
        self.assertIn(GE.HET_LUOT.strip(), str(e.exception))

    def test_dem_theo_loi_khong_theo_dau_cau(self):
        a, b, c = ({"text": "Pha trà.", "tts": "Pha trà."}, {"text": "Pha trà.", "tts": "Pha, trà."}, {"text": "Rót trà.", "tts": "Rót trà."})
        self.assertEqual(GE.khoa_loi([a]), GE.khoa_loi([b]))
        self.assertNotEqual(GE.khoa_loi([a]), GE.khoa_loi([c]))
        so = self.so
        doc = dict(viec="credit", buoc="giong", ket="ok", credit=1, khoa_loi=GE.khoa_loi([a]))
        for kho in ("k1", "k1", "k2"):
            so.ghi(**doc, kho=kho)
        self.assertEqual((GE.da_doc_ban_khac(so, GE.khoa_loi([b]), Path("k2")), GE.da_doc_ban_khac(so, GE.khoa_loi([c]), Path("k2"))), (2, 0))
        so.ghi(viec="tu_dau", buoc="giong")  # --fresh-tts: người dùng chủ động cho đọc thêm
        self.assertEqual(GE.da_doc_ban_khac(so, GE.khoa_loi([b]), Path("k2")), 0)

    def test_con_cau_sai_chu_thi_khong_them_dau_phay(self):
        nhanh = "«Pha trà thế này.» đọc nhanh 6.1 tiếng/giây, trần 5.2"
        for so in (nhanh + " · «Rót ra chén.» sai rót", GE.HET_LUOT + nhanh):
            with mock.patch.object(ME, "writer") as w:
                self.assertFalse(ME.sua_doc_nhanh(mock.Mock(no_fix=False, s={}), so))
                w.assert_not_called()


class SuaCanh(unittest.TestCase):
    """mọi lượt máy sửa file cảnh sau khi khoá lời đều qua --validate"""

    def chay(self, *lan, khoa="a"):
        r = types.SimpleNamespace(ep_json=Path("episodes/bai_thu/episode.json"), s={"locked_sha": khoa}, save=lambda: None)
        with mock.patch.object(ME, "validate", side_effect=[list(x) for x in lan]), mock.patch.object(ME, "call_opus", return_value=(True, "")) as o, \
                mock.patch.object(ME.NL, "dong_bo"), mock.patch.object(ME, "bo_bua_cuoi"), mock.patch.object(ME, "dat_cum", return_value=[]), \
                mock.patch.object(ME, "locked_split", side_effect=lambda r, n, e, f: e), mock.patch.object(ME, "enforce_lock"), \
                mock.patch.object(ME, "stop", side_effect=SystemExit) as st, mock.patch.object(ME, "manual_stop", side_effect=SystemExit) as self.tay:
            with contextlib.suppress(SystemExit):
                ME.writer(r, "sửa", "x")
        self.viec = [c[0][1] for c in o.call_args_list]
        return [c[0][2] for c in o.call_args_list], st, r

    def test_con_loi_thi_tra_lai_roi_moi_dung(self):
        L = ["canh.json: chữ «Một nhãn rất dài» quá dài"]
        self.assertEqual(self.chay([], [], [])[0], ["x"])
        self.assertEqual(self.chay([], L, [], [])[0], ["x", "x_fix"])
        goi, st, _ = self.chay([], L, L, L, [])
        self.assertEqual(goi, ["x", "x_fix", "x_fix2"])
        st.assert_not_called()
        goi, st, r = self.chay([], L, L, L, L)
        self.assertEqual(st.call_args[0][1], 7)
        self.assertIn("quá dài", st.call_args[0][3])
        self.assertEqual(r.s["loi_canh_con"], L)

    def test_truoc_khi_khoa_cung_duoc_hai_luot(self):
        """sửa ảnh hiện ngắn làm thẻ thành trùng tập trước: phải được sửa thêm một lượt, không dừng chờ người"""
        A, B = ["ảnh a.jpg chỉ hiện khoảng 1.5 giây"], ["chống lặp: loại thẻ thân bài trùng"]
        goi, _, _ = self.chay(A, B, [], khoa=None)
        self.assertEqual(goi, ["x", "x_fix", "x_fix2"])
        self.assertIn(B[0], self.viec[2])
        for v in self.viec[1:]:  # nhắc đúng lệnh tự kiểm được phép gõ
            self.assertIn("`.venv/bin/python scripts/make_episode.py --validate episodes/bai_thu/episode.json`", v)
        self.tay.assert_not_called()
        goi, _, _ = self.chay(A, B, B, khoa=None)
        self.assertEqual(len(goi), 3)
        self.tay.assert_called_once()

    def test_loi_co_san_cua_tap_cu_khong_lam_dung(self):
        L = ["luật mới mà tập cũ chưa theo"]
        goi, st, _ = self.chay(L, L, L, L)
        self.assertEqual(goi, ["x", "x_fix"])
        st.assert_not_called()


class DungSom(unittest.TestCase):
    def phieu(self, n, diem, **k):
        return {"round": n, "diem": diem, "pass": diem >= 85, "gates_ok": True, "diem_phan": {**BS["cham"]["phan"], "3": 5, "4": 10}, **k}

    def r(self, *diem):
        return types.SimpleNamespace(s={"qc": [self.phieu(i + 1, d) for i, d in enumerate(diem)]})

    def test_khong_tang_diem_thi_dung_va_ghi_muc_keo(self):
        for diem in ((80, 80), (80, 75), (70, 82, 82)):
            t = ME.khong_tang(self.r(*diem))
            self.assertIn("phần 3 (Hình khớp câu) 5/15, mất 10; phần 4 (Bố cục & dễ đọc) 10/15, mất 5", t, diem)
        for diem in ((80,), (80, 81), (80, 85), ()):
            self.assertEqual(ME.khong_tang(self.r(*diem)), "", diem)

    def test_phieu_bo_khong_tinh(self):
        r = self.r(80, 60)
        r.s["qc"][1]["bo"] = "tả sai"
        self.assertEqual(ME.khong_tang(r), "")

    def test_muc_dat_giu_85(self):
        self.assertEqual(BS["cham"]["dat"], 85)


class LoiNho(unittest.TestCase):
    def test_ghi_chu_canh_ban_cu(self):
        with tempfile.TemporaryDirectory() as t:
            od = Path(t)
            self.assertIsNone(vh_paths.ghi_chu_truot(od, "t", od / "c.mp4", ["S6_safe"]))
            (od / "t-FINAL.mp4").write_bytes(b"x")
            (od / "c.mp4").write_bytes(b"y")
            chu = vh_paths.ghi_chu_truot(od, "t", od / "c.mp4", ["S6_safe"]).read_text(encoding="utf-8")
            self.assertIn("t-FINAL.mp4: thuộc lần dựng trước", chu)
            self.assertIn("TRƯỢT cổng máy (S6_safe)", chu)
            vh_paths.bo_ghi_chu(od, "t")
            self.assertEqual(list(od.glob("*.txt")), [])

    def test_soat_may_thieu_goi_khong_sap(self):
        import kiem_tieng
        with mock.patch.object(kiem_tieng, "bang", side_effect=ModuleNotFoundError("x", name="numpy")), mock.patch.object(setup_tools, "soat", return_value=[]), \
                mock.patch.object(sys, "argv", ["x"]), mock.patch.object(vh_paths, "nho_vh_home", return_value=""), contextlib.redirect_stdout(io.StringIO()) as ra:
            self.assertEqual(setup_tools.main(), 1)
        self.assertIn("thiếu gói numpy", ra.getvalue())
        self.assertIn("--cai", ra.getvalue())

    def test_vh_home_nho_theo_may(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"HOME": t, "VH_HOME": ""}):
            vh_paths._DA_NHAC.clear()
            with contextlib.redirect_stderr(io.StringIO()) as ra:
                self.assertEqual(vh_paths.vh_home(), Path(t) / "mascot-explainer-data")
            self.assertIn("chưa nhớ chỗ nào", ra.getvalue())
            (Path(t) / "mascot-explainer-data" / "locks").mkdir(parents=True)  # thư mục mặc định rỗng có sẵn không được lấn kho đã nhớ
            (Path(t) / "kho").mkdir()
            with mock.patch.dict(os.environ, {"VH_HOME": f"{t}/kho"}):
                self.assertIn("đã nhớ", vh_paths.nho_vh_home())
                self.assertEqual(vh_paths.nho_vh_home(), "")
            self.assertEqual(vh_paths.vh_home(), (Path(t) / "kho").resolve())
            (Path(t) / "kho").rename(Path(t) / "kho2")
            with self.assertRaises(SystemExit) as e:
                vh_paths.vh_home()
            self.assertIn("không thấy thư mục dữ liệu chung", str(e.exception))

    def test_loi_bao_dung_che_do_va_khong_tro_file_rieng(self):
        for che in ("edit", "run"):
            with mock.patch.dict(os.environ, {"VH_MODE": che}):
                self.assertTrue(all(v.startswith(f"VH_MODE={che} ") for v in ME.narration_cmds("x").values()))
        for f in ("make_episode.py", "make_batch.py", "topics.py"):
            self.assertNotIn(".claude/CLAUDE.md", (ROOT / "scripts" / f).read_text(encoding="utf-8"))

    def test_resume_ma_khong_co_khong_de_lai_thu_muc(self):
        with tempfile.TemporaryDirectory() as t:
            p = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_episode.py"), "--id", "zz_khong_co_tap", "--resume"], capture_output=True, text=True,
                               env={**os.environ, "VH_MODE": "edit", "VH_OUT_ROOT": t})
            self.assertEqual(p.returncode, 2)
            self.assertIn("không có tập 'zz_khong_co_tap'", p.stdout + p.stderr)
            self.assertEqual(list(Path(t).iterdir()), [])
        self.assertFalse((ROOT / "episodes" / "zz_khong_co_tap").exists())


if __name__ == "__main__":
    unittest.main()
