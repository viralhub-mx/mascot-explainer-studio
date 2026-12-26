"""Cú hứa đầu video của khuôn cu_ke và danh sách từ văn AI cho mọi khuôn (Sếp chốt 26/12/2026). Không mạng, không gọi model."""
import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("VH_MODE", "edit")
import ai_style  # noqa: E402
import doi_chieu  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import topics  # noqa: E402
from script_lint import lint_script  # noqa: E402
from test_narration_gate import LOI, FakeRun  # noqa: E402

DU = {"hua": {"dat": True, "cau": [3]}, "mot_cho": {"dat": True, "cau": []}, "nhac": {"dat": True, "cau": [4]}, "tra_loi": {"dat": True, "cau": [5]}}


def loi(**thay) -> dict:
    """lời mẫu trung tính 6 câu (hook 1–2, thân 3–5, mời 6); thay = {"c4": "…"}"""
    d, i = copy.deepcopy(LOI), 0
    for p in d["parts"]:
        for k in range(len(p["cau"])):
            i += 1
            p["cau"][k] = thay.get(f"c{i}", p["cau"][k])
    return nr.clean(d)


def phieu(**sua) -> dict:
    return {"verdict": "QUA", "sentences": [], "doc_lai": [], "cu_hua": {**copy.deepcopy(DU), **sua}, "bon_diem": {k: {"ok": True} for k in ME.BON_DIEM},
            "cong": {g: {"dat": True} for g in ME.LOI_GATES}}


def muc(*cau) -> list[tuple]:
    return [(h["cau"], h["match"].lower(), h["muc"]) for h in ai_style.scan(list(cau))]


class Nen(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        p = mock.patch.dict(os.environ, {"VH_CACHE_DIR": str(self.tmp / "cache"), "VH_WRITER": ""})
        p.start()
        self.addCleanup(p.stop)
        self.r = FakeRun(self.tmp)
        self.r.cu_ke = self.r.v6 = True
        self.r.s["cu_hua"] = True

    def va(self, *a, **k):
        p = mock.patch.object(*a, **k)
        self.addCleanup(p.stop)
        return p.start()

    def c0(self, *tra, nar=None):
        self.neon = self.va(ME, "neon_call", side_effect=[{"parsed": x, "stem": str(self.tmp / "c0")} for x in tra])
        return ME.narration_c0(self.r, nar or loi(), 1)

    def khoa(self, nar):
        nr.save(self.r.ep_dir, nar)
        nr.paths(self.r.ep_dir)["lock"].write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": nr.sentences(nar)}), encoding="utf-8")


class LoiDan(Nen):
    """hướng dẫn phải nằm trong chữ thật sự gửi cho model"""

    def gui(self, **thuoc):
        for k, v in thuoc.items():
            setattr(self.r, k, v)
        gui = {}

        def opus(r, task, name, system_file=None, prefix="", **k):
            gui["chu"] = system_file.read_text(encoding="utf-8") + prefix + task
            return True, json.dumps(LOI, ensure_ascii=False)
        self.va(ME, "call_opus", side_effect=opus)
        ME.opus_narration(self.r, ME.NARRATION_WRITE, "loi_viet")
        return gui["chu"]

    def test_cu_ke_du_tam_y(self):
        t = self.gui()
        for x in ("trong 3 câu đầu", "nằm trong CHÍNH CHUYỆN KỂ", "sự việc hay hậu quả CỤ THỂ", "KHÔNG viết câu hẹn", "xem đến cuối nhé", "chỉ MỘT chỗ bỏ ngỏ", "quanh giây 20–25", "không viết thêm câu thứ hai",
                  "không được úp mở giả", "đáp đúng chuyện đó", "trước câu gợi và lời mời", "Mỗi tập vào chuyện một kiểu",
                  "Giữa bài vẫn phải có ý hay", "bớt câu khác ở thân bài", "45–60 giây", "đúng nguồn, không thổi phồng"):
            self.assertIn(x, t)
        self.assertNotIn("<<", t)

    def test_khuon_khac_khong_co_cu_hua(self):
        for k in ({}, {"chu_ky": "Câu chữ ký thử."}, {"cu_ke": True}):  # cu_ke không có dấu cu_hua = lời viết từ trước
            t = ME.narration_system_file(**k).read_text(encoding="utf-8")
            self.assertNotIn("CÚ HỨA ĐẦU VIDEO", t)
        for v6, k in ((False, {}), (True, {}), (True, {"cu_ga": True})):
            self.assertNotIn("CÚ HỨA ĐẦU VIDEO", ME.writer_system_file(v6, **k).read_text(encoding="utf-8"))

    def test_van_ai_o_moi_khuon_va_caption(self):
        ds = [ME.narration_system_file(**k).read_text(encoding="utf-8") for k in ({}, {"chu_ky": "Câu chữ ký thử."}, {"cu_ke": True})]
        for t in (*ds, topics.LUAT_CAPTION, topics.SUA_CAPTION.format(la_du_lieu="", luat_caption=topics.LUAT_CAPTION, items="")):
            for x in ("ngồi cà phê kể cho bạn", "«khai thật»", "«bật mí»", "«đừng bỏ lỡ»", "«lát nữa mình kể»", *ai_style.NGHIA):
                self.assertIn(x, t)
            self.assertEqual([x in t for x in ai_style.NGHIA_LOI], [t in ds] * len(ai_style.NGHIA_LOI))  # câu hỏi cuối, câu nhồi hai ý: chỉ lời đọc
            self.assertNotIn("[[", t)
        loc = ai_style.build_prompt(["Mình bật mí cho bạn."], {}, ai_style.scan(["Mình bật mí cho bạn."]), ai_style.load_cfg())
        for x in ("ngồi cà phê kể cho bạn", "[nhắc] câu 1: «bật mí»", "ĐỂ YÊN", *ai_style.NGHIA, *ai_style.NGHIA_LOI):
            self.assertIn(x, loc)

    def test_them_tu_chi_o_mot_cho(self):
        cfg = {"patterns": [{"id": "x", "kind": "phrase", "pattern": "từ mới thử", "why": "thử", "muc": "nhac"}]}
        self.assertIn("«từ mới thử»", ai_style.luat_viet(cfg))
        with mock.patch.object(ai_style, "load_cfg", return_value=cfg):
            self.assertEqual(muc("Đây là từ mới thử."), [(1, "từ mới thử", "nhac")])
            self.assertEqual(lint_script("Đây là từ mới thử.")["ai_nhac"], [{"cau": 1, "match": "từ mới thử"}])

    def test_dua_cau_hua_cua_tap_truoc(self):
        with mock.patch.object(ME, "ROOT", self.tmp):
            d = self.tmp / "episodes" / "tap_khac"
            d.mkdir()
            nr.save(d, loi())
            nr.paths(d)["review"].write_text(json.dumps({"cu_hua": DU}), encoding="utf-8")
            self.assertIn("CHUYỆN BỎ NGỎ CỦA CÁC TẬP TRƯỚC", ME.narration_context(self.r))
            self.assertEqual(ME.cau_hua_cu(self.r.id), [nr.sentences(loi())[2]])
            self.r.cu_ke = False
            self.assertNotIn("CHUYỆN BỎ NGỎ", ME.narration_context(self.r))


class SoatCuHua(Nen):
    def test_du_ba_cho(self):
        rv = self.c0(phieu())
        self.assertEqual((rv["verdict"], rv["cu_hua_thieu"]), ("QUA", []))
        self.assertIn('"tra_loi"', self.neon.call_args[0][2])
        for x in ("nói THẲNG vì sao ra chuyện đã kể ở đầu", 'KHÔNG đòi câu hẹn "lát nữa mình kể"', "Chỉ có câu hẹn, câu giục xem", "cả bài chỉ một chuyện bỏ ngỏ", "úp mở giả thì KHÔNG đạt"):
            self.assertIn(x, self.neon.call_args[0][2])
        self.assertNotIn("Cú hứa", ME.C0_FORMAT)

    def test_su_viec_bo_ngo_khong_can_cau_hen(self):
        self.assertFalse(ai_style.la_cau_hen("Khay hàng của mình về tới nơi thì vỡ quá nửa."))
        self.assertEqual(self.c0(phieu(), nar=loi(c3="Khay hàng của mình về tới nơi thì vỡ quá nửa."))["verdict"], "QUA")

    def test_chi_co_cau_hen_thi_khong_dat_du_nguoi_soat_cho_qua(self):
        for c in ("Chuyện gì xảy ra thì lát nữa mình kể.", "Cái khay vỡ thì để mình nói chuyện đó sau.", "Bạn nhớ xem đến cuối nhé, hay lắm đó."):
            rv = self.c0(phieu(), nar=loi(c3=c))
            self.assertEqual((rv["verdict"], len(rv["cu_hua_thieu"])), ("KHONG_QUA", 1), c)
            self.assertIn("chỉ hẹn kể sau", rv["cu_hua_thieu"][0])
        rv = self.c0(phieu(hua={"dat": True, "cau": [2, 3]}), nar=loi(c3="Chuyện gì xảy ra thì lát nữa mình kể."))
        self.assertTrue(rv["cu_hua"]["hua"]["dat"])  # câu 2 đã kể sự việc; câu hẹn đi kèm do mục mot_cho lo

    def test_thieu_cho_nao_bao_dung_cho_do(self):
        for k, ten in ME.CU_HUA_TEN.items():
            rv = self.c0(phieu(**{k: {"dat": False, "cau": [], "ly_do": "không thấy"}}))
            self.assertEqual((rv["verdict"], len(rv["cu_hua_thieu"])), ("KHONG_QUA", 1), k)
            self.assertIn(ten, rv["cu_hua_thieu"][0])
            self.assertIn(ten, ME.c0_issues(rv))  # người viết nhận đúng chỗ thiếu
            het = ME.thoi_doc_lai(ME.thoi_cu_hua(rv))
            self.assertEqual(het["verdict"], "QUA")
            self.assertIn(ten, nr.to_md(loi(), {"review": het}))  # hết vòng: Sếp thấy cảnh báo

    def test_sai_vi_tri(self):
        for k, cau in (("hua", [4]), ("tra_loi", [6])):
            self.assertEqual(self.c0(phieu(**{k: {"dat": True, "cau": cau}}))["verdict"], "KHONG_QUA", k)

    def test_thieu_muc_thi_hoi_lai_mot_lan(self):
        thieu = phieu()
        thieu.pop("cu_hua")
        self.assertEqual((self.c0(thieu, phieu())["verdict"], self.neon.call_count), ("QUA", 2))
        self.assertEqual(len(self.c0(thieu, thieu)["cu_hua_thieu"]), 4)
        sot = phieu()
        sot["cu_hua"].pop("mot_cho")
        self.assertEqual((self.c0(sot, phieu())["verdict"], self.neon.call_count), ("QUA", 2))

    def test_khuon_khac_khong_bi_doi(self):
        self.r.cu_ke = False
        p = phieu()
        p.pop("cu_hua")
        rv = self.c0(p)
        self.assertEqual((rv["verdict"], self.neon.call_count, "cu_hua" in rv), ("QUA", 1, False))
        self.assertNotIn("Cú hứa", self.neon.call_args[0][2])

    def test_loi_cu_va_loi_co_cau_da_duyet_chi_nhac(self):
        hong = phieu(tra_loi={"dat": False, "ly_do": "không thấy"})
        self.r.s.pop("cu_hua")
        rv = self.c0(hong)
        self.assertEqual((rv["verdict"], len(rv["cu_hua_thieu"])), ("QUA", 1))
        self.r.s["cu_hua"] = True
        self.khoa(loi())
        self.assertEqual(self.c0(hong, nar=loi(c4="Bạn để riêng ít tiền mua đồ gói hàng."))["verdict"], "QUA")

    def test_het_vong_con_cau_kho_nghe_nua_van_dung(self):
        rv = self.c0({**phieu(hua={"dat": False}), "doc_lai": [{"cau": 4, "chu": nr.sentences(loi())[3], "ly_do": "khó"}]})
        self.assertEqual(ME.thoi_doc_lai(ME.thoi_cu_hua(rv))["verdict"], "QUA")
        rv = self.c0({**phieu(hua={"dat": False}), "verdict": "KHONG_QUA"})
        self.assertEqual(ME.thoi_doc_lai(ME.thoi_cu_hua(rv))["verdict"], "KHONG_QUA")  # lỗi khác của C0 không được bỏ qua theo


class TuVanAI(Nen):
    def test_chan_va_nhac(self):
        self.assertEqual(muc("Quên bước nào thì mình khai thật."), [(1, "khai thật", "chan")])
        self.assertEqual(muc("Hôm đó quên gì, mình khai đây."), [(1, "mình khai đây", "chan")])
        for t in ("thú thật", "nói thật là", "sự thật là", "bật mí", "tiết lộ", "bí mật nằm ở", "điều bất ngờ là", "chỗ đau nhất", "cú lừa", "đúng một bước", "hãy cùng", "đừng bỏ lỡ"):
            self.assertEqual(muc(f"Chuyện này {t} cái hộp."), [(1, t, "nhac")])

    def test_up_mo_va_guong_chi_nhac(self):
        for c, ten in (("Vì sao thì lát nữa mình kể nhé.", "hen_ke_sau"), ("Cuối video mình chỉ cho bạn cách gói.", "hen_ke_sau"), ("Chuyện cái hộp thì mình kể sau.", "de_noi_sau"), ("Để mình nói phần này sau nhé.", "de_noi_sau"),
                       ("Bạn nhớ xem tới cuối nha.", "xem_toi_cuoi"), ("Gói xong mà vẫn thiếu mất một thứ.", "thieu_mot_thu"), ("Phần mềm này là đồ miễn phí.", "do_mien_phi"), ("Chữ thì còn, ảnh rớt lại hết.", "rot_lai_het")):
            self.assertEqual([(h["id"], h["muc"]) for h in ai_style.scan([c])], [(ten, "nhac")], c)
        for c in ("Khách nói trả tiền sau.", "Bạn còn thiếu một tờ khai hải quan.", "Cuối bài này bạn tự tính được tiền lời.", "Lát nữa shipper tới lấy hàng.", "Khách xem hàng tới cuối tuần."):
            self.assertEqual([h["id"] for h in ai_style.scan([c]) if h["id"] in ("hen_ke_sau", "de_noi_sau", "xem_toi_cuoi", "thieu_mot_thu")], [], c)

    def test_loi_dan_khong_tu_day_up_mo(self):
        """câu mẫu trong lời dặn viết không được phạm chính danh sách từ"""
        for f in (ROOT / "config/skills/hooks_excerpt.md", ROOT / "docs/VIRAL_HOOKS_AND_HUMANIZER.md"):
            for x in ("đúng một thứ", "Bắt đầu từ khoản nhiều người hay quên nhất"):
                self.assertNotIn(x, f.read_text(encoding="utf-8"))

    def test_nghia_thuong_khong_chan(self):
        for c in (["Bạn nhớ không tiết lộ mật khẩu cho ai."], ["Shop phải khai thuế mỗi quý."], ["Bạn cứ khai thật thu nhập là yên tâm."], ["Khách viết: sự thật là hộp bị móp."],
                  ["Tờ khai cần ghi đủ tiền hàng.", "Lần này mình khai thật."], ["Mình khai đây là hàng mẫu."]):
            self.assertNotIn("chan", [x[2] for x in muc(*c)], c)
            self.assertFalse([e for e in ME.narration_lint(self.r, loi(c4=" ".join(c))) if "văn AI" in e and not e.startswith("cảnh báo")])
        self.assertEqual(muc("Shop phải khai thuế mỗi quý."), [])

    def test_tu_nhac_khong_tru_diem(self):
        r = lint_script("Mình bật mí cho bạn nhé.\nĐiều bất ngờ là hộp vẫn nguyên.\nSự thật là giấy lót rẻ lắm.")
        self.assertEqual((r["ai_cliche_hits"], [x["cau"] for x in r["ai_nhac"]]), ([], [1, 2, 3]))
        self.assertTrue(any("cau 2 «Điều bất ngờ là»" in x for x in r["issues"]))

    def test_loi_moi_con_cum_chan_thi_phai_viet_lai(self):
        e = [x for x in ME.narration_lint(self.r, loi(c4="Bạn quên lót giấy thì mình khai thật.")) if "khai thật" in x]
        self.assertTrue(len(e) == 1 and e[0].startswith("câu 4"), e)

    def test_nhac_hien_cho_sep(self):
        self.va(ME, "narration_lint", return_value=[])
        n = loi(c4="Mình bật mí cách lót giấy cho bạn nhé.")
        nr.save(self.r.ep_dir, n)
        md = ME.narration_export(self.r, n, {"usd": 0, "opus": 0, "neon": 0, "t": 0}, "thử")
        self.assertIn("câu 4 «bật mí»", md.read_text(encoding="utf-8"))

    def test_caption(self):
        duoi = "\n\n#a #b #c #d #kienthucecom"
        x = topics.caption_issues("Bật mí cách gói hàng, sao vẫn vỡ? 🤔" + duoi)
        self.assertTrue(len(x) == 1 and x[0].startswith(topics.NHAC) and "Bật mí" in x[0], x)
        self.assertFalse(topics.caption_issues("Mình khai thật, sao hàng vẫn vỡ? 🤔" + duoi)[-1].startswith(topics.NHAC))
        self.assertEqual(topics.caption_issues("Gói kỹ rồi, sao hàng vẫn vỡ? 🤔" + duoi), [])

    def test_soat_goi_dang_bai(self):
        f = self.tmp / "PUBLISH.md"
        for chu, ma, thay in (("Gói hàng kỹ nhé", 0, "không thấy"), ("Đừng bỏ lỡ bài này", 0, "[nhắc] dòng 1"), ("Nay mình khai thật.", 1, "[phải sửa] dòng 1")):
            f.write_text(chu, encoding="utf-8")
            p = subprocess.run([sys.executable, str(ROOT / "scripts/ai_style.py"), str(f)], capture_output=True, text=True, timeout=60)
            self.assertEqual(p.returncode, ma, p.stderr)
            self.assertIn(thay, p.stdout)
            self.assertEqual(f.read_text(encoding="utf-8"), chu)


class DaDuyet(Nen):
    """lời đã duyệt trước khi có luật: không chặn, không đổi chữ"""
    CU = {"c4": "Bạn quên lót giấy thì mình khai thật.", "c5": "Bật mí là băng keo với giấy lót rẻ lắm."}

    def test_da_khoa_khong_goi_model_khong_doi_chu(self):
        n = loi(**self.CU)
        self.khoa(n)
        goi = [self.va(ME, x) for x in ("call_opus", "neon_call")] + [self.va(ai_style, "run"), self.va(doi_chieu, "chay")]
        with contextlib.redirect_stdout(io.StringIO()):
            ME.narration_step(self.r)
        self.assertEqual([g.call_count for g in goi], [0] * 4)
        self.assertEqual(nr.sentences(nr.load(self.r.ep_dir)), nr.sentences(n))
        self.assertTrue(nr.lock_valid(self.r.ep_dir))

    def test_buoc_kich_ban_khong_chan(self):
        n = loi(**self.CU)
        self.assertTrue([e for e in ME.narration_lint(self.r, n) if "khai thật" in e and not e.startswith("cảnh báo")])
        self.khoa(n)
        e = [e for e in ME.narration_lint(self.r, n) if "khai thật" in e]
        self.assertTrue(e and all(x.startswith("cảnh báo") for x in e))

    def test_duyet_bang_phieu_cu_van_duoc(self):
        n = loi(**self.CU)
        nr.save(self.r.ep_dir, n)
        nr.paths(self.r.ep_dir)["review"].write_text(json.dumps({"verdict": "QUA", "narration_sha": nr.narration_sha(n)}), encoding="utf-8")
        self.va(doi_chieu, "chua_dat", return_value=[])
        self.assertTrue(nr.approve(self.r.ep_dir, "người thử")[0])

    def test_buoc_loc_giu_cau_da_duyet(self):
        n = loi(**self.CU)
        self.khoa(n)

        def sua(pf, *a, **k):
            d = json.loads(Path(pf).read_text(encoding="utf-8"))
            for s in d["segments"]:
                for ph in s["phrases"]:
                    ph["text"] = "Câu máy viết lại."
            Path(pf).write_text(json.dumps(d), encoding="utf-8")
            return {"hits_before": [], "hits_after": [], "applied": [], "rejected": [], "opus": None}
        self.va(ai_style, "run", side_effect=sua)
        self.assertEqual(nr.sentences(ME.narration_style(self.r, n)), nr.sentences(n))


if __name__ == "__main__":
    unittest.main()
