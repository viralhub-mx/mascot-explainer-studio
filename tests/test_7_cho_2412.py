"""Test 8 việc Sếp duyệt 24/12/2026: kiểm nguồn thật, đối chiếu độc lập, 3 bản mở đầu, 8 kiểu mở đầu, thang chấm mới, câu giữ người xem,
số liệu sau đăng, bỏ trần tiền. Không mạng, không gọi Opus / Neon. Nội dung bịa, trung tính, không phải tập nào."""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import types
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import anti_repeat as AR  # noqa: E402
import asset_tap  # noqa: E402
import doi_chieu as DC  # noqa: E402
import kiem_nguon as KN  # noqa: E402
import make_batch as MB  # noqa: E402
import make_episode as ME  # noqa: E402
from gia_nguoi_xem import nguoi_xem_qua  # noqa: E402
import narration as nr  # noqa: E402
import ngoai_le as NL  # noqa: E402
import research  # noqa: E402
import so_lieu as SL  # noqa: E402
import topics  # noqa: E402
from bang_so import BS  # noqa: E402
from script_lint import moc_cau  # noqa: E402

THAN = ["Đầu tiên, bạn lấy một chiếc hộp vừa với chậu cây.", "Hộp rộng quá thì cây lắc suốt cả đường đi.", "Lót một lớp giấy vò dưới đáy hộp trước nhé.",
        "Đất trong chậu phải ẩm nhẹ, không để ướt sũng.", "Bọc kín mặt chậu lại để đất không đổ ra ngoài.", "Nhưng chỗ hay gãy nhất lại là ngọn cây đấy.",
        "Bạn buộc nhẹ ngọn vào một que tre nhỏ là được.", "Xong thì chèn giấy quanh chậu cho thật chặt tay.", "Lắc thử hộp, không nghe tiếng gì là đạt rồi.",
        "Dán chữ cây sống lên hai mặt hộp cho dễ thấy.", "Người giao hàng nhìn thấy sẽ nhẹ tay hơn hẳn.", "Gửi đầu tuần để hộp không nằm kho cuối tuần.", "Tóm lại hộp vừa, chậu chặt, ngọn buộc là cây sống.",
        "Cây có gai hay cây mọng nước thì gói kiểu gì?"]
CTA = ["Mỗi loại một kiểu, vào nhóm ở bình luận hỏi nhé."]
BAN = [{"hookType": "cau_hoi", "cau": ["Gửi chậu cây đi xa mà không gãy được không?", "Được, chỉ cần gói đúng ba chỗ này thôi."], "nguon": [], "vi_sao": "đúng nỗi lo"},
       {"hookType": "sai_lam", "cau": ["Nhiều người gửi cây trong hộp rộng cho thoáng.", "Làm vậy thì cây lắc gãy trước khi tới nơi."], "nguon": [], "vi_sao": "ai cũng từng làm"},
       {"hookType": "ke_chuyen", "cau": ["Thử tưởng tượng chị Mai gửi chậu cây đầu tiên.", "Khách mở hộp ra, ngọn cây gãy làm đôi."], "nguon": [], "vi_sao": "thấy ngay cảnh đó"}]


def loi3(**kw) -> dict:
    d = {"id": "zz_cay", "parts": [{"part": "than", "cau": list(THAN)}, {"part": "cta", "cau": list(CTA)}], "nguon": [], "giu": [8],
         "mo_dau": {"khuyen_dung": 1, "chon": 1, "ban": json.loads(json.dumps(BAN))}, **kw}
    return nr.ghep(d, d["mo_dau"]["chon"])


class Tap:
    """thư mục tập tạm + phần của make_episode.Run mà bước lời dùng"""

    def __init__(self, tmp: Path, ma="zz_cay"):
        self.id, self.v6 = ma, True
        self.ep_dir, self.out = tmp / "episodes" / ma, tmp / "outputs" / ma
        self.ep_json, self.mk = self.ep_dir / "episode.json", self.out / "_make"
        self.mk.mkdir(parents=True)
        self.ep_dir.mkdir(parents=True)
        (self.ep_dir / "research.json").write_text(json.dumps({"facts": [{"ma": "R1", "su_that": "hộp vừa thì cây ít gãy"}]}, ensure_ascii=False), encoding="utf-8")
        self.s = {"steps": [], "qc": [], "ai_calls": {"neon": 0, "opus": 0}, "topic": "gói chậu cây"}

    def save(self): pass
    def cap_time(self): pass
    def step(self, *a): self.s["steps"].append(a)


class Nen(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        p = mock.patch.dict(os.environ, {"VH_FP_DIR": str(self.tmp / "_dau-van-tay")})
        p.start()
        self.addCleanup(p.stop)

    def va(self, *a, **k):
        p = mock.patch.object(*a, **k)
        self.addCleanup(p.stop)
        return p.start()


# ---------------------------------------------------------------- 1. kiểm nguồn thật
TRANG = "<html><head><title>Gói cây</title></head><body><p>Khi gửi <b>cây</b> sống, bạn&nbsp;cần để đất ẩm nhẹ.</p>" + "<p>Nội dung khác của trang về cách chăm cây.</p>" * 20 + "</body></html>"


class KiemNguon(unittest.TestCase):
    def mo(self, h=TRANG, cuoi="https://vd.example/goi-cay", td="Gói cây"):
        return lambda url: (cuoi, KN.cac_ban_chu(h), td)

    def kq(self, link="https://vd.example/goi-cay", trich="bạn cần để đất ẩm nhẹ", **k):
        return KN.kiem(link, trich, self.mo(**k))["kq"]

    def test_trang_chu(self):
        for u in ("https://vd.example", "https://vd.example/", "https://vd.example/vi/", "https://vd.example/index.html"):
            self.assertTrue(KN.trang_chu(u), u)
            self.assertEqual(self.kq(link=u), "trang_chu")
        for u in ("https://vd.example/help/115", "https://vd.example/?id=9", "https://vd.example/#/dieu-khoan/12"):
            self.assertFalse(KN.trang_chu(u), u)

    def test_khop_va_khong_khop(self):
        self.assertEqual(self.kq(trich="Khi gửi cây sống,  bạn CẦN để đất ẩm nhẹ"), "khop")          # khoảng trắng, hoa thường, thẻ nằm giữa chữ
        self.assertEqual(self.kq(trich="Khi gửi cây sống … đất ẩm nhẹ"), "khop")
        self.assertEqual(self.kq(trich="đất ẩm nhẹ … Khi gửi cây sống"), "khong_khop")               # sai thứ tự
        self.assertEqual(self.kq(trich="cây phải tưới hai lần mỗi ngày"), "khong_khop")
        self.assertEqual(self.kq(trich="cây"), "khong_khop")                                         # ngắn quá thì trang nào cũng có
        self.assertEqual(self.kq(cuoi="https://vd.example/"), "khong_khop")                          # bị chuyển về trang chủ

    def test_khong_mo_duoc_khong_phai_khop_cung_khong_phai_sai(self):
        def loi(e):
            return KN.kiem("https://vd.example/a", "bạn cần để đất ẩm nhẹ", mock.Mock(side_effect=e))["kq"]
        for ma, kq in ((403, "khong_mo_duoc"), (503, "khong_mo_duoc"), (404, "khong_khop"), (410, "khong_khop")):
            self.assertEqual(loi(urllib.error.HTTPError("u", ma, "x", {}, None)), kq)
        self.assertEqual(loi(TimeoutError("chậm")), "khong_mo_duoc")
        self.assertEqual(self.kq(h="<html><body>Please enable JavaScript to continue</body></html>"), "khong_mo_duoc")
        self.assertNotIn("khong_mo_duoc", KN.HONG)

    @unittest.skipUnless(sys.platform == "darwin", "PDFKit chỉ có trên macOS")
    def test_pdf(self):
        self.assertEqual(KN._pdf(b"%PDF-1.4 hong").strip(), "")
        chu = b"BT /F1 12 Tf 20 100 Td (Keep the soil slightly damp) Tj ET"
        vat = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
               b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 400 200]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
               b"<</Length %d>>stream\n%s\nendstream" % (len(chu), chu), b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
        pdf, vi = b"%PDF-1.4\n", []
        for i, v in enumerate(vat, 1):
            vi.append(len(pdf))
            pdf += b"%d 0 obj\n%s\nendobj\n" % (i, v)
        moc = len(pdf)
        pdf += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % x for x in vi) + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % moc
        self.assertIn("Keep the soil slightly damp", KN._pdf(pdf))

    def the(self):
        return {"facts": [{"ma": "R1", "su_that": "Đất ẩm nhẹ", "trich_nguyen_van": "a", "link": "l1"}, {"ma": "R2", "su_that": "Tưới 77 lần", "trich_nguyen_van": "b", "link": "l2"},
                          {"ma": "R3", "su_that": "Hộp dày 5 lớp", "trich_nguyen_van": "c", "link": "l3"}],
                "hieu_lam": [{"hieu_lam": "x", "su_that": "y", "ma": ["R2"]}], "khong_duoc_noi": []}

    def chay_the(self, kq, tra_lai):
        """kq: mã/trích -> kết quả máy kiểm; tra_lai: facts Neon trả ở lượt tra lại"""
        with tempfile.TemporaryDirectory() as d, mock.patch.object(KN, "kiem", side_effect=lambda link, trich, *a: {"kq": kq[trich], "ly_do": "", "link": link}), \
                mock.patch.object(research.vh_paths, "out_root", return_value=Path(d)), mock.patch.dict(os.environ, {"VH_CACHE_DIR": d}), \
                mock.patch.object(research.neon, "run", return_value=(0, {"parsed": {"facts": tra_lai}, "seconds": 1, "stem": "x", "meta": {}})) as g, \
                contextlib.redirect_stdout(io.StringIO()):
            return (*research.kiem_the(self.the(), "zz", "gói cây"), g.call_count)

    def test_tra_lai_dung_1_luot_roi_loai(self):
        code, the, loai, luot = self.chay_the({"a": "khop", "b": "trang_chu", "c": "khong_khop", "moi": "khop"},
                                              [{"ma": "R2", "su_that": "Tưới 1 lần", "trich_nguyen_van": "moi", "link": "l9"}, {"ma": "R3", "trich_nguyen_van": "c", "link": "l3"}])
        self.assertEqual((code, luot, [f["ma"] for f in the["facts"]], [f["ma"] for f in loai]), (0, 1, ["R1", "R2"], ["R3"]))
        self.assertEqual(the["facts"][1]["su_that"], "Tưới 1 lần")
        self.assertIn("Hộp dày 5 lớp", " ".join(the["khong_duoc_noi"]))

    def test_khong_mo_duoc_van_giu_va_khong_tra_lai(self):
        code, the, loai, luot = self.chay_the({"a": "khop", "b": "khong_mo_duoc", "c": "khop"}, [])
        self.assertEqual((code, luot, len(the["facts"]), loai), (0, 0, 3, []))

    def test_het_su_that_thi_bao(self):
        self.assertEqual(self.chay_the({"a": "trang_chu", "b": "trang_chu", "c": "trang_chu"}, [])[0], 6)

    def test_so_bi_loai_khong_con_duoc_dung(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "research.json").write_text(json.dumps({"facts": [{"ma": "R1", "su_that": "dày 5 cm", "kiem_nguon": {"ly_do": "HTTP 403"}}], "khong_duoc_noi": ["Tưới 77 lần (R2)"]}), encoding="utf-8")
            t = ME.chu_nghien_cuu(Path(d))
        self.assertIn("5", ME._digits(t))
        self.assertFalse({"77", "403"} & set(ME._digits(t)))


# ---------------------------------------------------------------- 2. đối chiếu độc lập
class DoiChieu(Nen):
    def tra(self, tra_loi, nar=None, lan2=None):
        nar = nar or loi3()
        ds = [({"cau": tra_loi}, {"sec": 1, "usd": 0.1}), ({"cau": lan2 or []}, {"sec": 1, "usd": 0.1})]
        self.goi = self.va(DC, "goi_opus", side_effect=ds)
        return DC.tra(nar, DC.muc(nar), "gói cây", self.tmp, "t")

    def du(self, nar=None, **rieng):
        """câu nào cũng khong_can, trừ các mã nêu riêng"""
        return [{"ma": m["ma"], "ket_qua": "khong_can", **rieng.get(m["ma"].replace(".", "_"), {})} for m in DC.muc(nar or loi3())]

    def test_muc_du_ca_3_ban_va_danh_so_theo_bai(self):
        ma = [m["ma"] for m in DC.muc(loi3())]
        self.assertEqual(ma[:7], ["B1.1", "B1.2", "B2.1", "B2.2", "B3.1", "B3.2", "C3"])
        self.assertEqual(DC.muc({"parts": loi3()["parts"]})[0]["ma"], "C1")

    def test_may_khong_tin_suong(self):
        kq, info = self.tra(self.du(C3={"ket_qua": "dung", "link": "https://vd.example/"}, C4={"ket_qua": "dung", "link": "https://vd.example/a"}, C5={"ket_qua": "la"}))
        theo = {m["ma"]: kq[m["khoa"]][0]["ket_qua"] for m in DC.muc(loi3())}
        self.assertEqual((theo["C3"], theo["C4"], theo["C5"], theo["C6"]), ("khong_xac_nhan", "dung", "khong_xac_nhan", "khong_can"))

    def test_bo_sot_thi_hoi_lai_1_lan(self):
        kq, info = self.tra(self.du()[:-1], lan2=[])
        self.assertEqual((self.goi.call_count, kq[DC.muc(loi3())[-1]["khoa"]][0]["ket_qua"], round(info["usd"], 1)), (2, "khong_xac_nhan", 0.2))

    def test_cau_co_so_phai_neu_ly_do(self):
        self.assertTrue(DC.co_so("Phí là ba mươi nghìn đồng mỗi hộp."))
        self.assertTrue(DC.co_so("Hạn là ngày 31 tháng này."))
        self.assertFalse(DC.co_so("Một chiếc hộp là đủ rồi."))
        m = [{"ma": "C1", "chu": "Phí là ba mươi nghìn đồng.", "khoa": "k"}]
        self.assertEqual(DC.ghep_ket_qua(m, [{"ma": "C1", "ket_qua": "khong_can"}])["k"][0]["ket_qua"], "khong_xac_nhan")
        self.assertEqual(DC.ghep_ket_qua(m, [{"ma": "C1", "ket_qua": "khong_can", "thuc_te": "số do người xem tự điền"}])["k"][0]["ket_qua"], "khong_can")

    def test_nho_theo_cau(self):
        nar = loi3()
        self.tra(self.du())
        with mock.patch.object(DC, "tra", wraps=lambda n, can, *a: ({m["khoa"]: [{"ket_qua": "khong_can"}] for m in can}, {"sec": 1})) as t:
            DC.chay(self.tmp, nar, "", self.tmp, "a")
            self.assertEqual(DC.chay(self.tmp, nar, "", self.tmp, "b"), {})        # mọi câu đã đạt: không gọi lại
            nar["parts"][1]["cau"][3] = "Đất trong chậu chỉ cần ẩm nhẹ thôi nhé."
            DC.chay(self.tmp, nar, "", self.tmp, "c")
        self.assertEqual([m["ma"] for m in t.call_args[0][1]], ["C6", "C7"])       # câu đổi và câu đứng ngay sau nó

    def test_loi_nhac_khong_lo_ket_luan_neon(self):
        nar = loi3()
        nar["nguon"] = [{"cau": 3, "so": "BIMAT", "ma": "R1", "ghi_chu": "link cua neon"}]
        self.tra(self.du(), nar)
        p = self.goi.call_args[0][0]
        for x in ("BIMAT", "R1", "link cua neon", "Kiến thức Ecom", "Neon"):
            self.assertNotIn(x, p)
        self.assertIn(THAN[0], p)

    def test_lenh_goi_chi_co_web(self):
        with mock.patch.dict(os.environ, {"VH_CAM_GOI_MODEL": ""}), mock.patch.object(DC.DM.shutil, "which", return_value="/x/claude"), mock.patch.object(DC.DM.subprocess, "run", return_value=types.SimpleNamespace(
                stdout=json.dumps({"result": '{"cau": []}', "total_cost_usd": 0.2}), stderr="")) as g:
            d, info = DC.goi_opus("x", self.tmp, "t")
        cmd = g.call_args[0][0]
        self.assertEqual((cmd[cmd.index("--model") + 1], cmd[cmd.index("--effort") + 1], cmd[cmd.index("--tools") + 1], info["usd"]), ("opus", "medium", "WebSearch,WebFetch", 0.2))
        self.assertEqual(g.call_args[1]["cwd"], self.tmp / "trong")

    def test_chua_dat_thi_khong_khoa_duoc(self):
        nar, ep = loi3(), self.tmp / "episodes" / "zz_cay"
        ep.mkdir(parents=True)
        nr.save(ep, nar)
        nr.paths(ep)["review"].write_text(json.dumps({"verdict": "QUA", "narration_sha": nr.narration_sha(nar)}), encoding="utf-8")
        self.assertIn("chưa được đối chiếu độc lập", nr.approve(ep, "Sếp")[1])
        (ep / "doi_chieu.json").write_text(json.dumps({"cau": {m["khoa"]: [{"ket_qua": "sai" if m["ma"] == "B2.1" else "dung"}] for m in DC.muc(nar)}}), encoding="utf-8")
        self.assertTrue(nr.approve(ep, "Sếp")[0])  # câu sai nằm ở bản không chọn


# ---------------------------------------------------------------- 3 + 4 + 6. ba bản mở đầu, 8 kiểu, câu giữ người xem
def tra_c0(nar, **sua):
    """câu trả lời C0 của Neon, mọi mục đạt"""
    v = {"verdict": "QUA", "sentences": [{"n": i, "text": c, "ok": True} for i, c in enumerate(nr.sentences(nar), 1)], "cong": {g: {"dat": True} for g in ME.LOI_GATES},
         "bon_diem": {k: {"ok": True} for k in ME.BON_DIEM}, "mo_dau": [{"ban": i, **{k: True for k in ME.CHAM_BAN}} for i in (1, 2, 3)], "ban_nen_dung": 2, "doc_lai": []}
    v.update(sua)
    return v


class BaBan(Nen):
    def setUp(self):
        super().setUp()
        self.r = Tap(self.tmp)
        self.va(ME, "write_report")
        self.va(ME, "narration_style", side_effect=lambda r, nar: nar)
        self.va(DC, "tra", side_effect=lambda nar, can, *a: ({m["khoa"]: [{"ket_qua": "khong_can", "khang_dinh": "", "thuc_te": "", "link": ""}] for m in can}, {"sec": 1, "usd": 0.1}))
        self.va(ME, "goi_nguoi_xem", side_effect=nguoi_xem_qua)   # cổng thật thử ở test_nguoi_xem.py
        self.opus = self.va(ME, "call_opus", side_effect=lambda *a, **k: (True, json.dumps(ME._de_sua(loi3()), ensure_ascii=False)))
        self.c0 = self.va(ME, "neon_call", side_effect=lambda r, name, p, f, **k: {"parsed": tra_c0(nr.load(r.ep_dir)), "stem": str(self.tmp / name), "seconds": 1})

    def dung(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            ME.narration_step(self.r)
        return cm.exception.code

    def md(self):
        return (self.r.ep_dir / "narration.md").read_text(encoding="utf-8")

    def test_loi_mau_qua_lint(self):
        self.assertEqual([e for e in ME.narration_lint(self.r, loi3()) if not e.startswith("cảnh báo")], [])

    def test_trinh_ca_3_va_khuyen_dung(self):
        self.assertEqual(self.dung(), 9)
        md = self.md()
        for b in BAN:
            self.assertIn(" ".join(b["cau"]), md)
        self.assertRegex(md, r"\*\*Bản 2\*\* · `sai_lam`[^\n]*KHUYÊN DÙNG")   # theo người soát C0
        self.assertIn("--hook 1|2|3", md)
        self.assertEqual(self.c0.call_count, 1)                                # 1 lượt Neon cho cả 3 bản

    def test_duyet_theo_hook_thi_khoa_dung_ban_da_ghep(self):
        self.dung()
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp", 3)[0])
        lk, nar = nr.load_lock(self.r.ep_dir), nr.load(self.r.ep_dir)
        self.assertEqual((lk["cau"], lk["hook"], nar["hookType"]), (BAN[2]["cau"] + THAN + CTA, 3, "ke_chuyen"))
        self.assertEqual(lk["sha"], nr.sha_of(BAN[2]["cau"] + THAN + CTA))
        self.assertFalse(nr.md_edited(self.md()))
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])                   # duyệt lại không ghi số: giữ bản đã khoá
        self.assertEqual(nr.load_lock(self.r.ep_dir)["hook"], 3)

    def test_khong_ghi_hook_thi_lay_ban_khuyen_dung(self):
        self.dung()
        nr.approve(self.r.ep_dir, "Sếp")
        self.assertEqual(nr.load_lock(self.r.ep_dir)["cau"][:2], BAN[1]["cau"])

    def test_sua_tay_cau_mo_dau_thi_con_1_ban(self):
        self.dung()
        f = self.r.ep_dir / "narration.md"
        i = self.md().index(nr.MD_BEGIN)
        f.write_text(self.md()[:i] + self.md()[i:].replace(BAN[1]["cau"][0], "Sếp tự viết câu mở đầu này cho dễ nghe."), encoding="utf-8")
        self.c0.side_effect = lambda r, name, p, fs, **k: {"parsed": {k2: v for k2, v in tra_c0(nr.load(r.ep_dir)).items() if k2 != "mo_dau"}, "stem": str(self.tmp / name), "seconds": 1}
        n = self.opus.call_count
        self.assertEqual(self.dung(), 9)
        nar = nr.load(self.r.ep_dir)
        self.assertEqual((nr.cac_ban(nar), nr.sentences(nar)[0], self.opus.call_count), ([], "Sếp tự viết câu mở đầu này cho dễ nghe.", n))
        self.assertIn(1, nr.da_duyet(self.r.ep_dir, nar))
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])

    def test_ban_truot_khong_chon_duoc(self):
        def c0(r, name, p, f, **k):
            v = tra_c0(nr.load(r.ep_dir))
            v["mo_dau"][2].update(xuoi=False, ly_do="câu 3 lặp ý")
            return {"parsed": {**v, "verdict": "KHONG_QUA"}, "stem": str(self.tmp / name), "seconds": 1}
        self.c0.side_effect = c0
        self.assertEqual(self.dung(), 9)
        self.assertEqual(self.c0.call_count, ME.CAP_C0)                        # đủ số vòng rồi mới trình phần đạt
        self.assertRegex(self.md(), r"\*\*Bản 3\*\*[^\n]*KHÔNG CHỌN ĐƯỢC")
        self.assertFalse(nr.approve(self.r.ep_dir, "Sếp", 3)[0])
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp", 1)[0])

    def test_1_ban_con_loi_may_khong_lam_dung_ca_bai(self):
        hong = loi3()
        hong["mo_dau"]["ban"][2]["cau"][1] = "Khách mở hộp ra thì thấy ngọn cây đã gãy làm đôi từ lúc nào rồi."
        self.opus.side_effect = lambda *a, **k: (True, json.dumps(ME._de_sua(hong), ensure_ascii=False))
        self.assertEqual(self.dung(), 9)
        self.assertRegex(self.md(), r"\*\*Bản 3\*\*[^\n]*KHÔNG CHỌN ĐƯỢC:\*\* kiểm máy: câu ngoài")
        self.assertEqual((nr.chon_duoc(nr.load(self.r.ep_dir)), self.c0.call_count), ([1, 2], 1))
        n = self.opus.call_count
        self.assertEqual((self.dung(), self.opus.call_count), (9, n))          # chạy lại: bản đã loại thì thôi, không tốn thêm lượt
        self.assertFalse(nr.approve(self.r.ep_dir, "Sếp", 3)[0])
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])

    def test_loi_may_o_than_thi_van_dung(self):
        hong = loi3()
        hong["parts"][1]["cau"][0] = "Hộp vừa."
        self.opus.side_effect = lambda *a, **k: (True, json.dumps(ME._de_sua(hong), ensure_ascii=False))
        self.assertEqual((self.dung(), self.c0.call_count), (2, 0))

    def test_than_truot_thi_dung(self):
        self.c0.side_effect = lambda r, name, p, f, **k: {"parsed": tra_c0(nr.load(r.ep_dir), cong={**{g: {"dat": True} for g in ME.LOI_GATES}, "G7": {"dat": False}}), "stem": str(self.tmp / name), "seconds": 1}
        self.assertEqual(self.dung(), 3)
        self.assertFalse(nr.approve(self.r.ep_dir, "Sếp")[0])

    def test_doi_chieu_sai_thi_opus_sua_trong_cung_so_vong(self):
        def sai(nar, can, *a):
            return {m["khoa"]: [{"ket_qua": "sai" if m["ma"] == "C5" else "khong_can", "khang_dinh": "k", "thuc_te": "nguồn nói khác", "link": "https://vd.example/a"}] for m in can}, {"sec": 1}
        DC.tra.side_effect = sai
        self.assertEqual(self.dung(), 3)
        self.assertEqual((self.c0.call_count, self.opus.call_count), (1, ME.CAP_C0))   # chữ không đổi thì không tốn lượt Neon nữa
        self.assertIn("nguồn nói khác", self.opus.call_args[0][1])

    def test_opus_doi_chieu_loi_thi_khong_trinh(self):
        DC.tra.side_effect = lambda *a: (None, {"error": "mất mạng", "sec": 1})
        self.assertEqual(self.dung(), 6)

    def test_trung_kieu_voi_tap_vua_khoa_loi_van_duyet_duoc(self):
        """Sếp bỏ luật kiểu mở đầu khác 3 tập gần nhất, 24/12/2026"""
        khac = self.tmp / "episodes" / "zz_khac"
        khac.mkdir()
        (khac / "narration.json").write_text('{"hookType": "sai_lam"}', encoding="utf-8")
        (khac / "narration.lock.json").write_text('{"approved_at": "2099-01-01"}', encoding="utf-8")
        self.va(AR, "all_fingerprints", return_value=[{"id": f"t{i}", "hook_type": k, "made_at": "2026-01-01"} for i, k in enumerate(("cau_hoi", "sai_lam", "ke_chuyen"))])
        self.assertEqual(self.dung(), 9)
        self.assertFalse([e for e in ME.narration_lint(self.r, loi3()) if "tập gần nhất" in e])
        ok, msg = nr.approve(self.r.ep_dir, "Sếp", 2)
        self.assertTrue(ok, msg)
        self.assertEqual(nr.load(self.r.ep_dir)["hookType"], "sai_lam")  # vẫn ghi kiểu đã dùng

    def test_loi_dan_cho_dung_du_8_kieu(self):
        self.va(AR, "all_fingerprints", return_value=[{"id": "t1", "hook_type": "sai_lam", "made_at": "2026-01-01"}])
        t = ME.narration_context(self.r)
        dong = next(x for x in t.splitlines() if x.startswith("KIỂU ĐƯỢC DÙNG"))
        for k in BS["mo_dau"]["kieu"]:
            self.assertIn(k, dong)
        self.assertNotIn("KHÔNG lặp kiểu mở đầu", t)

    def test_lint_cau_truc_ban(self):
        d = loi3()
        d["mo_dau"]["ban"][1]["hookType"] = "cau_hoi"
        self.assertIn("khác kiểu", " ".join(ME.loi_mo_dau(d)))
        d["mo_dau"]["ban"][1].update(hookType="giat_gan", cau=["Một câu thôi là đủ rồi bạn nhé."])
        self.assertRegex(" ".join(ME.loi_mo_dau(d)), r"giat_gan.*đúng 2 câu")
        d["mo_dau"]["ban"].pop()
        self.assertIn("cần đúng 3 bản", ME.loi_mo_dau(d)[0])

    def test_loi_cua_1_ban_chi_bao_cho_ban_do(self):
        d = loi3()
        d["mo_dau"]["ban"][1]["cau"][0] = "Hộp rộng quá."
        e = [x for x in ME.narration_lint(self.r, d) if "câu ngoài" in x]
        self.assertEqual(len(e), 1)
        self.assertTrue(e[0].startswith("bản mở đầu 2:"))

    def test_loc_van_phong_sua_dung_cho(self):
        ME.narration_style.side_effect = None
        import ai_style
        def sua(pf, *a, **k):
            d = json.loads(Path(pf).read_text(encoding="utf-8"))
            self.assertEqual(len(d["segments"]), 5)
            d["segments"][1]["phrases"][0]["text"] = "Nhiều người cứ gửi cây trong hộp thật rộng."
            d["segments"][3]["phrases"][0]["text"] = "Trước hết, lấy một chiếc hộp vừa với chậu cây."
            Path(pf).write_text(json.dumps(d), encoding="utf-8")
            self.assertIn("THAY NHAU", k["ghi_chu"])
            return {"applied": [1, 2], "rejected": [], "hits_before": [], "hits_after": [], "opus": {}}
        with mock.patch.object(ai_style, "run", side_effect=sua), mock.patch.dict(os.environ, {"VH_WRITER": ""}):
            nar = self.that_style(self.r, loi3())
        self.assertEqual((nar["mo_dau"]["ban"][1]["cau"][0], nr.sentences(nar)[0], nr.sentences(nar)[2]),
                         ("Nhiều người cứ gửi cây trong hộp thật rộng.", BAN[0]["cau"][0], "Trước hết, lấy một chiếc hộp vừa với chậu cây."))

    that_style = staticmethod(ME.narration_style)


class TamKieu(unittest.TestCase):
    def test_mot_danh_sach(self):
        k = tuple(BS["mo_dau"]["kieu"])
        self.assertEqual(k, ("cau_hoi", "hieu_lam", "con_so", "tinh_huong", "so_sanh", "ke_chuyen", "sai_lam", "ket_qua_truoc"))
        self.assertEqual(AR.HOOK_TYPES, k)
        for t in (ME.NARRATION_TAIL, ME.WRITING_RULES, research.build_prompt("x", "zz", ""), (ROOT / "docs/VIRAL_HOOKS_AND_HUMANIZER.md").read_text(encoding="utf-8"),
                  (ROOT / "docs/CHONG_LAP_VA_KHO.md").read_text(encoding="utf-8"), (ROOT / "docs/DNA.md").read_text(encoding="utf-8")):
            for x in k:
                self.assertIn(x, t)

    def test_khong_con_mau_giat_gan_va_so_khong_nguon(self):
        t = (ROOT / "config/skills/hooks_excerpt.md").read_text(encoding="utf-8") + (ROOT / "docs/VIRAL_HOOKS_AND_HUMANIZER.md").read_text(encoding="utf-8")
        self.assertNotRegex(t, r"\| (?:001|003|006|008|072|074|078|087) \||80% người mới|9 trên 10|70% khách|chết ngay|[Ss]ai lầm chết người|bóc trần")

    def test_duyet_lo_chon_tung_tap(self):
        self.assertEqual(MB.doc_hook("a=2, b=3"), {"a": "2", "b": "3"})
        self.assertEqual(MB.doc_hook(None), {})
        for x in ("a=4", "a", "a=2,b"):
            with self.assertRaises(SystemExit):
                MB.doc_hook(x)


class GiuNguoiXem(unittest.TestCase):
    def loi(self, n=20, **k):
        c = ["Bạn mở hộp ra rồi lót thêm một lớp giấy."] * n
        d = {"parts": [{"part": "hook", "cau": c[:2]}, {"part": "than", "cau": c[2:-1]}, {"part": "cta", "cau": c[-1:]}], **k}
        if k.pop("may", True):
            d["mo_dau"] = {"chon": 1, "ban": [{"hookType": "cau_hoi", "cau": c[:2]}]}
        return ME.loi_giu(d, c, NL.CU)

    def test_phai_roi_vao_giay_20_25(self):
        moc = moc_cau(["Bạn mở hộp ra rồi lót thêm một lớp giấy."] * 20)
        dung = next(i for i, (a, b) in enumerate(moc, 1) if a <= 22 <= b)
        self.assertEqual(self.loi(giu=[dung]), [])
        self.assertIn("chưa khai", self.loi()[0])
        self.assertIn("không rơi vào giây 20–25", self.loi(giu=[4])[0])

    def test_loi_sep_viet_chi_nhac(self):
        self.assertTrue(self.loi(may=False)[0].startswith("cảnh báo"))

    def test_bai_dai_cu_20_25_giay_1_cau(self):
        self.assertIn("bài dài", self.loi(40, giu=[9])[0])
        self.assertEqual(self.loi(40, giu=[9, 18, 27, 34]), [])

    def test_luat_va_cong_moi(self):
        self.assertEqual(ME.LOI_GATES[-2:], ("G7", "G8"))
        for x in ("Giữ người xem", "20–25", "thân bài phải trả lời"):
            self.assertIn(x, ME.WRITING_RULES)
        for x in ('"G7"', '"G8"', "câu đệm"):
            self.assertIn(x, ME.C0_FORMAT)


# ---------------------------------------------------------------- 5. thang chấm
def phieu(mo=8, **sua):
    v = {"diem": 100, "diem_phan": {k: m for k, m in BS["cham"]["phan"].items()}, "bang_chung": {k: [{"giay": 1.0, "thay": "hộp cây"}] for k in ("9", "10", "11")}, "loi_chan": [], "muc_phu": {}}
    v["diem_phan"]["9"] = mo
    v.update(sua)
    return v


class ThangCham(Nen):
    def setUp(self):
        super().setUp()
        self.va(ME.DCH, "doi_chieu", side_effect=lambda v, *a, **k: {"dong": [], "sai": 0, "da_xem": 0, "qua_nguong": False, "nguoi_xem": [], "loi": ""})  # có test riêng

    def cham(self, *phieu_, n=1, r=None):
        r = r or Tap(Path(tempfile.mkdtemp(dir=self.tmp)))
        r.s["locked_sha"] = "k"
        mp4 = self.tmp / "v.mp4"
        mp4.write_bytes(b"x")
        with mock.patch.object(ME, "neon_call", side_effect=[{"parsed": p, "stem": "x", "seconds": 1} for p in phieu_]) as g, contextlib.redirect_stdout(io.StringIO()):
            return ME.qc(r, n, mp4, True), g.call_count, r

    def test_tong_100_va_dung_ti_trong(self):
        p = BS["cham"]["phan"]
        self.assertEqual((sum(p.values()), p["1"], p["2"], p["3"], p["9"], p["10"], p["11"]), (100, 10, 10, 15, 10, 5, 5))
        t = (ROOT / "docs/RUBRIC_CHECKER.md").read_text(encoding="utf-8")
        for k, m in p.items():
            self.assertRegex(t, rf"\| {k}\. [^|]+\| {m} \|")
            self.assertIn(f'"{k}": <x/{m}>', ME.K5_PROMPT)

    def test_mo_dau_duoi_7_la_truot(self):
        for mo, dat in ((6, False), (7, True)):
            q, luot, _ = self.cham(phieu(mo))
            self.assertEqual((q["pass"], luot, q["diem"]), (dat, 1, 90 + mo))     # tổng do máy cộng, không phải số 100 người chấm ghi
        self.assertTrue(any(x["loi"].startswith("[mở đầu]") and x["phan"] == "hinh" for x in self.cham(phieu(6))[0]["issues"]))

    def test_thieu_bang_chung_hoi_lai_1_lan(self):
        thieu = phieu(9, bang_chung={"9": [{"giay": 30, "thay": "x"}], "10": [{"giay": 22, "thay": "x"}], "11": [{"giay": 50, "thay": "x"}]})
        q, luot, _ = self.cham(thieu, phieu(9))
        self.assertEqual((luot, q["pass"], q["thieu"]), (2, True, []))
        q, luot, _ = self.cham(thieu, thieu)
        self.assertEqual((luot, q["pass"]), (2, False))

    def test_sua_hinh_truoc_roi_moi_bao_sep(self):
        yeu = phieu(5, sua_mo_dau={"phan": "loi", "de_xuat": "đổi câu 1"})
        _, _, r = self.cham(yeu)
        with mock.patch.object(ME, "write_report"), contextlib.redirect_stdout(io.StringIO()):
            ME.mo_dau_het_cach(r)                                                 # lần 1: chưa dừng, để người sửa thử bằng hình
            self.cham(yeu, n=2, r=r)
            with self.assertRaises(SystemExit) as cm:
                ME.mo_dau_het_cach(r)
        self.assertEqual(cm.exception.code, 8)
        r.s["locked_sha"] = "lời mới"
        ME.mo_dau_het_cach(r)                                                     # Sếp đã đổi lời: không dừng lại nữa

    def test_loi_moi_thi_khong_lay_video_cu(self):
        _, _, r = self.cham(phieu(9))
        cu = r.s["qc"][0]["mp4"]
        r.s["gate_fixes"] = 2
        ME.loi_moi_vong_moi(r)
        self.assertEqual((r.s["qc"], "gate_fixes" in r.s, len(r.s["qc_loi_cu"])), ([], False, 1))
        self.assertTrue(Path(r.s["qc_loi_cu"][0]["mp4"]).exists())
        self.assertFalse(Path(cu).exists())


# ---------------------------------------------------------------- 2b. kiểm trước khi đăng
class TruocDang(Nen):
    def chay(self, kq_nguon="khop", kq_cau="dung", truoc="khop"):
        ep = self.tmp / "episodes" / "zz_cay"
        ep.mkdir(parents=True, exist_ok=True)
        nar = loi3(nguon=[{"cau": 3, "so": "1", "ma": "R1"}])
        nr.save(ep, nar)
        nr.paths(ep)["lock"].write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": nr.sentences(nar)}), encoding="utf-8")
        (ep / "research.json").write_text(json.dumps({"facts": [{"ma": "R1", "link": "https://vd.example/a", "trich_nguyen_van": "x", "kiem_nguon": {"kq": truoc}}]}), encoding="utf-8")
        ds = {p.name: p.read_bytes() for p in ep.iterdir() if p.is_file()}
        def tra(n, can, *a):
            return (None, {"error": "x"}) if kq_cau is None else ({m["khoa"]: [{"ket_qua": kq_cau, "khang_dinh": "k", "thuc_te": "t", "link": "https://vd.example/a"}] for m in can}, {"sec": 1, "usd": 0.1})
        with mock.patch.object(ME, "ROOT", self.tmp), mock.patch.object(ME.vh_paths, "out_root", return_value=self.tmp / "o"), mock.patch.object(DC, "tra", side_effect=tra) as t, \
                mock.patch.object(KN, "kiem", return_value={"kq": kq_nguon, "ly_do": "", "link": "https://vd.example/a"}), contextlib.redirect_stdout(io.StringIO()) as o:
            ma = ME.kiem_truoc_dang("zz_cay")
        self.assertEqual({p.name: p.read_bytes() for p in ep.iterdir() if p.is_file()}, ds)  # không sửa file nào của tập
        self.cau = [m["ma"] for m in t.call_args[0][1]]
        return ma, o.getvalue()

    def test_ket_luan(self):
        self.assertEqual(self.chay()[0], 0)
        self.assertEqual(self.cau, [f"C{i}" for i in range(1, 18)])               # chỉ lời đã khoá, không xét bản mở đầu khác
        ma, o = self.chay(kq_cau="sai")
        self.assertEqual((ma, "CÓ THAY ĐỔI" in o), (13, True))
        self.assertEqual(self.chay(kq_nguon="khong_khop")[0], 13)
        self.assertEqual(self.chay(kq_nguon="khong_khop", truoc="khong_mo_duoc")[0], 0)
        self.assertEqual(self.chay(kq_nguon="khong_mo_duoc")[0], 0)
        self.assertEqual(self.chay(kq_cau=None)[0], 6)                            # Opus lỗi thì không được báo ĐẠT

    def test_chua_khoa(self):
        with mock.patch.object(ME, "ROOT", self.tmp), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ME.kiem_truoc_dang("khong_co"), 9)


# ---------------------------------------------------------------- 7. số liệu sau đăng
class SoLieu(Nen):
    def setUp(self):
        super().setUp()
        self.va(AR, "all_fingerprints", return_value=[{"id": "zz1", "hook_type": "so_sanh"}, {"id": "zz2", "hook_type": "so_sanh"}])

    def test_chua_co_thi_rong(self):
        self.assertEqual(SL.tom_tat(), "")

    def test_ghi_de_trong_va_tom_tat(self):
        f = SL.ghi("zz1", {"xem_qua_3s": 40.5, "luot_xem": 1000.0})
        d = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual((f.parent.name, d["so"]["luot_xem"], d["so"]["luu"], d["kieu_mo_dau"]), ("_so-lieu", 1000, None, "so_sanh"))
        self.assertNotIn("lưu", SL._dong(d))
        SL.ghi("zz2", {"xem_qua_3s": 50.5})
        self.assertIn("so_sanh 46% (2 tập)", SL.tom_tat())
        with self.assertRaises(SystemExit):
            SL.ghi("zz1", {"luu": 3})
        d = json.loads(SL.ghi("zz1", {"luu": 3}, sua=True).read_text(encoding="utf-8"))
        self.assertEqual((d["so"]["luu"], d["so"]["luot_xem"], d["truoc"][0]["so"]["luu"]), (3, 1000, None))

    def test_so_sai_thi_tu_choi(self):
        for so in ({}, {"xem_qua_3s": 101}, {"luot_xem": -1}, {"luu": 2.5}, {"luot_xem": float("nan")}):
            with self.assertRaises(SystemExit):
                SL.ghi("zz1", so)
        with self.assertRaises(SystemExit):
            SL.ghi("../x", {"luu": 1})

    def test_vao_loi_dan_nguoi_viet(self):
        r = Tap(self.tmp)
        self.assertNotIn("SỐ LIỆU SAU ĐĂNG", ME.narration_context(r))
        SL.ghi("zz1", {"xem_qua_3s": 40.5})
        self.assertIn("xem qua 3 giây 40.5%", ME.narration_context(r))

    def test_edit_ghi_sandbox(self):
        with mock.patch.dict(os.environ, {"VH_HOME": "/vh", "VH_MODE": "edit"}):
            os.environ.pop("VH_FP_DIR")
            self.assertEqual(SL._kho()[-1], Path("/vh/data/_sandbox/kien-thuc-ecom/_so-lieu"))
            os.environ["VH_MODE"] = "run"
            self.assertEqual(SL._kho(), [Path("/vh/data/kien-thuc-ecom/_so-lieu")])


# ---------------------------------------------------------------- 8. chi phí
class ChiPhi(Nen):
    def test_mac_dinh_khong_tran_dat_bien_thi_co(self):
        ma = "import make_episode as m, asset_tap, inspect; print(m.CAP_USD, m.CAP_C0, m.CAP_QC, m.CAP_GATE_FIX)"
        def in_ra(**env):
            e = {k: v for k, v in os.environ.items() if k != "VH_CAP_USD"}
            return subprocess.run([sys.executable, "-c", ma], cwd=ROOT / "scripts", env={**e, **env}, capture_output=True, text=True).stdout.strip()
        self.assertEqual((in_ra(), in_ra(VH_CAP_USD="4"), in_ra(VH_CAP_USD="")), ("inf 3 3 2", "4.0 3 3 2", "inf 3 3 2"))

    def test_topics_khong_tran_thi_khong_gui_co_tran(self):
        for tran, co in ((float("inf"), False), (2.0, True)):
            with mock.patch.object(topics.subprocess, "run", return_value=types.SimpleNamespace(stdout=json.dumps({"result": "{}", "total_cost_usd": 9}), stderr="")) as g, \
                    contextlib.redirect_stdout(io.StringIO()):
                v = topics.Vi(tran, self.tmp)
                v.opus("x", "t", 0.1)
            self.assertEqual("--max-budget-usd" in g.call_args[0][0], co)
        self.assertEqual(v.da, 9)

    def test_bao_cao_du_chi_phi(self):
        r = Tap(self.tmp)
        r.s.update(opus_cost_usd=3.5, claude_calls=[{"name": "loi_viet", "model": "opus", "usd": 3.5}])
        (r.ep_dir / "asset.json").write_text('{"chi_phi_usd": 0.51}', encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            ME.write_report(r)
        t = (r.mk / "BAO_CAO.md").read_text(encoding="utf-8")
        for x in ("~$4.01", "ảnh AI ~$0.51", "loi_viet opus $3.50", "không đặt trần"):
            self.assertIn(x, t)
        self.assertEqual(asset_tap.da_chi(r.ep_json), 0.51)


if __name__ == "__main__":
    unittest.main()
