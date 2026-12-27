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
import dem_hinh as DH  # noqa: E402
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import noi_chinh_thuc as NCT  # noqa: E402
import pixabay_media as PM  # noqa: E402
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
            self.assertEqual(goi, ["neon", "fable"])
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


def _mau(ten):
    return tuple(json.loads((ROOT / "examples" / ten / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


class DemHinh(unittest.TestCase):
    CR = {"a.jpg": {"provider": "web", "license": "ảnh chụp màn hình trang chính thức"}, "b.jpg": {"provider": "tự chụp"}, "c.jpg": {"provider": "pixabay"},
          "d.jpg": {"provider": "9router", "kind": "ai"}, "e.mp4": {"provider": "doan_phim", "kind": "video", "loai": "man_hinh"}, "logos/x.svg": {"kind": "logo"}}

    def test_phan_loai(self):
        ra = {k: DH.phan_loai(k, v) for k, v in self.CR.items()}
        self.assertEqual(list(ra.values()), ["man_hinh", "anh_chup", "anh_kho", "ai", "doan_phim", "logo"])
        self.assertEqual(DH.phan_loai("d.jpg", self.CR["d.jpg"], "anh_chup"), "ai")  # khai không biến ảnh AI, ảnh kho thành hình thật
        self.assertEqual(DH.phan_loai("c.jpg", self.CR["c.jpg"], "man_hinh"), "anh_kho")
        self.assertEqual(DH.phan_loai("z.jpg", None), "khong_ro")

    def scene(self, *src, het=None):
        return {"durationSec": 20, "beats": [{"start": i * 4, "end": i * 4 + 4, "cards": [{"items": [{"src": x, **({"het": het} if het else {})}]}]} for i, x in enumerate(src)]}

    def test_dem_tach_rieng_va_nhac(self):
        r = DH.dem(self.scene("a.jpg", "b.jpg", "c.jpg", "d.jpg", "logos/x.svg"), self.CR)
        self.assertEqual((r["so"], r["giay"], r["du"], r["can"]), (2, 8.0, False, BS["anh"]["hinh_that_nen_co"]))
        for x in ("1 ảnh màn hình", "1 ảnh chụp", "1 ảnh kho", "1 ảnh AI", "1 logo", "NHẮC"):
            self.assertIn(x, r["chu"])
        r = DH.dem(self.scene("a.jpg", "b.jpg", "e.mp4", "b2.jpg"), {**self.CR, "b2.jpg": {"provider": "tự chụp"}})
        self.assertEqual((r["so"], r["du"]), (4, True))
        self.assertNotIn("NHẮC", r["chu"])

    def test_mot_hinh_hien_hai_lan_tinh_mot_hinh(self):
        r = DH.dem(self.scene("a.jpg", "a.jpg", "c.jpg"), self.CR)
        self.assertEqual((r["so"], r["giay"]), (1, 8.0))

    def test_khong_co_hinh_thi_khong_ghi_dat_tron(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "episode.json").write_text("{}", encoding="utf-8")
            g = DH.cong(Path(d) / "episode.json", self.scene(), None, Path(d))
        self.assertEqual((g["pass"], g["blocking"], g["so"]), (False, False, 0))
        self.assertTrue(g["chi_tiet"].startswith("0 hình thật"))

    def test_khai_o_vai_va_trong_canh(self):
        ep, C = _mau("mau_cu_ke_quay_banh")
        C["vai"]["meo"]["loai"] = "man_hinh"
        C["canh"][2]["hinh_that"] = [{"src": "bang_gia", "loai": "anh_chup", "tu": "2:trống", "phan": 0.4}]
        k6, _ = K.ghep(ep, C, K._caps_gia(ep, C))
        them = DH._muc_khai(C, k6)
        self.assertEqual({m["src"] for m in them if m["loai"]}, {"cu_ke/vai/meo.webp", "bang_gia"})
        r = DH.dem({"durationSec": 60, "beats": []}, {}, them)
        self.assertEqual((r["so"], r["to_nhat"], r["to_nhat_la"]), (2, 0.4, "bang_gia"))
        C["canh"][2]["hinh_that"][0]["loai"] = "dep"
        with self.assertRaises(K.LoiCanh):
            DH._muc_khai(C, k6)

    def test_do_co_hinh_tren_khung(self):
        import numpy as np
        from PIL import Image
        nho = np.random.default_rng(3).integers(0, 255, (30, 40, 3), dtype=np.uint8)
        anh = Image.fromarray(nho).resize((800, 600), Image.Resampling.NEAREST)
        khung = Image.new("RGB", (1080, 1920), "#F5F1E8")
        self.assertIsNone(DH.do_phan(khung, anh))
        khung.paste(anh, (140, 500))
        self.assertAlmostEqual(DH.do_phan(khung, anh), 800 * 600 / (1080 * 1920), delta=0.02)


class NguonAnh(unittest.TestCase):
    def ctx(self, cau):
        return types.SimpleNamespace(sentences={"w": cau}, force=False, ep_id="zz", keys={"pixabay": "k", "pexels": ""}, late=lambda: False, log=lambda *_: None, loi_nhin=set(), shapes={"w": [1.0]})

    def chay(self, cau, web_dat=True, **them):
        """-> (tên nguồn thắng, thứ tự nguồn đã thử)"""
        import asset_library
        thu = []

        def _screen(ctx, spec, words, cands):
            thu.extend(c[1]["provider"] for c in cands[:1])
            return cands if cands and (cands[0][1]["provider"] != "web" or web_dat) else []
        spec = {"webSrc": {"url": "https://vidu.vn/a.png", "license": "trang chính thức"}, "pixabay": "box", **them}
        with mock.patch.object(PM, "_screen", _screen), mock.patch.object(PM, "search", return_value=[]), mock.patch.object(PM, "search_pexels", return_value=[]), \
                mock.patch.object(PM, "search_commons", return_value=[]), mock.patch.object(PM, "_rank", return_value=[(1.0, {"provider": "pixabay", "id": 1}, "box")]), \
                mock.patch.object(PM, "_nohit_fresh", return_value=False), mock.patch.object(asset_library, "find_for_slot", return_value=None):
            return PM.pick(self.ctx(cau), spec, "w")[1], thu

    def test_cau_nhac_ten_thi_trang_chinh_thuc_truoc(self):
        self.assertEqual(self.chay("Bạn mở Shopee lên xem phí."), ("web chính thức", ["web"]))
        self.assertEqual(self.chay("Bạn mở Shopee lên xem phí.", web_dat=False), ("pixabay/pexels", ["web", "pixabay"]))
        self.assertEqual(self.chay("Cái hộp này nhẹ lắm."), ("pixabay/pexels", ["pixabay"]))  # câu khác: thứ tự cũ

    def test_khai_hinh_that_thi_khong_thay_bang_anh_kho_hay_ai(self):
        self.assertEqual(self.chay("Cái hộp này nhẹ lắm.", web_dat=False, loai="man_hinh")[1], ["web"])
        import gen_image
        anh = {"src": "x.jpg", "aspect": "1:1", "loai": "man_hinh"}
        ep = {"id": "zz", "segments": [{"phrases": [{"text": "a", "cards": [{"image": anh}, {"image": {"src": "y.jpg", "aspect": "1:1"}}]}]}]}
        self.assertEqual([s["src"] for _, s in gen_image.iter_images(ep)], ["y.jpg"])
        self.assertEqual(ME.ai_images(ep), ["y.jpg"])

    def test_nhac_nho_khong_chan(self):
        cau = ["Phí Shopee vừa đổi.", "Đóng gói cho kỹ.", "Vào cổng dịch vụ công mà xem."]
        ra = NCT.nhac_nho(cau, {1})
        self.assertEqual(len(ra), 1)
        self.assertTrue(ra[0].startswith("cảnh báo:"))
        self.assertIn("dichvucong.gov.vn", ra[0])
        self.assertEqual(NCT.nhac("Con lazy này, claudette."), [])  # chỉ nhận trọn từ

    def test_khuon_moi_nhac_o_validate(self):
        import asset_tap
        ep, C = _mau("mau_v6_dong_goi")
        ep["segments"][0]["phrases"][0]["text"] = "Gửi qua Shopee mỗi tháng."
        self.assertEqual(len(asset_tap.nhac_hinh_that(ep, C)), 1)
        k = next(iter(C["anh"]))
        C["anh"][k].update(cau=1, loai="man_hinh")
        self.assertEqual(asset_tap.nhac_hinh_that(ep, C), [])

    def test_loi_dan_nguoi_viet_canh(self):
        for t in (ME.WRITER_HEAD, ME.WRITER_HEAD_V6, ME.WRITER_HEAD_CU_GA, ME.WRITER_HEAD_CU_KE):
            self.assertRegex(t, r"SÀN, ỨNG DỤNG, CÔNG CỤ, CƠ QUAN")
            self.assertIn("man_hinh", t)
            self.assertNotIn("{hinh_that}", t)


if __name__ == "__main__":
    unittest.main()
