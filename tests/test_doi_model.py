"""Chuyển model dự phòng cho từng bước (scripts/doi_model.py, config/model_buoc.json). Không gọi model thật: mọi công cụ đều giả lập."""
import contextlib
import io
import json
import os
import sys
import tempfile
import threading
import types
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ["VH_CAM_GOI_MODEL"], os.environ["VH_THU_LAI_CHO"] = "1", "0"
os.environ.setdefault("VH_MODE", "edit")
os.environ.pop("VH_TAT_CONG_CU", None)  # máy đang tắt agy thì test vẫn chạy như thường; test nào cần thì tự đặt
import doi_model as D  # noqa: E402
import make_episode as ME  # noqa: E402
import neon  # noqa: E402

im = contextlib.redirect_stdout
# (bước, đúng thứ tự model Sếp chốt): viết lại ở đây để ai sửa cấu hình là test báo
BANG = {
    "gom_chu_de": ["neon", "opus", "grok"], "chon_chu_de": ["opus", "opus55", "grok"], "nghien_cuu": ["neon", "opus", "grok"], "viet_loi": ["opus", "opus55"],
    "soat_loi": ["neon", "opus", "sol", "grok"], "doi_chieu": ["opus"], "viet_kich_ban": ["opus", "opus55", "grok"], "kiem_anh": ["neon", "opus"],
    "ve_anh": ["sunburst", "ve_agy", "anh_that"], "ve_dang": ["sunburst", "ve_agy", "ve_grok", "dang_san"], "sua_dung": ["opus", "opus55", "grok"], "cham_video": ["neon", "opus", "grok"], "doi_chieu_cham": ["neon", "opus"],
    "caption": ["opus", "opus55", "neon"],
}


def het(m):
    raise D.LoiModel(D.HET, "hết")


class Nen(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name)
        self.so = D.So(self.tmp / "model_dung.jsonl")
        self.chu = io.StringIO()
        c = im(self.chu)
        c.__enter__()
        self.addCleanup(c.__exit__, None, None, None)
        for ten, gt in (("da_dung_agy", {"weekly": .1, "5h": .1}), ("da_dung_grok", .1)):
            p = mock.patch.object(D, ten, return_value=gt)
            p.start()
            self.addCleanup(p.stop)
        for nho in (D._NHIN_HET, D._BI_KHOA):
            nho.clear()
            self.addCleanup(nho.clear)
        p = mock.patch.dict(os.environ)  # máy đang tắt agy bằng biến môi trường thì bộ test vẫn chạy như thường
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("VH_TAT_CONG_CU", None)

    def chay(self, buoc, hong=(), loai=D.HET, **k):
        """gọi bước, các model trong `hong` báo lỗi -> (kết quả, model đã được gọi)"""
        goi = []

        def lam(m):
            goi.append(m.khoa)
            if m.khoa in hong:
                raise D.LoiModel(loai, "thông báo lỗi")
            return {"text": m.khoa}
        try:
            return D.chay_buoc(buoc, lam, so=self.so, **k), goi
        except D.DungModel as e:
            return e, goi


class Bang(Nen):
    def test_dung_bang_sep_chot(self):
        self.assertEqual({b: D.thu_tu(b) for b in BANG}, BANG)
        self.assertEqual(set(D.cfg()["buoc"]) - set(BANG), {"dieu_phoi", "giong", "nghe_lai"})

    def test_buoc_1_khong_tu_chuyen(self):
        with self.assertRaises(ValueError):
            D.thu_tu("dieu_phoi")

    def test_muc_medium_khong_sonnet(self):
        self.assertEqual({D.muc(b) for b in D.cfg()["buoc"]}, {"medium"})
        self.assertNotIn("sonnet", json.dumps(D.cfg()["model"]).lower())

    def test_chan_sonnet_va_grok_dung_truoc(self):
        for sua in (lambda d: d["model"]["opus"].update(id="claude-sonnet-5-6"), lambda d: d["buoc"]["viet_kich_ban"].update(thu_tu=["grok", "opus"]), lambda d: d["buoc"]["caption"].update(thu_tu=["khong_co"])):
            d = json.loads(D.CFG.read_text(encoding="utf-8"))
            sua(d)
            f = self.tmp / "m.json"
            f.write_text(json.dumps(d), encoding="utf-8")
            with mock.patch.object(D, "CFG", f), self.assertRaises(ValueError):
                D.cfg.__wrapped__()

    def test_script_khong_ghi_cung_ten_model(self):
        import re
        for f in (ROOT / "scripts").glob("*.py"):
            t = f.read_text(encoding="utf-8")
            self.assertFalse(re.findall(r'"(?:cx/gpt-[\w.-]+|gemini-4[\w.-]+|grok-4[\w.-]*|claude-fable[\w.-]+|claude-opus[\w.-]+)"|"--model", "opus"', t), f.name)


class ChuyenModel(Nen):
    def test_het_han_muc_tung_buoc(self):
        """mỗi bước tự động: hỏng 1 model thì sang DP1, hỏng 2 thì sang DP2, hỏng hết thì dừng và nói rõ bước nào"""
        for b, ds in BANG.items():
            for k in range(1, len(ds) + 1):
                with self.subTest(buoc=b, hong=k):
                    self.so = D.So(self.tmp / f"{b}_{k}.jsonl")
                    kq, goi = self.chay(b, ds[:k], viet={"ai_do"})
                    that = [m for m in ds if D.model(m).cong_cu != D.CACH_KHAC]
                    if k < len(that):
                        self.assertEqual((kq, goi), ({"text": ds[k]}, ds[:k + 1]))
                        self.assertEqual(self.so.dang_dung(b), ds[k])
                        continue
                    self.assertIsInstance(kq, D.DungModel)
                    self.assertEqual(goi, that)
                    self.assertIn(D.ten_buoc(b), str(kq))
                    self.assertEqual(kq.cach_khac, ds[-1] if len(that) < len(ds) else None)

    def test_loi_mang_thu_lai_mot_lan(self):
        lan = []

        def lam(m):
            lan.append(m.khoa)
            if len(lan) == 1:
                raise D.LoiModel(D.MANG, "ECONNRESET")
            return {"text": "ok"}
        D.chay_buoc("caption", lam, so=self.so)
        self.assertEqual(lan, ["opus", "opus"])
        self.assertIsNone(self.so.dang_dung("caption"))
        self.so = D.So()
        self.assertEqual(self.chay("caption", ["opus"], D.MANG)[1], ["opus", "opus", "opus55"])

    def test_dang_nhap_loi_la_qua_gio_thi_dung(self):
        for loai in (D.DANG_NHAP, D.LA, D.QUA_GIO):
            e, goi = self.chay("caption", ["opus"], loai)
            self.assertEqual((goi, e.loai), (["opus"], loai))
            self.assertIn("không tự chuyển", str(e))

    def test_grok_hong_kieu_gi_cung_chi_bo_qua(self):
        for loai in (D.DANG_NHAP, D.LA, D.QUA_GIO, D.MANG, D.HET):
            self.so = D.So()

            def lam(m):
                raise D.LoiModel(loai if m.khoa == "grok" else D.HET, "x")
            with self.assertRaises(D.DungModel) as c:
                D.chay_buoc("viet_kich_ban", lam, so=self.so)
            self.assertEqual(c.exception.loai, D.HET)
            self.assertEqual([x["model"] for x in self.so.doc() if x["viec"] == "goi"], ["opus", "opus55", "grok"])

    def test_diem_truot_khong_doi_nguoi_cham(self):
        goi = []
        for _ in range(3):
            kq = D.chay_buoc("cham_video", lambda m: goi.append(m.khoa) or {"parsed": {"ket_luan": "TRƯỢT", "diem": 40}}, so=self.so)
            self.assertEqual(kq["parsed"]["diem"], 40)
        self.assertEqual(goi, ["neon"] * 3)

    def test_o_lai_du_phong_trong_tap_tap_sau_ve_model_chinh(self):
        self.chay("caption", ["opus"])
        self.assertEqual(self.chay("caption")[1], ["opus55"])
        self.so = D.So(self.tmp / "tap_sau.jsonl")
        self.assertEqual(self.chay("caption")[1], ["opus"])

    def test_het_may_ve_lan_sau_van_thu_lai_tu_dau(self):
        self.chay("ve_anh", ["sunburst", "ve_agy"])
        self.assertEqual(self.so.cach_khac("ve_anh"), "anh_that")
        self.assertEqual(self.chay("ve_anh")[1], ["sunburst"])
        self.assertIsNone(self.so.cach_khac("ve_anh"))

    def test_cong_tac_ve_dang_tat_thi_ve_dang_co_san(self):
        d = json.loads(D.CFG.read_text(encoding="utf-8"))
        d["buoc"]["ve_dang"]["du_phong_tu_dong"] = False
        with mock.patch.object(D, "cfg", return_value=d):
            e, goi = self.chay("ve_dang", ["sunburst"])
        self.assertEqual((goi, e.cach_khac), (["sunburst"], "dang_san"))

    def test_giong_va_nghe_lai_chay_lai_dung_mot_lan(self):
        for b in ("giong", "nghe_lai"):
            lan = []
            self.assertEqual(D.thu_lai(b, lambda: lan.append(1) or (1 / (len(lan) - 1) if len(lan) > 1 else 1 / 0), so=self.so), 1.0)
            lan.clear()
            with self.assertRaises(D.DungModel) as c:
                D.thu_lai(b, lambda: lan.append(1) or 1 / 0, so=self.so)
            self.assertEqual(len(lan), 2)
            self.assertIn(D.ten_buoc(b), str(c.exception))


class TuSoat(Nen):
    def test_nguoi_viet_khong_tu_soat(self):
        """model đã viết bài mà bước không khai cho_tu_soat thì bị bỏ qua, sang model kế"""
        self.so.ghi(viec="goi", buoc="viet_kich_ban", model="grok", ket="ok")
        e, goi = self.chay("soat_loi", ["neon", "opus", "sol"])
        self.assertEqual(goi, ["neon", "opus", "sol"])
        self.assertIn("đã viết bài", str(e))
        self.assertEqual(self.chay("cham_video", ["neon"])[1], ["neon", "opus"])

    def test_ngoai_le_chi_co_khi_khai_trong_cau_hinh(self):
        d = json.loads(D.CFG.read_text(encoding="utf-8"))
        self.assertEqual({b for b, v in d["buoc"].items() if v.get("cho_tu_soat")}, {"soat_loi", "doi_chieu", "kiem_anh", "cham_video", "doi_chieu_cham"})
        for b in ("soat_loi", "kiem_anh", "cham_video", "doi_chieu"):
            self.so = D.So()
            self.assertIn("opus", self.chay(b, ["neon"], viet={"opus"})[1])
            d["buoc"][b].pop("cho_tu_soat")
        with mock.patch.object(D, "cfg", return_value=d):
            for b in ("soat_loi", "kiem_anh", "cham_video", "doi_chieu"):
                self.so = D.So()
                self.assertNotIn("opus", self.chay(b, ["neon"], viet={"opus"})[1], b)


class PhanLoai(unittest.TestCase):
    def test_thong_bao_that(self):
        for cc, chu, http, dung in (
            ("9router", '{"error":{"message":"[codex/gpt-6.2-sol] [429]: The usage limit has been reached (reset after 12m)"}}', 503, D.HET),
            ("9router", '{"error":{"code":"route_rate_limit_exceeded","message":"Rate limit exceeded (reset after 5s)"}}', 503, D.MANG),
            ("9router", "", 503, D.MANG), ("9router", "", 401, D.DANG_NHAP), ("9router", "bad size", 400, D.LA),
            ("agy", 'AGY_ERROR: {"short_error":"x","status":"DEADLINE_EXCEEDED","retryable":false,"reason":"print_timeout"}', None, D.QUA_GIO),
            ("agy", "Individual quota reached", None, D.HET), ("agy", "You have exhausted your quota on this model.", None, D.HET),
            ("agy", "UNAVAILABLE (code 503): No capacity available for model x", None, D.MANG), ("agy", 'invalid model selection "x"', None, D.LA),
            ("claude", "You've hit your session limit · resets 3pm", None, D.HET), ("claude", "You’ve hit your weekly limit", None, D.HET),
            ("claude", "Not logged in · Please run /login", None, D.DANG_NHAP), ("claude", "API Error: Overloaded", 529, D.MANG), ("claude", "chuyện lạ", None, D.LA),
            ("grok", "You hit your weekly limit.", None, D.HET), ("grok", "Not logged in", None, D.DANG_NHAP),
        ):
            with self.subTest(chu=chu):
                self.assertEqual(D.phan_loai(cc, chu, http), dung)

    def test_loi_trong_cau_tra_loi_khong_bi_nham(self):
        """lời video có chữ "hạn mức", "limit" là chuyện thường: claude báo xong thì không phải lỗi"""
        self.assertIsNone(D.loi_claude(types.SimpleNamespace(stdout=json.dumps({"is_error": False, "result": "You've hit your usage limit là câu mẫu"}), stderr="", returncode=0)))
        e = D.loi_claude(types.SimpleNamespace(stdout=json.dumps({"is_error": True, "result": "You've hit your usage limit"}), stderr="", returncode=1))
        self.assertEqual(e.loai, D.HET)

    def test_ten_model_that_khong_lay_model_phu(self):
        self.assertEqual(D.id_that({"modelUsage": {"claude-haiku-5-5": {"outputTokens": 200, "costUSD": .0002}, "claude-opus-5-6": {"outputTokens": 174, "costUSD": .03}}}), "claude-opus-5-6")

    def test_grok_tra_web_duoc_mo_trang_ma_khong_duyet_het(self):
        lenh = []

        def chay(cmd, **k):
            lenh.append(cmd)
            return types.SimpleNamespace(returncode=0, stdout='{"text": "ok"}', stderr="")
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"VH_CAM_GOI_MODEL": ""}), mock.patch.object(D, "chan_grok_tra_tien"), mock.patch.object(D.subprocess, "run", chay):
            D.goi_grok(D.model("grok"), "q", Path(t), "read_file,web_search,web_fetch")
            D.goi_grok(D.model("grok"), "q", Path(t))
        self.assertIn("WebFetch", lenh[0])
        self.assertNotIn("--always-approve", lenh[0])
        self.assertNotIn("--allow", lenh[1])

    def test_agy_tra_json_trong_khung_van_doc_duoc(self):
        """dạng trả lời thật của agy: câu trả lời nằm trong vỏ JSON và tự nó có khung ```json"""
        vo = {"conversation_id": "c", "status": "SUCCESS", "response": '```json\n{"dat": true}\n```\n', "usage": {"input_tokens": 1}}
        goi = lambda **k: mock.patch.object(D.subprocess, "run", return_value=types.SimpleNamespace(**{"returncode": 0, "stdout": json.dumps(vo), "stderr": "", **k}))  # noqa: E731
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"VH_CAM_GOI_MODEL": ""}), mock.patch("proc_slot.slot", lambda *a: contextlib.nullcontext()), \
                mock.patch.object(D, "thu_muc_tam", return_value=Path(t)):
            for k in ("neon", "opus55"):
                with goi():
                    self.assertEqual(D.hoi_anh(D.model(k), "q", [b"x"])["parsed"], {"dat": True})
                    self.assertEqual(D.hoi(D.model(k), "q", "t", "_le")["parsed"], {"dat": True})
            with goi(), mock.patch.object(neon, "VH_HOME", Path(t)), mock.patch("vh_paths.out_root", return_value=Path(t)):
                ma, kq = neon.run("_le", "thu", "q", [])
                self.assertEqual((ma, kq["parsed"]), (0, {"dat": True}))
            with goi(stdout="", stderr="Individual quota reached"), self.assertRaises(D.LoiModel) as c:
                D.goi_agy(D.model("neon"), "q", Path(t))
            self.assertEqual(c.exception.loai, D.HET)

    def test_9router_het_han_muc_khong_cho_thu_lai(self):
        import gen_image as G
        n, ngu = [], []

        def gia(req, timeout):
            n.append(1)
            raise urllib.error.HTTPError("u", 503, "x", {}, io.BytesIO(b"The usage limit has been reached (reset after 90m)"))
        with mock.patch.object(G.urllib.request, "urlopen", gia), self.assertRaises(D.LoiModel) as c:
            G._post(object(), 5, sleep=ngu.append)
        self.assertEqual((c.exception.loai, len(n), ngu), (D.HET, 1, []))


class MucDung(Nen):
    AGY = {"command": {"data": {"groups": [{"name": "Gemini Models", "buckets": [{"window": "weekly", "remaining_fraction": .27}, {"window": "5h", "remaining_fraction": .1}]}]}}}

    def setUp(self):
        super().setUp()
        mock.patch.stopall()
        self.addCleanup(D.quen_muc_dung)

    def doc(self, **k):
        D.quen_muc_dung()
        return mock.patch.object(D.subprocess, "run", return_value=types.SimpleNamespace(**{"returncode": 0, "stdout": "", "stderr": "", **k}))

    def test_doc_antigravity(self):
        with self.doc(stdout=json.dumps(self.AGY)):
            self.assertEqual(D.da_dung_agy("Gemini Models"), {"weekly": .73, "5h": .9})
            self.assertIsNone(D.da_dung_agy("nhóm lạ"))
        with self.doc(returncode=1):
            self.assertIsNone(D.da_dung_agy("Gemini Models"))

    def test_qua_85_thi_kiem_anh_sang_opus_buoc_khac_giu_gemini(self):
        with self.doc(stdout=json.dumps(self.AGY)):
            self.assertEqual(self.chay("kiem_anh")[1], ["opus"])
            self.assertEqual(self.chay("soat_loi")[1] + self.chay("cham_video")[1], ["neon", "neon"])
        self.assertIn("để dành Gemini", self.so.tong_hop()[-2]["vi_sao"] + self.so.tong_hop()[1]["vi_sao"])

    def test_khong_doc_duoc_thi_noi_ro_va_van_dung_gemini(self):
        with self.doc(returncode=1):
            self.assertEqual(self.chay("kiem_anh")[1], ["neon"])
        self.assertIn("không đọc được mức dùng", self.chu.getvalue())

    def test_grok_het_goi_hoac_khong_doc_duoc_thi_khong_goi(self):
        for ra, loai in ((json.dumps({"status": "ok", "usedPercent": 100}), D.HET), ("hỏng", D.LA)):
            with self.doc(stdout=ra), self.assertRaises(D.LoiModel) as c:
                D.chan_grok_tra_tien()
            self.assertEqual(c.exception.loai, loai)


class TatCongCu(Nen):
    """tài khoản Antigravity bị khoá (26/12/2026): coi như hỏng hẳn, và công tắc VH_TAT_CONG_CU để không chạm vào nó"""
    KHOA_403 = "PERMISSION_DENIED (code 403): This service has been disabled in this account for violation of Terms of Service."
    CO_AGY = [b for b, ds in BANG.items() if {"neon", "opus55", "ve_agy"} & set(ds)]

    def test_nhan_ra_403_bi_khoa(self):
        self.assertEqual(D.phan_loai("agy", self.KHOA_403, 403), D.BI_KHOA)
        self.assertEqual(D.phan_loai("agy", "lỗi 403 lạ", 403), D.LA)

    def test_bi_khoa_thi_chuyen_ngay_va_buoc_sau_khong_goi_lai(self):
        self.assertEqual(self.chay("soat_loi", hong=("neon",), loai=D.BI_KHOA)[1], ["neon", "opus"])
        self.assertEqual(self.chay("cham_video")[1], ["opus"])
        D._BI_KHOA.clear()  # tiến trình khác của cùng tập: biết nhờ sổ
        self.assertEqual(self.chay("kiem_anh")[1], ["opus"])
        self.assertEqual(self.chay("viet_kich_ban", hong=("opus",))[1], ["opus", "grok"])  # Opus 5.5 cũng đi qua agy

    def test_cong_tac_tat_agy_thi_khong_buoc_nao_goi(self):
        os.environ["VH_TAT_CONG_CU"] = "agy"
        agy = {k for k, m in D.cfg()["model"].items() if m["cong_cu"].startswith("agy")}
        for b in self.CO_AGY:
            for hong in ((), ("opus",), ("sunburst",)):
                self.assertFalse(agy & set(self.chay(b, hong=hong)[1]), (b, hong))

    def test_cong_tac_tat_agy_thi_khong_lenh_nao_chay(self):
        mock.patch.stopall()
        p = mock.patch.dict(os.environ)  # stopall vừa gỡ luôn lớp giữ môi trường của setUp: không giữ lại thì VH_TAT_CONG_CU lọt sang test khác và gọi model thật
        p.start()
        self.addCleanup(p.stop)
        os.environ["VH_TAT_CONG_CU"] = "agy"
        os.environ.pop("VH_CAM_GOI_MODEL", None)
        with mock.patch.object(D.subprocess, "run", side_effect=AssertionError("đã chạy lệnh")):
            self.assertIsNone(D.da_dung_agy("Gemini Models"))
            with self.assertRaises(D.LoiModel):
                D.goi_agy(D.model("neon"), "x", self.tmp)
            with self.assertRaises(D.LoiModel):
                neon.run("tap", "x", "x", [])

    def test_test_tren_tra_lai_cong_tac_cam_goi_model(self):
        kq = unittest.TestResult()
        type(self)("test_cong_tac_tat_agy_thi_khong_lenh_nao_chay").run(kq)
        self.assertTrue(kq.wasSuccessful() and kq.testsRun == 1)
        self.assertEqual((os.environ.get("VH_CAM_GOI_MODEL"), os.environ.get("VH_TAT_CONG_CU")), ("1", None))  # test chạy sau vẫn bị cấm gọi model thật

    def test_mac_dinh_khong_tat_gi(self):
        self.assertEqual(self.chay("soat_loi")[1], ["neon"])


class SoGhi(Nen):
    def test_ghi_noi_tu_nhieu_luong_va_bao_cao(self):
        ds = [threading.Thread(target=lambda: self.chay("caption", ["opus"])) for _ in range(8)]
        [t.start() for t in ds]
        [t.join() for t in ds]
        with self.so.p.open("a", encoding="utf-8") as f:
            f.write('{"dở')  # máy tắt giữa chừng
        r = D.So(self.so.p).tong_hop()
        self.assertEqual([(x["model"], x["luot"], x["du_phong"]) for x in r], [("opus55", 8, True)])
        md = "\n".join(D.bang_md(self.so))
        for x in ("## Model đã dùng", "15. Caption", "Opus 5.5 (Antigravity)", "**DỰ PHÒNG**", "hết hạn mức"):
            self.assertIn(x, md)

    def test_bao_cao_ghi_ro_opus_cham_mu(self):
        self.so.ghi(viec="goi", buoc="viet_loi", model="opus", ket="ok")
        self.chay("cham_video", ["neon"])
        md = "\n".join(D.bang_md(self.so))
        for x in ("Chấm mù", "KHÔNG xem video", "cũng là người viết"):
            self.assertIn(x, md)

    def test_chay_tiep_khong_mat_so(self):
        with mock.patch.object(ME, "ROOT", self.tmp), mock.patch.object(ME.vh_paths, "out_root", return_value=self.tmp / "outputs"), mock.patch.dict(os.environ):
            r = ME.Run("zz_so", False)
            r.so.ghi(viec="goi", buoc="viet_loi", model="opus55", ket="ok")
            r = ME.Run("zz_so", True)
            self.assertEqual(r.so.da_viet("viet_loi"), {"opus55"})
            self.assertEqual(json.loads((r.mk / "make_log.json").read_text(encoding="utf-8"))["model_dung"][0]["model"], "opus55")
            self.assertEqual(ME.Run("zz_so", False).so.doc(), [])                        # tập làm lại từ đầu: quay về model chính
            self.assertEqual(len(list(r.mk.glob("model_dung.*.jsonl"))), 1)              # sổ cũ vẫn giữ


class TrongLuong(Nen):
    """nối vào make_episode, neon, máy nhìn"""

    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(ME, "ROOT", self.tmp), mock.patch.object(ME.vh_paths, "out_root", return_value=self.tmp / "outputs"), mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        self.r = ME.Run("zz_tap", False)
        self.r.ep_dir.mkdir(parents=True)
        self.r.ep_json.write_text(json.dumps({"id": "zz_tap", "khuon": "v6", "ghiChu": "BIMAT", "validNumbers": ["3"], "segments": [
            {"id": "a", "phrases": [{"text": "Một câu nói thử.", "cards": [{"title": "BIMAT"}]}]}]}, ensure_ascii=False), encoding="utf-8")

    def gia(self, **k):
        p = mock.patch.multiple(D, **k)
        p.start()
        self.addCleanup(p.stop)

    def test_viet_loi_het_opus_sang_opus55_roi_dung(self):
        goi = []

        def hoi(m, p, *a, **k):
            goi.append((m.khoa, p))
            return het(m) if m.khoa == "opus" or len(goi) > 2 else {"text": "Lời đọc.", "sec": 1, "usd": None, "id_that": "claude-opus-5-5"}
        self.gia(hoi=hoi)
        self.assertEqual(ME.hoi_viet(self.r, "ĐỀ", "loi_viet")["text"], "Lời đọc.")
        self.assertEqual(goi, [("opus", "ĐỀ"), ("opus55", "ĐỀ")])               # model dự phòng nhận đúng đề đó, không kèm gì thêm
        with mock.patch.object(ME, "stop", side_effect=SystemExit(2)) as st, self.assertRaises(SystemExit):
            ME.hoi_viet(self.r, "ĐỀ", "loi_viet")
        self.assertIn("bước 5 (Viết lời", st.call_args[0][2])
        self.assertIn("--loi", st.call_args[0][3])

    def test_model_du_phong_chi_ghi_duoc_file_trong_danh_sach(self):
        tra = [{"files": {"episode.json": {"id": "moi", "segments": []}, "../../x.py": "phá", "make.py": "phá"}}, {"files": {"canh.json": {"a": 1}}}]
        goi = []
        self.gia(hoi=lambda m, p, *a, **k: goi.append(p) or {"text": "x", "parsed": tra[len(goi) - 1], "sec": 1, "usd": None, "id_that": "z"})
        with mock.patch.object(ME, "validate", side_effect=[["lỗi A"], []]), mock.patch.object(ME.NL, "dong_bo"):
            kq = ME.viet_ho(self.r, D.model("opus55"), "luật", "việc", "script")
        self.assertTrue(kq["ok"])
        self.assertIn("lỗi A", goi[1])
        self.assertEqual(sorted(p.name for p in self.r.ep_dir.iterdir()), ["canh.json", "episode.json"])
        self.assertFalse((self.tmp / "x.py").exists())
        self.assertIn("BIMAT", (self.r.mk / "truoc_script_v1_episode.json").read_text(encoding="utf-8"))  # bản trước còn giữ

    def cham(self, nguoi_hong):
        nhan = []

        def neon_run(ep, ten, prompt, files, **k):
            nhan.append(("neon", prompt, files))
            return (4, {"meta": {"loai_loi": D.HET, "error_verbatim": "quota"}, "seconds": 1, "parsed": None, "stem": "x"}) if "neon" in nguoi_hong else \
                (0, {"meta": {"model": "g"}, "seconds": 1, "parsed": {"diem": 90}, "stem": "x", "text": ""})

        def hoi(m, prompt, ten, ep, files=(), **k):
            nhan.append((m.khoa, prompt, list(files)))
            if m.khoa in nguoi_hong:
                het(m)
            return {"text": "{}", "parsed": {"diem": 80}, "sec": 1, "usd": .5, "usage": None, "id_that": "claude-opus-5-6", "workdir": "", "raw": "{}"}
        self.gia(hoi=hoi, goi_xem=lambda mp4, d: ([d / "khung_01.jpg", d / "TIENG.md"], "\nKHÔNG NHẬN ĐƯỢC FILE VIDEO"))
        mp4 = self.tmp / "v.mp4"
        mp4.write_bytes(b"x")
        self.r.s["qc"] = [{"diem": 61, "pass": False, "round": 1, "gates_ok": False, "ket_luan": "TRƯỢT", "sec": 1, "mp4": str(mp4), "issues": [{"giay": 3, "loi": "LOI_LAN_TRUOC"}]}]
        (self.r.ep_dir / "BANG_HIEU_UNG.md").write_text("ý đồ", encoding="utf-8")
        with mock.patch.object(neon, "run", neon_run), mock.patch("proc_slot.slot", lambda *a: contextlib.nullcontext()), mock.patch.object(ME, "k5_thieu", return_value=[]):
            try:
                return ME.qc(self.r, 2, mp4, True), nhan
            except SystemExit as e:
                return e.code, nhan

    def test_gemini_het_thi_opus_cham_bao_cao_ghi_dung_ten(self):
        q, nhan = self.cham({"neon"})
        self.assertEqual([x[0] for x in nhan], ["neon", "opus"])
        self.assertEqual(q["nguoi_cham"], "Opus 5.6")
        self.assertIn("| 14. Chấm video cuối | Opus 5.6", "\n".join(D.bang_md(self.r.so)))

    def test_model_da_ngung_khong_buoc_nao_goi_bao_cao_cu_van_doc_duoc(self):
        ngung = {k for k, v in D.cfg()["model"].items() if v.get("ngung")}
        self.assertEqual(ngung, {"fable"})
        for b, v in D.cfg()["buoc"].items():
            self.assertFalse(ngung & set(v["thu_tu"]), b)
        so = D.So()
        so.ghi(viec="goi", buoc="cham_video", model="fable", ket="ok")
        self.assertIn("Fable 5.2", "\n".join(D.bang_md(so)))

    def test_tai_khoan_khong_co_model_thi_sang_model_ke(self):
        loi = "There's an issue with the selected model (x). It may not exist or you may not have access to it."
        self.assertEqual(D.phan_loai("claude", loi, 404), D.KHONG_CO)
        self.assertEqual(self.chay_loi("viet_loi", D.KHONG_CO), ["opus", "opus55"])

    def chay_loi(self, buoc, loai):
        goi = []

        def lam(m):
            goi.append(m.khoa)
            if len(goi) == 1:
                raise D.LoiModel(loai, "x")
            return {"text": "ok"}
        with mock.patch.object(D, "can_nhuong", return_value=None), mock.patch.object(D, "khong_goi", return_value=None):
            D.chay_buoc(buoc, lam, so=D.So())
        return goi

    def test_cham_mu_khi_gemini_het(self):
        q, nhan = self.cham({"neon"})
        self.assertEqual([x[0] for x in nhan], ["neon", "opus"])
        self.assertIn("LOI_LAN_TRUOC", nhan[0][1])                  # Gemini vẫn được nhắc chỗ cần soi lại như cũ
        for x in ("LOI_LAN_TRUOC", "61", "BANG_HIEU_UNG"):
            self.assertNotIn(x, nhan[1][1].replace("0–61", ""))
        ten = [Path(f).name for f in nhan[1][2]]
        self.assertNotIn("FINAL.mp4", ten)
        self.assertNotIn("BANG_HIEU_UNG.md", ten)
        self.assertNotIn("BIMAT", next(f for f in nhan[1][2] if f.name == "episode.json").read_text(encoding="utf-8"))
        self.assertEqual((q["nguoi_cham"], q["diem"]), ("Opus 5.6", 80))
        self.assertIn("Chấm mù", "\n".join(D.bang_md(self.r.so)))

    def test_het_ca_ba_nguoi_cham_thi_dung(self):
        ma, nhan = self.cham({"neon", "opus", "grok"})
        self.assertEqual((ma, [x[0] for x in nhan]), (6, ["neon", "opus", "grok"]))
        self.assertIn("bước 14 (Chấm video cuối)", self.r.s["stopped"]["msg"])

    def test_nguoi_viet_nho_ca_khi_mat_so(self):
        with mock.patch.object(ME.nr, "load", return_value={"model_viet": ["opus55"]}):
            self.assertEqual(ME.nguoi_viet(self.r, "viet_loi"), {"opus55"})

    def test_anh_khong_ai_nhin_thi_khong_nhan(self):
        import pixabay_media as PM
        from PIL import Image
        anh = Image.new("RGB", (8, 8))
        with mock.patch.object(D, "hoi_anh", side_effect=lambda m, *a: het(m)) as g:
            for _ in range(3):
                ok, vi = PM.vision_ok(anh, dict(subject="vật thử", meaning="m"))
                self.assertEqual((ok, PM.CHUA_CHAM in vi), (False, True))
            self.assertEqual(g.call_count, 2)                       # hết cả Gemini lẫn Opus: không hỏi lại từng ảnh
        self.assertIn("bước 8", vi)

    def test_muc_ve_doc_tu_bang(self):
        import gen_image as G
        import ve_dang as V
        from PIL import Image
        b = io.BytesIO()
        Image.new("RGB", (4, 4)).save(b, "PNG")
        with mock.patch.object(G, "goi_9router", return_value=b.getvalue()) as g:
            self.assertEqual(G.generate("p", "1024x1024").info["model"], D.chinh("ve_anh")["id"])
            V._goi(D.chinh("ve_dang"), "p", [b.getvalue()])
        self.assertEqual([c[0][1]["quality"] for c in g.call_args_list], ["medium", "medium"])

    def test_het_may_ve_bao_nguoi_viet_doi_cach(self):
        import gen_image as G
        with mock.patch.object(G, "goi_9router", side_effect=D.LoiModel(D.HET, "x")), mock.patch.object(D, "ve_anh_agy", side_effect=D.LoiModel(D.HET, "y")), \
                mock.patch.object(D, "so_tap", return_value=self.r.so):
            hong = G.draw_many([("câu", {"src": "episodes/zz/a.jpg", "aspect": "4:3"})])
        self.assertTrue(hong[0][1].startswith("DungModel"))
        self.assertIn("ảnh thật", ME.het_may_ve(self.r)[0])


class VeDang(Nen):
    """bước 10: công tắc BẬT, đủ chuỗi Sunburst -> Antigravity -> Grok -> dáng có sẵn; máy nào cũng qua cùng các bước kiểm"""

    def setUp(self):
        super().setUp()
        import ve_dang as V
        from PIL import Image
        self.V, self.ve, self.kiem = V, [], []
        self.het, self.loi_ve, self.truot = set(), {}, {}

        def ve(m, prompt, imgs):
            self.ve.append(m.khoa)
            if m.khoa in self.loi_ve:
                raise D.LoiModel(self.loi_ve[m.khoa], "x")
            if m.khoa in self.het:
                het(m)
            return Image.new("RGBA", (8, 8), "white")

        def kiem(n, d):
            may = next(k for k in D.buoc_cfg("ve_dang")["thu_tu"] if d.name.startswith(k + "_"))
            self.kiem.append(may)
            return self.truot.get((may, n)) or self.truot.get(may) or ""
        for p in (mock.patch.object(V, "_goi", ve), mock.patch.object(V, "kiem_dang", kiem), mock.patch.object(D, "so_tap", return_value=self.so)):
            p.start()
            self.addCleanup(p.stop)
        self.yc, self.tho = {"om": {"ve": "hugging a box", "mo_ta": "ôm hộp"}}, self.tmp / "tho"

    def lam(self, yc=None):
        self.ve.clear()
        self.kiem.clear()
        return self.V.ve(yc or self.yc, self.tho)

    def test_du_chuoi_khi_het_han_muc(self):
        ds = ["sunburst", "ve_agy", "ve_grok"]
        for k in range(4):
            with self.subTest(hong=k):
                self.tho, self.het = self.tmp / f"tho{k}", set(ds[:k])
                self.so.p = self.tmp / f"so{k}.jsonl"
                rc = self.lam()
                self.assertEqual(rc, 0 if k < 3 else self.V.HET_MAY_VE)
                self.assertEqual(self.ve, ds[:k] + ([ds[k]] * 2 if k < 3 else []))
                self.assertEqual(self.kiem, ds[k:k + 1])                       # hình của máy nào cũng bị kiểm
                self.assertEqual(self.V.may_ve("om", self.tho).get("may"), ds[k] if k < 3 else None)
        self.assertEqual(self.so.het_cach("ve_dang"), ["om"])

    def test_truot_kiem_thi_sang_may_ke_het_thi_dang_san(self):
        ds = ["sunburst", "ve_agy", "ve_grok"]
        for k in range(1, 4):
            with self.subTest(truot=k):
                self.tho, self.truot = self.tmp / f"t{k}", {m: "không đúng cú gốc" for m in ds[:k]}
                self.so.p = self.tmp / f"ss{k}.jsonl"
                self.assertEqual(self.lam(), 0 if k < 3 else self.V.HET_MAY_VE)
                self.assertEqual(self.kiem, ds[:k + 1])
                self.assertEqual((self.tho / "om_open.png").exists(), k < 3)   # bản trượt không lọt ra chỗ nạp kho
        self.assertEqual(self.lam(), self.V.HET_MAY_VE)
        self.assertEqual(self.ve, [])                                          # chạy lại: không trả tiền vẽ lại hình đã trượt
        self.lam({"om": {"ve": "another pose", "mo_ta": "x"}})
        self.assertEqual(self.ve[:2], ["sunburst"] * 2)                        # đổi lời tả thì được vẽ lại

    def test_truot_mot_dang_khong_keo_dang_sau(self):
        self.truot = {("sunburst", "om"): "nền chưa sạch"}
        self.assertEqual(self.lam(), 0)
        self.assertEqual(self.V.may_ve("om", self.tho)["may"], "ve_agy")
        self.assertIsNone(self.so.dang_dung("ve_dang"))
        self.lam({"hai": {"ve": "b", "mo_ta": "b"}})
        self.assertEqual(self.ve, ["sunburst"] * 2)
        self.het = {"sunburst"}                                                # hết hạn mức thật thì dáng sau đi thẳng máy dự phòng
        self.lam({"ba": {"ve": "c", "mo_ta": "c"}})
        self.lam({"bon": {"ve": "d", "mo_ta": "d"}})
        self.assertEqual(self.ve, ["ve_agy"] * 2)

    def test_grok_khong_co_thi_bo_qua(self):
        self.het = {"sunburst", "ve_agy"}
        for loai in (D.LA, D.DANG_NHAP, D.QUA_GIO, D.HET):
            self.so.p, self.loi_ve = self.tmp / f"g{loai}.jsonl", {"ve_grok": loai}
            self.assertEqual(self.lam(), self.V.HET_MAY_VE)

    def test_may_chinh_loi_la_thi_dung_khong_coi_la_het_may(self):
        self.loi_ve = {"sunburst": D.DANG_NHAP}
        self.assertEqual(self.lam(), 1)
        self.assertEqual((self.ve, self.so.het_cach("ve_dang")), (["sunburst"], []))

    def test_khong_ai_nhin_thi_dung_va_giu_hinh(self):
        with mock.patch.object(self.V, "kiem_dang", side_effect=D.DungModel("kiem_anh", [("Gemini Neon", "hết")])):
            self.assertEqual(self.lam(), self.V.MAY_NHIN_LOI)
            self.assertEqual(self.ve, ["sunburst"] * 2)
        self.assertEqual(self.lam(), 0)
        self.assertEqual((self.ve, self.kiem), ([], ["sunburst"]))

    def test_bao_nguoi_viet_dung_dang_khong_ve_duoc(self):
        self.truot = {m: "x" for m in ("sunburst", "ve_agy", "ve_grok")}
        self.lam()
        self.truot = {}
        self.lam({"hai": {"ve": "b", "mo_ta": "b"}})
        r = types.SimpleNamespace(so=self.so)
        self.assertEqual(len(ME.het_may_ve(r)), 1)
        self.assertIn("DÁNG CÚ om:", ME.het_may_ve(r)[0])


class KiemDang(Nen):
    """các bước kiểm thật, trên cú gốc có sẵn trong repo"""

    def setUp(self):
        super().setUp()
        import ve_dang as V
        self.V = V
        for s in ("closed", "open"):
            self.anh(s).save(self.tmp / f"n_{s}.png")

    def anh(self, s):
        return self.V._nen_trang(self.V.PUB / "mascot" / f"mascot_11_sad_{s}.png", 3)

    def kiem(self, **kq):
        tra = {"dung_cu_goc": True, "nen_sach": True, "nguyen_con": True, "ly_do": "", **kq}
        with mock.patch.object(D, "nhin", return_value=tra) as g:
            return self.V.kiem_dang("n", self.tmp), g.call_count

    def test_cu_goc_dat_va_phai_qua_may_nhin(self):
        self.assertEqual(self.kiem(), ("", 1))
        for k, chu in self.V.MUC_CU.items():
            self.assertIn(chu, self.kiem(**{k: False})[0])

    def test_hinh_hong_bi_loai_truoc_khi_hoi_may_nhin(self):
        from PIL import Image, ImageDraw
        def bia(ham):
            for s in ("closed", "open"):
                i = self.anh(s)
                ham(i)
                i.save(self.tmp / f"n_{s}.png")
            return self.kiem()
        def nen(i):
            i.paste(Image.composite(i, Image.new("RGB", i.size, "#CFE0C0"), i.convert("L").point(lambda v: 255 * (v < 250))))
        self.assertEqual(bia(nen)[1], 0)
        self.assertIn("nền", bia(nen)[0])
        e, goi = bia(lambda i: ImageDraw.Draw(i).ellipse((20, 20, 220, 220), fill="#8A5A30"))
        self.assertEqual((goi, "nhiều mảnh" in e), (0, True))
        for s in ("closed", "open"):
            self.anh("closed").save(self.tmp / f"n_{s}.png")
        self.assertEqual(self.kiem()[1], 0)                                    # mỏ mở giống hệt mỏ đóng

    def test_may_nhin_tra_loi_hong_thi_khong_cho_qua(self):
        with mock.patch.object(D, "nhin", return_value={"error": "x"}) as g, self.assertRaises(D.DungModel):
            self.V.kiem_dang("n", self.tmp)
        self.assertEqual(g.call_count, 2)


if __name__ == "__main__":
    unittest.main()
