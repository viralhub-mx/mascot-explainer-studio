"""Test các việc Sếp duyệt 24/12/2026: kiểm nguồn thật, đối chiếu độc lập, thang chấm mới, số liệu sau đăng, bỏ trần tiền; cộng luồng lời một bản mở đầu (26/12/2026). Không mạng, không gọi Opus / Neon. Nội dung bịa, trung tính, không phải tập nào."""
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
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
os.environ.pop("VH_TAT_CONG_CU", None)  # máy đang tắt agy thì test vẫn chạy như thường; test nào cần thì tự đặt
os.environ["VH_CAM_GOI_MODEL"] = "1"  # không lượt gọi model thật nào lọt ra
import anti_repeat as AR  # noqa: E402
import asset_tap  # noqa: E402
import doi_chieu as DC  # noqa: E402
import kiem_nguon as KN  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import research  # noqa: E402
import so_lieu as SL  # noqa: E402
import topics  # noqa: E402
from bang_so import BS  # noqa: E402

THAN = ["Đầu tiên, bạn lấy một chiếc hộp vừa với chậu cây.", "Hộp rộng quá thì cây lắc suốt cả đường đi.", "Lót một lớp giấy vò dưới đáy hộp trước nhé.",
        "Đất trong chậu phải ẩm nhẹ, không để ướt sũng.", "Bọc kín mặt chậu lại để đất không đổ ra ngoài.", "Nhưng chỗ hay gãy nhất lại là ngọn cây đấy.",
        "Bạn buộc nhẹ ngọn vào một que tre nhỏ là được.", "Xong thì chèn giấy quanh chậu cho thật chặt tay.", "Lắc thử hộp, không nghe tiếng gì là đạt rồi.",
        "Dán chữ cây sống lên hai mặt hộp cho dễ thấy.", "Người giao hàng nhìn thấy sẽ nhẹ tay hơn hẳn.", "Gửi đầu tuần để hộp không nằm kho cuối tuần.", "Tóm lại hộp vừa, chậu chặt, ngọn buộc là cây sống.",
        "Cây có gai hay cây mọng nước thì gói kiểu gì?"]
CTA = ["Mỗi loại một kiểu, vào nhóm ở bình luận hỏi nhé."]
MO = ["Gửi chậu cây đi xa mà không gãy được không?", "Được, chỉ cần gói đúng ba chỗ này thôi."]


def loi_mau(**kw) -> dict:
    return {"id": "zz_cay", "topic": "gói chậu cây", "parts": [{"part": "hook", "cau": list(MO)}, {"part": "than", "cau": list(THAN)}, {"part": "cta", "cau": list(CTA)}], "nguon": [], **kw}


def tho(nar) -> str:
    """lời trơn như người viết trả về"""
    return "\n\n".join(" ".join(p["cau"]) for p in nar["parts"])


class Tap:
    """thư mục tập tạm + phần của make_episode.Run mà bước lời dùng"""

    def __init__(self, tmp: Path, ma="zz_cay"):
        self.id, self.v6, self.so = ma, True, None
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
                mock.patch.object(research.vh_paths, "out_root", return_value=Path(d)), mock.patch.dict(os.environ, {"VH_CACHE_DIR": d, "VH_HOME": d}), \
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
        nar = nar or loi_mau()
        ds = [({"cau": tra_loi}, {"sec": 1, "usd": 0.1}), ({"cau": lan2 or []}, {"sec": 1, "usd": 0.1})]
        self.goi = self.va(DC, "goi_opus", side_effect=ds)
        return DC.tra(self.tmp, nar, DC.muc(nar), "gói cây", self.tmp, "t")

    def du(self, nar=None, **rieng):
        """câu nào cũng khong_can, trừ các mã nêu riêng"""
        return [{"ma": m["ma"], "ket_qua": "khong_can", **rieng.get(m["ma"], {})} for m in DC.muc(nar or loi_mau())]

    def test_muc_danh_so_theo_bai(self):
        self.assertEqual([m["ma"] for m in DC.muc(loi_mau())], [f"C{i}" for i in range(1, 18)])

    def test_may_khong_tin_suong(self):
        kq, info = self.tra(self.du(C3={"ket_qua": "dung", "link": "https://vd.example/"}, C4={"ket_qua": "dung", "link": "https://vd.example/a"}, C5={"ket_qua": "la"}))
        theo = {m["ma"]: kq[m["khoa"]][0]["ket_qua"] for m in DC.muc(loi_mau())}
        self.assertEqual((theo["C3"], theo["C4"], theo["C5"], theo["C6"]), ("khong_xac_nhan", "dung", "khong_xac_nhan", "khong_can"))

    def test_bo_sot_thi_hoi_lai_1_lan(self):
        kq, info = self.tra(self.du()[:-1], lan2=[])
        self.assertEqual((self.goi.call_count, kq[DC.muc(loi_mau())[-1]["khoa"]][0]["ket_qua"], round(info["usd"], 1)), (2, "khong_xac_nhan", 0.2))

    def test_cau_co_so_phai_neu_ly_do(self):
        self.assertTrue(DC.co_so("Phí là ba mươi nghìn đồng mỗi hộp."))
        self.assertTrue(DC.co_so("Hạn là ngày 31 tháng này."))
        self.assertFalse(DC.co_so("Một chiếc hộp là đủ rồi."))
        m = [{"ma": "C1", "chu": "Phí là ba mươi nghìn đồng.", "khoa": "k"}]
        self.assertEqual(DC.ghep_ket_qua(m, [{"ma": "C1", "ket_qua": "khong_can"}])["k"][0]["ket_qua"], "khong_xac_nhan")
        self.assertEqual(DC.ghep_ket_qua(m, [{"ma": "C1", "ket_qua": "khong_can", "thuc_te": "số do người xem tự điền"}])["k"][0]["ket_qua"], "khong_can")

    def test_nho_theo_cau(self):
        nar = loi_mau()
        self.tra(self.du())
        with mock.patch.object(DC, "tra", wraps=lambda d, n, can, *a: ({m["khoa"]: [{"ket_qua": "khong_can"}] for m in can}, {"sec": 1})) as t:
            DC.chay(self.tmp, nar, "", self.tmp, "a")
            self.assertEqual(DC.chay(self.tmp, nar, "", self.tmp, "b"), {})        # mọi câu đã đạt: không gọi lại
            nar["parts"][1]["cau"][3] = "Đất trong chậu chỉ cần ẩm nhẹ thôi nhé."
            DC.chay(self.tmp, nar, "", self.tmp, "c")
        self.assertEqual([m["ma"] for m in t.call_args[0][2]], ["C6", "C7"])       # câu đổi và câu đứng ngay sau nó

    def test_loi_nhac_khong_lo_ket_luan_neon(self):
        nar = loi_mau()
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
        nar, ep = loi_mau(), self.tmp / "episodes" / "zz_cay"
        ep.mkdir(parents=True)
        nr.save(ep, nar)
        nr.paths(ep)["review"].write_text(json.dumps({"verdict": "QUA", "narration_sha": nr.narration_sha(nar)}), encoding="utf-8")
        self.assertIn("chưa được đối chiếu độc lập", nr.approve(ep, "Sếp")[1])
        (ep / "doi_chieu.json").write_text(json.dumps({"cau": {m["khoa"]: [{"ket_qua": "dung"}] for m in DC.muc(nar)}}), encoding="utf-8")
        self.assertTrue(nr.approve(ep, "Sếp")[0])


# ---------------------------------------------------------------- 3. luồng lời: viết cả bài, đọc lại một lượt, soát, trình
def tra_c0(**sua):
    """câu trả lời của người soát, mặc định không lỗi"""
    return {"loi": [], "nguon": [], "nhac": [], "tom_tat": "ổn", **sua}


class LuongLoi(Nen):
    """người viết giả: self.viet = các câu trả lời lần lượt; người soát giả: self.soat = các phiếu lần lượt (hết thì lấy cái cuối)"""

    def setUp(self):
        super().setUp()
        self.r = Tap(self.tmp)
        self.va(ME, "write_report")
        self.nguoi_xem = {"kho_hieu": [{"cau": 4, "vi_sao": "KHOHIEU4"}, {"cau": 99, "vi_sao": "x"}], "chu_la": [{"cau": 5, "vi_sao": "CHULA5"}], "muon_luot": [], "nho_gi": "hộp phải vừa chậu"}
        self.xem = self.va(ME.DM, "chay_buoc", side_effect=lambda buoc, lam, **k: {"text": json.dumps(self.nguoi_xem), "sec": 1, "usd": 0.05, "id_that": "claude-opus-5-6"})
        self.tra = self.va(DC, "tra", side_effect=lambda d, nar, can, *a: ({m["khoa"]: [{"ket_qua": "khong_can", "khang_dinh": "", "thuc_te": "", "link": ""}] for m in can}, {"sec": 1, "usd": 0.1}))
        self.viet, self.soat = [tho(loi_mau())], [tra_c0()]
        lay = lambda ds: ds.pop(0) if len(ds) > 1 else ds[0]  # noqa: E731
        self.opus = self.va(ME, "hoi_viet", side_effect=lambda r, de, ten: {"text": lay(self.viet)})
        self.c0 = self.va(ME, "neon_call", side_effect=lambda r, name, p, f, **k: {"parsed": lay(self.soat), "stem": str(self.tmp / name), "seconds": 1})

    def dung(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            ME.narration_step(self.r)
        return cm.exception.code

    def md(self):
        return (self.r.ep_dir / "narration.md").read_text(encoding="utf-8")

    def cau(self):
        return nr.sentences(nr.load(self.r.ep_dir))

    def buoc(self):
        return [c[0][2] for c in self.opus.call_args_list]

    def nap(self, chu):
        f = self.tmp / "loi.txt"
        f.write_text(chu, encoding="utf-8")
        self.r.loi_file = f

    # ---- một bản mở đầu đi hết luồng
    def test_mot_mo_dau_di_het_va_duyet_khong_can_hook(self):
        self.assertEqual(self.dung(), 9)
        self.assertEqual((self.cau(), self.buoc(), self.c0.call_count), (MO + THAN + CTA, ["loi_viet", "loi_viet_doc_lai"], 1))
        self.assertNotIn("--hook", self.md())
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])
        self.assertEqual(nr.load_lock(self.r.ep_dir)["cau"], MO + THAN + CTA)
        ME.narration_step(self.r)                                               # đã khoá: đi tiếp, không dừng
        self.assertEqual(self.opus.call_count, 2)

    def test_ban_doc_lai_duoc_dung_con_tra_loi_lac_thi_bo(self):
        lai = loi_mau()
        lai["parts"][1]["cau"][0] = "Bạn lấy cái hộp nào vừa khít với chậu cây ấy."
        self.viet = [tho(loi_mau()), tho(lai)]
        self.dung()
        self.assertIn("Bạn lấy cái hộp nào vừa khít với chậu cây ấy.", self.cau())
        self.viet = [tho(loi_mau()), "Bài này nghe ổn rồi."]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(nr.sentences(ME.viet_ca_bai(self.r, "x")), MO + THAN + CTA)

    def test_cau_dai_ngan_khong_bi_chan(self):
        d = loi_mau()
        d["parts"][1]["cau"][3:6] = ["Đất ẩm nhẹ.", "Nhưng mà bạn đừng tưới sũng nước ngay trước khi gửi, vì đất nặng thêm rồi nước ngấm ra làm mềm đáy hộp, tới tay khách thì cả hộp lẫn cây đều nát hết cả ra."]
        self.viet = [tho(d)]
        self.assertEqual((self.dung(), self.opus.call_count), (9, 2))

    # ---- dài hơn mức ưu tiên: kể lại gọn đúng một lần, rồi soát lại
    def dai(self, gon, *soat):
        """bài đầu dài gấp đôi phần thân (chừng 85 giây); gon = câu trả lời của lượt kể lại; soat = các phiếu C0"""
        d = loi_mau()
        d["parts"][1]["cau"] = THAN + ["Nhớ " + c[0].lower() + c[1:] for c in THAN]
        self.viet[:] = [tho(d), tho(d), gon]
        self.soat[:] = list(soat) or [tra_c0()]
        self.assertTrue(ME.NL.nhac_dai(ME.giay_uoc(d)))
        return nr.sentences(d)

    def test_bai_dai_ke_lai_gon_mot_lan_roi_soat_va_tra_nguon_lai(self):
        dai = self.dai(tho(loi_mau()))
        self.assertEqual(self.dung(), 9)
        self.assertEqual((self.buoc(), self.c0.call_count, self.tra.call_count), (["loi_viet", "loi_viet_doc_lai", "loi_ke_gon"], 2, 2))
        self.assertEqual(self.cau(), MO + THAN + CTA)
        de, giay = self.opus.call_args[0][1], ME.giay_uoc({"parts": [{"cau": dai}]})
        self.assertIn(f"khoảng {giay:.0f} giây", de)
        self.assertIn("hộp vừa thì cây ít gãy", de)
        self.assertIn(f"bản đầu ước {giay} s", self.md())
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])                    # phiếu soát đúng là của bản gọn

    def test_van_dai_thi_khong_ke_lai_lan_hai(self):
        d = loi_mau()
        d["parts"][1]["cau"] = THAN + ["Nhớ " + c[0].lower() + c[1:] for c in THAN[:8]]
        self.dai(tho(d))
        self.dung()
        self.dung()                                                             # chạy lại --resume cũng không
        self.assertTrue(ME.NL.nhac_dai(ME.giay_uoc(nr.load(self.r.ep_dir))))
        self.assertEqual(self.buoc().count("loi_ke_gon"), 1)

    def test_ke_gon_khong_qua_soat_thi_tra_ban_dai_da_qua(self):
        nguon, kho = tra_c0(loi=[{"loai": "nguon", "cau": [3], "ly_do": "x"}]), tra_c0(loi=[{"loai": "kho_hieu", "cau": [3], "ly_do": "x"}])
        for soat, lan in (([tra_c0(), nguon], 4), ([tra_c0(), kho], 2)):       # sai nguồn: sửa đủ vòng rồi mới thôi; khó hiểu: thôi ngay, không viết lại từ đầu
            with self.subTest(lan=lan):
                for k in ("json", "review"):
                    nr.paths(self.r.ep_dir)[k].unlink(missing_ok=True)
                self.opus.reset_mock(), self.c0.reset_mock()
                dai = self.dai(tho(loi_mau()), *soat)
                self.assertEqual((self.dung(), self.cau(), self.c0.call_count), (9, dai, lan))
                self.assertFalse([b for b in self.buoc() if "viet_lai" in b])
                self.assertNotIn("Đã kể lại gọn", self.md())
                self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])
                nr.void_lock(self.r.ep_dir)
                for f in self.r.ep_dir.glob("narration.lock*"):
                    f.unlink()

    def test_ke_lai_dai_hon_hoac_lac_de_thi_giu_ban_cu(self):
        for gon in ("Bài này ổn rồi.", None):
            with self.subTest(gon=gon):
                nr.paths(self.r.ep_dir)["json"].unlink(missing_ok=True)
                dai = self.dai(gon or "x")
                self.viet[2] = gon or " ".join(dai) + " Thêm một câu nữa cho nó dài hơn."
                self.assertEqual((self.dung(), self.cau()), (9, dai))

    def test_loi_cu_va_loi_nguoi_viet_tay_khong_ke_lai(self):
        dai = self.dai("x")
        cu = {**loi_mau(), "parts": [{"part": "than", "cau": dai}]}
        for d in (cu, {**cu, "keGon": 0, "sep_viet": dai[4:5]}, {**cu, "keGon": 90.0}):
            nr.save(self.r.ep_dir, d)
            self.assertIsNone(ME.ke_gon(self.r, d))
        self.opus.assert_not_called()

    # ---- chọn ý chính trước khi viết
    def nhieu_su_that(self):
        (self.r.ep_dir / "research.json").write_text(json.dumps({"facts": [{"ma": f"R{i}", "su_that": f"điều số {i}."} for i in range(1, 10)]}, ensure_ascii=False), encoding="utf-8")

    def test_chon_y_roi_moi_viet_viet_lai_giu_bo_cu(self):
        self.nhieu_su_that()
        self.viet[:] = [json.dumps({"chon": ["R1", "R3"], "di_kem": {"R3": ["R4"]}}), tho(loi_mau())]
        self.soat[:] = [tra_c0(loi=[{"loai": "kho_hieu", "cau": [2], "ly_do": "x"}]), tra_c0()]
        self.assertEqual(self.dung(), 9)
        self.assertEqual(self.buoc(), ["chon_y", "loi_viet", "loi_viet_doc_lai", "loi_viet_lai1", "loi_viet_lai1_doc_lai"])
        de = self.opus.call_args_list[1][0][1]
        self.assertEqual([i for i in range(1, 10) if f"điều số {i}." in de], [1, 3, 4])
        self.assertEqual(self.opus.call_args_list[3][0][1], de)
        self.assertIn("điều số 9.", self.c0.call_args[0][2])                    # người soát vẫn thấy đủ
        self.assertIn("(3/9 sự thật):** R1 điều số 1.; R3", self.md())
        self.assertIn("để lại: R2 điều số 2.; R5", self.md())

    def test_chon_hong_thi_van_viet_voi_du_su_that(self):
        self.nhieu_su_that()
        self.viet[:] = ["mình chịu", tho(loi_mau())]
        self.assertEqual(self.dung(), 9)
        self.assertIn("điều số 9.", self.opus.call_args_list[1][0][1])
        self.assertNotIn("Ý chính đưa cho người viết", self.md())

    def test_loi_nap_san_khong_qua_khau_chon(self):
        self.nhieu_su_that()
        self.nap(tho(loi_mau()))
        self.assertEqual((self.dung(), self.opus.call_count, self.cau()), (9, 0, MO + THAN + CTA))
        self.assertNotIn("Ý chính đưa cho người viết", self.md())

    # ---- hỏng cách viết: viết lại cả bài; sai dữ kiện: chỉ sửa đúng câu
    def test_hong_cach_viet_thi_viet_lai_ca_bai(self):
        for loai in ("kho_hieu", "mo_dau"):
            with self.subTest(loai):
                r = self.r = Tap(self.tmp, "zz_" + loai)
                self.opus.reset_mock()
                self.soat[:] = [tra_c0(loi=[{"loai": loai, "cau": [2], "ly_do": "RIENGTU nghe không ra"}]), tra_c0()]
                self.assertEqual(self.dung(), 9)
                self.assertEqual(self.buoc(), ["loi_viet", "loi_viet_doc_lai", "loi_viet_lai1", "loi_viet_lai1_doc_lai"])
                de = self.opus.call_args_list[2][0][1]
                self.assertNotIn("RIENGTU", de)                                 # đề viết lại không kèm lời chê hay bản cũ
                self.assertNotIn(THAN[0], de)
                self.assertEqual(de, self.opus.call_args_list[0][0][1])
                self.assertTrue((r.ep_dir / "narration.md").exists())

    def test_sai_du_kien_chi_doi_dung_cau(self):
        self.viet = [tho(loi_mau()), tho(loi_mau()), json.dumps({"sua": [{"cau": 5, "moi": "Lót lớp giấy mỏng dưới đáy hộp là được."}, {"cau": 1, "moi": "Câu này không được đổi."}]})]
        self.soat = [tra_c0(loi=[{"loai": "nguon", "cau": [5], "ly_do": "nguồn nói lớp mỏng", "de_xuat": "lớp mỏng"}]), tra_c0()]
        self.assertEqual(self.dung(), 9)
        self.assertEqual(self.buoc()[2:], ["loi_sua1"])
        self.assertEqual(self.cau(), [*MO, *THAN[:2], "Lót lớp giấy mỏng dưới đáy hộp là được.", *THAN[3:], *CTA])

    def test_doi_chieu_sai_sua_trong_cung_so_vong(self):
        self.tra.side_effect = lambda d, nar, can, *a: ({m["khoa"]: [{"ket_qua": "sai" if m["ma"] == "C5" else "khong_can", "khang_dinh": "k", "thuc_te": "nguồn nói khác", "link": "https://vd.example/a"}] for m in can}, {"sec": 1})
        self.viet = [tho(loi_mau()), tho(loi_mau()), '{"sua": []}']
        self.assertEqual(self.dung(), 3)
        self.assertEqual((self.c0.call_count, self.opus.call_count), (1, 2 + ME.CAP_C0 - 1))   # chữ không đổi thì không tốn lượt soát nữa
        self.assertIn("nguồn nói khác", self.opus.call_args[0][1])
        self.assertFalse(nr.approve(self.r.ep_dir, "Sếp")[0])

    def test_qua_3_vong_thi_dung_bao_sep(self):
        self.soat = [tra_c0(loi=[{"loai": "mo_dau", "cau": [1, 2], "ly_do": "úp mở"}])]
        self.assertEqual((self.dung(), self.c0.call_count), (3, ME.CAP_C0))
        self.assertIn("úp mở", self.md())
        self.assertFalse(nr.approve(self.r.ep_dir, "Sếp")[0])

    def test_loai_la_va_lach_luat_chi_nhac(self):
        self.soat = [tra_c0(loi=[{"loai": "van_phong", "cau": [4], "ly_do": "câu hơi dài"}], nhac=["có chỗ chỉ cách lách luật"])]
        self.assertEqual((self.dung(), self.opus.call_count), (9, 2))
        for x in ("câu hơi dài", "có chỗ chỉ cách lách luật"):
            self.assertIn(x, self.md())

    def test_tra_loi_hong_mau_hoi_lai_dung_1_lan(self):
        self.soat = [None]
        self.assertEqual((self.dung(), self.c0.call_count), (6, 2))

    def test_qua_tran_do_dai_thi_viet_lai_ca_bai(self):
        dai = loi_mau()
        dai["parts"][1]["cau"] = THAN * 4
        self.viet = [tho(dai), tho(dai), tho(loi_mau())]
        self.assertEqual((self.dung(), self.buoc()[2:]), (9, ["loi_viet_lai1", "loi_viet_lai1_doc_lai"]))
        self.assertIn("Bản viết trước: độ dài ước lượng", self.opus.call_args_list[2][0][1])

    def test_opus_doi_chieu_loi_thi_khong_trinh(self):
        self.tra.side_effect = lambda *a: (None, {"error": "mất mạng", "sec": 1})
        self.assertEqual(self.dung(), 6)

    # ---- người xem độc lập: chỉ ghi cho Sếp biết
    def test_nguoi_xem_doc_1_luot_khong_chan_khong_va(self):
        self.assertEqual((self.dung(), self.xem.call_count, self.opus.call_count), (9, 1, 2))
        self.assertIn("khó hiểu ở câu 4: KHOHIEU4", self.md())
        self.assertIn("chữ không ai nói ngoài đời ở câu 5: CHULA5", self.md())
        self.assertNotIn("câu 99", self.md())
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])
        nr.paths(self.r.ep_dir)["lock"].rename(self.tmp / "k")
        self.dung()
        self.assertEqual(self.xem.call_count, 1)                                # lời không đổi: không đọc lại

    def test_nguoi_xem_hong_thi_bo_qua(self):
        self.xem.side_effect = ME.DM.DungModel("soat_loi", [("neon", "hết hạn mức")])
        self.assertEqual(self.dung(), 9)
        self.assertNotIn("Người xem thử", self.md())
        self.xem.side_effect, self.nguoi_xem = lambda *a, **k: {"text": "ừ hay đấy", "sec": 1}, None
        self.assertEqual(self.dung(), 9)

    # ---- lời viết sẵn ở ngoài
    def test_nap_loi_viet_san_giu_nguyen_tung_chu(self):
        chu = "\ufeff" + tho(loi_mau()).replace("Hộp rộng quá", "Hộp  rộng quá") + "\n"
        self.nap(chu)
        self.assertEqual(self.dung(), 9)
        self.assertEqual((self.opus.call_count, self.c0.call_count), (0, 1))
        self.assertEqual(nr.squash("".join(self.cau())), nr.squash(chu.lstrip("\ufeff")))
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])
        with contextlib.redirect_stdout(io.StringIO()):
            ME.narration_step(self.r)                                           # vẫn kèm --loi: không nạp lại, khoá còn nguyên
        self.assertIsNotNone(nr.lock_valid(self.r.ep_dir))

    def test_loi_viet_san_khong_bao_gio_bi_viet_lai(self):
        self.nap(tho(loi_mau()))
        self.soat = [tra_c0(loi=[{"loai": "kho_hieu", "cau": [3], "ly_do": "hơi khó"}])]
        self.assertEqual((self.dung(), self.opus.call_count), (9, 0))           # cách viết: chỉ nhắc
        self.assertIn("hơi khó", self.md())
        self.r = Tap(self.tmp, "zz_hai")
        self.nap(tho(loi_mau()))
        self.soat = [tra_c0(loi=[{"loai": "nguon", "cau": [3], "ly_do": "không có nguồn"}])]
        self.assertEqual((self.dung(), self.opus.call_count), (3, 0))           # dữ kiện: dừng báo, không tự sửa
        self.assertEqual(self.cau(), MO + THAN + CTA)

    def test_nap_file_moi_thay_ban_dang_co_va_giu_ban_cu(self):
        self.dung()
        self.nap(tho(loi_mau()).replace("Hộp rộng quá", "Hộp mà rộng quá"))
        self.assertEqual(self.dung(), 9)
        self.assertIn("Hộp mà rộng quá thì cây lắc suốt cả đường đi.", self.cau())
        self.assertTrue(list(self.r.ep_dir.glob("narration.truoc-*.json")))

    def test_loi_qua_ngan_thi_dung_truoc_khi_tra_nguon(self):
        self.nap("Hộp to quá. Cây lắc lư.\n\nChèn giấy vào.\n\nVào nhóm ở bình luận nhé.")
        with self.assertRaises(SystemExit) as e, contextlib.redirect_stdout(io.StringIO()) as ra:
            ME.soat_loi_som(self.r, self.r.loi_file)
        self.assertEqual(e.exception.code, 3)
        self.assertIn("độ dài ước lượng", ra.getvalue())
        self.nap(tho(loi_mau()))
        ME.soat_loi_som(self.r, self.r.loi_file)  # lời đạt: đi tiếp

    def test_file_khong_phai_loi_thi_tu_choi(self):
        self.nap("Một câu thôi.")
        self.assertEqual(self.dung(), 2)

    def test_sua_tay_1_cau_thi_may_khong_viet_lai(self):
        self.dung()
        f = self.r.ep_dir / "narration.md"
        i = self.md().index(nr.MD_BEGIN)
        f.write_text(self.md()[:i] + self.md()[i:].replace(MO[0], "Sếp tự viết câu mở đầu này cho dễ nghe."), encoding="utf-8")
        n = self.opus.call_count
        self.soat = [tra_c0(loi=[{"loai": "mo_dau", "cau": [1], "ly_do": "chưa thẳng"}])]
        self.assertEqual((self.dung(), self.opus.call_count), (9, n))
        self.assertEqual(self.cau()[0], "Sếp tự viết câu mở đầu này cho dễ nghe.")
        self.assertIn(1, nr.da_duyet(self.r.ep_dir, nr.load(self.r.ep_dir)))
        self.assertTrue(nr.approve(self.r.ep_dir, "Sếp")[0])


class TamKieu(unittest.TestCase):
    """kiểu mở đầu chỉ còn là nhãn để thống kê (máy chọn cảnh ghi), không còn là luật viết"""

    def test_mot_danh_sach(self):
        k = tuple(BS["mo_dau"]["kieu"])
        self.assertEqual(k, ("cau_hoi", "hieu_lam", "con_so", "tinh_huong", "so_sanh", "ke_chuyen", "sai_lam", "ket_qua_truoc"))
        self.assertEqual(AR.HOOK_TYPES, k)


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
        nar = loi_mau(nguon=[{"cau": 3, "so": "1", "ma": "R1"}])
        nr.save(ep, nar)
        nr.paths(ep)["lock"].write_text(json.dumps({"sha": nr.narration_sha(nar), "cau": nr.sentences(nar)}), encoding="utf-8")
        (ep / "research.json").write_text(json.dumps({"facts": [{"ma": "R1", "link": "https://vd.example/a", "trich_nguyen_van": "x", "kiem_nguon": {"kq": truoc}}]}), encoding="utf-8")
        ds = {p.name: p.read_bytes() for p in ep.iterdir() if p.is_file()}
        def tra(d, n, can, *a):
            return (None, {"error": "x"}) if kq_cau is None else ({m["khoa"]: [{"ket_qua": kq_cau, "khang_dinh": "k", "thuc_te": "t", "link": "https://vd.example/a"}] for m in can}, {"sec": 1, "usd": 0.1})
        with mock.patch.object(ME, "ROOT", self.tmp), mock.patch.object(ME.vh_paths, "out_root", return_value=self.tmp / "o"), mock.patch.object(DC, "tra", side_effect=tra) as t, \
                mock.patch.object(KN, "kiem", return_value={"kq": kq_nguon, "ly_do": "", "link": "https://vd.example/a"}), contextlib.redirect_stdout(io.StringIO()) as o:
            ma = ME.kiem_truoc_dang("zz_cay")
        self.assertEqual({p.name: p.read_bytes() for p in ep.iterdir() if p.is_file()}, ds)  # không sửa file nào của tập
        self.cau = [m["ma"] for m in t.call_args[0][2]]
        return ma, o.getvalue()

    def test_ket_luan(self):
        self.assertEqual(self.chay()[0], 0)
        self.assertEqual(self.cau, [f"C{i}" for i in range(1, 18)])             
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

    def test_chi_nguoi_cham_chu_de_xem(self):
        """người chấm chủ đề được xem số sau đăng; người viết lời thì không (đề viết chỉ có chủ đề, người nghe, sự thật)"""
        import viet_loi
        self.assertEqual(SL.tom_tat(), "")
        SL.ghi("zz1", {"xem_qua_3s": 40.5})
        self.assertIn("xem qua 3 giây 40.5%", SL.tom_tat())
        self.assertNotIn("40.5", viet_loi.de_viet(Tap(self.tmp).ep_dir, "x"))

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
