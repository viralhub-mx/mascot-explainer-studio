"""27/12/2026: hình đúng câu (cu_ke), cổng khoảng trống báo đủ để sửa, bản chưa đạt không mang tên FINAL. Dữ liệu mẫu tự bịa."""
import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("VH_MODE", "edit")
sys.path.insert(0, str(ROOT / "scripts"))
import asset_tap  # noqa: E402
import doi_model as DM  # noqa: E402
import hop_cau as HC  # noqa: E402
import make_episode as ME  # noqa: E402
import qa_safe as Q  # noqa: E402
from bang_so import BS  # noqa: E402

CAPS = [{"text": "Mình có một chậu cây.", "start": 0.5, "end": 2.5}, {"text": "Tưới xong cây tươi hẳn.", "start": 2.5, "end": 4.5}]
PHIEU = {"cau": [{"cau": 1, "noi_ve": "chậu cây", "thay": "chậu cây", "hop": True},
                 {"cau": 2, "noi_ve": "cây tươi, tin vui", "thay": "cú buồn ôm ví", "hop": False, "vi_sao": "nét mặt ngược ý", "sua": "cú vui, cây xanh"}]}


class DeBai(unittest.TestCase):
    def test_de_giao_nguoi_viet_canh(self):
        self.assertIn("HÌNH ĐÚNG CÂU (chỉ nói về hình, không phải luật cho lời)", ME.WRITER_HEAD_CU_KE)
        self.assertIn("TỰ SOÁT trước khi nộp", ME.SCRIPT_TASK_CU_KE)
        for t in (ME.WRITER_HEAD_CU_GA, ME.SCRIPT_TASK_CU_GA):  # khuôn khác không đổi đề
            self.assertNotIn("HÌNH ĐÚNG CÂU", t)
            self.assertNotIn("TỰ SOÁT", t)
        ME.SCRIPT_TASK_CU_KE.format(**{k: "x" for k in __import__("re").findall(r"(?<!\{)\{(\w+)\}", ME.SCRIPT_TASK_CU_KE)})

    def test_anh_lap_chi_cach_giu_dung_vat(self):
        loi = asset_tap.anh_lap({"cau": [{"cau": 1, "anh": ["a"]}, {"cau": 3, "anh": ["a"]}]})
        self.assertIn("kéo dài cảnh đầu", loi[0])


class SoatHinh(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.od = Path(t.name)
        thua = self.od / "qc" / "soat_khung" / "thua"
        thua.mkdir(parents=True)
        (self.od / "_make").mkdir()
        for i in range(0, 150, 5):
            Image.new("RGB", (1080, 1920), (i, 90, 60)).save(thua / f"element-{i:03d}.jpeg")
        self.ep = self.od / "episode.json"
        self.ep.write_text("{}")
        (self.od / "canh.json").write_text("{}")

    def soat(self, phieu, khuon="cu_ke", moi=True):
        if moi:  # tính như lượt soát đầu của tập
            (self.od / "qc" / "hop_cau" / "hop_cau.json").unlink(missing_ok=True)
        kq = phieu if isinstance(phieu, Exception) else None
        with mock.patch.object(DM, "hoi", return_value={"parsed": phieu}) as hoi, contextlib.redirect_stdout(io.StringIO()) as ra, \
                mock.patch.object(DM, "chay_buoc", side_effect=kq or (lambda b, lam, **k: lam("m"))):
            loi = HC.soat({"id": "x", "khuon": khuon}, self.ep, CAPS, self.od, 6)
        return loi, hoi, ra.getvalue()

    def test_cau_lac_hinh_bi_tra_ve(self):
        loi, hoi, _ = self.soat(PHIEU)
        self.assertEqual(len(loi), 1)
        self.assertIn("câu 2 «Tưới xong cây tươi hẳn.»", loi[0])
        self.assertIn("cú vui, cây xanh", loi[0])
        self.assertTrue(all(f.exists() for f in hoi.call_args[1]["files"]))
        self.assertIn("KHÔNG đề nghị đổi lời", hoi.call_args[0][1])

    def test_het_luot_thi_dung_luon(self):
        for _ in range(HC.LUOT):
            self.assertTrue(self.soat(PHIEU, moi=False)[0])
        loi, hoi, _ = self.soat(PHIEU, moi=False)
        self.assertEqual(loi, [])
        hoi.assert_not_called()

    def test_da_cham_thi_khong_soat_khung_tinh_nua(self):
        (self.od / "_make" / "state.json").write_text(json.dumps({"qc": [{}]}))
        self.assertFalse(HC.con_luot(self.od))  # từ đây soát trên chính video đang chấm (soat_video)

    def test_da_qua_va_canh_khong_doi_thi_khong_hoi_lai(self):
        tot = {"cau": [{"cau": 1, "hop": True}, {"cau": 2, "hop": True}]}
        self.assertEqual(self.soat(tot)[0], [])
        self.soat(tot, moi=False)[1].assert_not_called()

    def test_khuon_khac_va_may_nhin_hong_thi_khong_chan(self):
        self.soat(PHIEU, "cu_ga")[1].assert_not_called()
        loi, _, ra = self.soat(DM.DungModel("kiem_anh", []))
        self.assertEqual(loi, [])
        self.assertIn("BỎ QUA", ra)

    def test_cu_dien_co_soat_that_va_hoi_dung_khuon(self):
        loi, hoi, _ = self.soat(PHIEU, "v6")
        self.assertEqual(len(loi), 1)
        hoi.assert_called_once()
        cau = hoi.call_args[0][1]
        self.assertIn("dạng thẻ minh hoạ", cau)
        self.assertIn("mất máy mà ảnh là máy vỡ", cau)
        self.assertIn("Câu 2: «Tưới xong cây tươi hẳn.»", cau)
        self.assertNotIn("dạng thẻ", self.soat(PHIEU, "cu_ke")[1].call_args[0][1])

    def test_phieu_thieu_cau_khong_tinh(self):
        self.assertIsNone(HC.doc_phieu({"cau": PHIEU["cau"][:1]}, 2))
        self.assertIsNone(HC.doc_phieu("gì đó", 2))

    def test_dem_luot_rieng_cu_ke_va_v6(self):
        r = types.SimpleNamespace(s={"loi_khung": True, "gate_fail": [HC.CONG]})
        self.assertEqual(ME.so_sua(r), ("hop_fixes", BS["gioi_han"]["sua_hop_cau"]))
        r.s["gate_fail"] = ["S6_safe"]
        self.assertEqual(ME.so_sua(r)[0], "khung_fixes")
        for khuon, hop, co in (("cu_ke", 0, True), ("cu_ga", 0, False), ("v6", 0, True), ("v6", BS["gioi_han"]["sua_hop_cau"], False), ("cu_ke", BS["gioi_han"]["sua_hop_cau"], False)):
            self.ep.write_text(json.dumps({"khuon": khuon}))
            r = types.SimpleNamespace(mk=self.od, out=self.od, ep_json=self.ep, v6=True, no_fix=False, s={"steps": [], "hop_fixes": hop}, save=lambda: None)
            with mock.patch.object(ME, "sh", return_value=0) as sh:
                ME.build(r, "render")
            self.assertEqual("--hop-cau" in [str(x) for x in sh.call_args[0][0]], co, khuon)


class CanhHong(unittest.TestCase):
    def chay(self, *lan, no_fix=False):
        r = mock.Mock(no_fix=no_fix, ep_json=Path("x"), s={})
        with mock.patch.object(ME, "validate", side_effect=[list(x) for x in lan]), mock.patch.object(ME, "writer") as w, \
                mock.patch.object(ME, "stop", side_effect=SystemExit) as st:
            with contextlib.suppress(SystemExit):
                ME.canh_ghep_duoc(r)
        return w, st

    def test_con_loi_thi_sua_them_khong_vang(self):
        loi = ["canh.json: chữ «Một nhãn rất dài» quá dài", "cảnh báo: gì đó"]
        w, st = self.chay(loi, ["cảnh báo: gì đó"])
        self.assertIn("quá dài", w.call_args[0][1])
        self.assertNotIn("gì đó", w.call_args[0][1])
        st.assert_not_called()
        self.assertEqual(self.chay(loi, loi)[1].call_args[0][1], 7)

    def test_canh_tot_thi_khong_goi_ai(self):
        w, st = self.chay([])
        w.assert_not_called()
        st.assert_not_called()
        w, st = self.chay(["canh.json: hỏng"], no_fix=True)
        w.assert_not_called()
        self.assertEqual(st.call_args[0][1], 7)


class KhoangTrong(unittest.TestCase):
    def test_bao_so_chua_lam_tron_giay_va_cho(self):
        z = np.zeros((40, 228, 326, 3), np.uint8)
        z[:, ::12, ::3] = 255
        z[15:35, 100:200, 60:260] = 0  # ô trống từ giây 3 tới 7
        tr = Q.khoang_trong(z, 5, 3.0)
        t = Q.ta_trong(tr, 0.16, 3.0, 216, 900)
        self.assertIn(f"lớn nhất {tr['max'] * 100:.2f}% vùng thẻ, trần 16.00%, VƯỢT {(tr['max'] - .16) * 100:.2f}%", t)
        self.assertRegex(t, r"giây 3–7: trống")
        d = tr["chi_tiet"](0.16)[0]
        self.assertAlmostEqual((d["cho"][2] - d["cho"][0]) * (d["cho"][3] - d["cho"][1]), d["trong"], 3)
        self.assertTrue(.1 < d["cho"][0] < .4 and .4 < d["cho"][1] < .6)

    def test_vuot_rat_it_van_thay(self):
        tr = {"max": 0.1604, "chi_tiet": lambda tran: [{"tu": 2.0, "den": 5.2, "trong": 0.1604, "luc": 2.0, "cho": (0, 0, .4, .4)}]}
        self.assertIn("VƯỢT 0.04%", Q.ta_trong(tr, 0.16, 3.0, 216, 900))
        self.assertIn("còn cách trần 1.00%", Q.ta_trong({"max": 0.15, "chi_tiet": lambda t: []}, 0.16, 3.0, 216, 900))

    def test_tran_giu_nguyen(self):
        self.assertEqual(BS["the"]["trong_dung_yen_toi_da"], 0.16)


class TenBan(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.r = types.SimpleNamespace(id="t", v6=True, out=self.d, ep_json=self.d / "episode.json", s={"qc": []})
        p = mock.patch.object(asset_tap, "khong_final", return_value=None)
        p.start()
        self.addCleanup(p.stop)

    def lan(self, n, diem, dat, cong=True):
        f = self.d / f"r{n}.mp4"
        f.write_bytes(f"ban {n}".encode())
        self.r.s["qc"].append({"round": n, "diem": diem, "pass": dat, "gates_ok": cong, "mp4": str(f)})
        (self.d / "t-FINAL.mp4").write_bytes(f.read_bytes())

    def ten(self):
        return sorted(f.name for f in self.d.glob("t-*.mp4"))

    def test_chua_dat_thi_khong_con_ten_final(self):
        self.lan(1, 77, False)
        (self.d / "t-FINAL.prev.mp4").write_bytes(b"cu")
        self.assertRegex(ME.ket_luan(self.r), r"^KẾT LUẬN: CHƯA ĐẠT, 77/100 \(mức đạt 85\), KHÔNG đăng.*t-CHUA-DAT-77\.mp4$")
        self.assertEqual(self.ten(), ["t-CHUA-DAT-77.mp4"])
        self.lan(2, 71, False)  # lần sau thấp hơn: vẫn giữ bản điểm cao
        ME.dat_ten_ban(self.r)
        self.assertEqual(self.ten(), ["t-CHUA-DAT-77.mp4"])
        self.assertEqual((self.d / "t-CHUA-DAT-77.mp4").read_bytes(), b"ban 1")
        self.lan(3, 86, True)
        self.assertIn("KẾT LUẬN: ĐẠT 86/100", ME.ket_luan(self.r))
        self.assertEqual(self.ten(), ["t-FINAL.mp4"])
        self.assertEqual((self.d / "t-FINAL.mp4").read_bytes(), b"ban 3")

    def test_du_diem_ma_con_loi_chan_khong_thang_ban_dat(self):
        self.lan(1, 88, False)
        self.assertIn("còn lỗi chặn hoặc mở đầu yếu", ME.ket_luan(self.r))
        self.lan(2, 85, True)
        self.assertIn("ĐẠT 85/100", ME.ket_luan(self.r))

    def test_chua_cham_va_final_cua_lan_lam_truoc(self):
        (self.d / "t-FINAL.mp4").write_bytes(b"cu")
        self.assertEqual(ME.ket_luan(self.r), "")
        self.assertEqual(self.ten(), ["t-FINAL.mp4"])  # tập cũ, lượt này chưa dựng gì: không đụng
        self.r.s["final_moi"] = True
        self.assertIn("chưa chấm", ME.ket_luan(self.r))
        self.assertEqual(self.ten(), ["t-CHUA-CHAM.mp4"])

    def test_dong_cuoi_cung_cua_lenh(self):
        self.lan(1, 77, False)
        r = self.r
        r.mk, r.ep_dir, r.save = self.d, self.d, lambda: None
        r.s.update(ai_calls=dict(neon=0, opus=0), steps=[])
        r.s["qc"][0].update(ket_luan="CHƯA ĐẠT", muc_phu={}, issues=[], sec=1.0)
        for goi in (lambda: ME.write_report(r), lambda: ME.stop(r, 5, "hết giờ", "xem log")):
            with contextlib.redirect_stdout(io.StringIO()) as ra, contextlib.suppress(SystemExit):
                goi()
            self.assertTrue(ra.getvalue().strip().splitlines()[-1].startswith("KẾT LUẬN: CHƯA ĐẠT, 77/100"))
        bc = (self.d / "BAO_CAO.md").read_text(encoding="utf-8")
        self.assertIn("FINAL: KHÔNG có (chưa đủ 85 điểm", bc)
        self.assertNotIn("t-FINAL.mp4", bc)


if __name__ == "__main__":
    unittest.main()
