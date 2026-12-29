"""Bước chủ đề (Sếp chốt 23/12/2026): 7 cửa, cộng điểm, dưới 5 chủ đề, nguồn lỗi, caption, topics.txt cho make_batch. Không cần mạng."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
os.environ.pop("VH_TAT_CONG_CU", None)  # máy đang tắt agy thì test vẫn chạy như thường; test nào cần thì tự đặt
os.environ["VH_CAM_GOI_MODEL"] = "1"  # không lượt gọi model thật nào lọt ra
import proc_slot  # noqa: E402
import research  # noqa: E402
import topic_sources as nguon  # noqa: E402
import topics as tp  # noqa: E402

NAY = date.today()
CAP = "Bán cả năm không phải nộp thuế, sao vẫn phải báo doanh thu? 🤔\n\n#kienthucecom #hokinhdoanh #banhangonline #thue2027 #doanhthu"


def truoc(n):
    return (NAY - timedelta(days=n)).isoformat()


def chuyen(stt=1, ten="Hộ kinh doanh báo doanh thu cuối năm", mien=("chinhphu.vn", "vnexpress.net"), ngay=3, **k):
    return {"stt": stt, "ten": ten, "tom_tat": "Chuyện thử.", "khan_gia": "trong_nuoc", "tu_khoa": f"từ khoá {stt}", "trung_tap": "",
            "nguon": [{"tieu_de": "t", "don_vi": m, "link": f"https://{m}/bai-{stt}", "ngay_dang": truoc(ngay),
                       "kiem": {"dat": True, "link": f"https://{m}/bai-{stt}", "ngay": truoc(ngay), "ngay_tu": "trang ghi", "tieu_de": "t", "ly_do": ""}} for m in mien], **k}


def phieu(stt=1, **doi):
    c = {str(i): {"dat": True, "ly_do": f"lý do {i}"} for i in (1, 2, 3, 4, 5, 7)}
    c.update(doi)
    return {"stt": stt, "cua": c, "anh_logo": [{"loai": "logo", "ten": "logo eTax Mobile", "lay_o": "gdt.gov.vn"}], "nguon_lac": []}


@contextlib.contextmanager
def kho_gia(da_lam=(), da_bo=(), van_tay=()):
    """kho chung giả (ngoài git), để bài kiểm không đọc lịch sử thật trên máy"""
    with tempfile.TemporaryDirectory() as td, mock.patch.dict(os.environ, {"VH_FP_DIR": str(Path(td) / "_dau-van-tay")}):
        d = Path(td)
        (d / "_dau-van-tay").mkdir()
        for i in van_tay:
            (d / "_dau-van-tay" / f"{i}.json").write_text(json.dumps({"id": i}), encoding="utf-8")
        if da_lam or da_bo:
            (d / "_chu-de.json").write_text(json.dumps({"da_lam": list(da_lam), "da_bo": list(da_bo)}), encoding="utf-8")
        yield d


class Cua(unittest.TestCase):
    def test_qua_du_7(self):
        c = tp.xet_cua(chuyen(), phieu(), [])
        self.assertEqual(list(c), [1, 2, 3, 4, 5, 6, 7])
        self.assertTrue(tp.qua_cua(c))
        self.assertTrue(all(x["ly_do"] for x in c.values()))
        self.assertIn("logo eTax Mobile", c[5]["ly_do"])

    def test_truot_mot_la_loai(self):
        for i in (1, 2, 3, 4, 5, 7):
            c = tp.xet_cua(chuyen(), phieu(**{str(i): {"dat": False, "ly_do": "không hợp"}}), [])
            self.assertFalse(tp.qua_cua(c), i)

    def test_thieu_phan_quyet_hoac_ly_do_la_truot(self):
        self.assertFalse(tp.qua_cua(tp.xet_cua(chuyen(), None, [])))
        self.assertFalse(tp.xet_cua(chuyen(), phieu(**{"3": {"dat": True, "ly_do": ""}}), [])[3]["dat"])
        self.assertFalse(tp.xet_cua(chuyen(), phieu(**{"3": {"dat": "true", "ly_do": "x"}}), [])[3]["dat"])

    def test_cua_anh_phai_neu_anh_that(self):
        for a in ([], [{"ten": "logo Etsy", "lay_o": ""}], [{"ten": "ảnh minh hoạ người bán", "lay_o": "vẽ AI"}], None, ["logo"]):
            self.assertFalse(tp.xet_cua(chuyen(), {**phieu(), "anh_logo": a}, [])[5]["dat"], a)

    def test_cua_nguon(self):
        mot = chuyen(mien=("chinhphu.vn",))
        self.assertFalse(tp.xet_cua(mot, phieu(), [])[6]["dat"])
        trung = chuyen(mien=("chinhphu.vn", "chinhphu.vn"))  # cùng một link hai lần
        self.assertFalse(tp.xet_cua(trung, phieu(), [])[6]["dat"])
        chet = chuyen()
        chet["nguon"][1]["kiem"] = {"dat": False, "ly_do": "máy không mở được (HTTP 404)"}
        c = tp.xet_cua(chet, phieu(), [])
        self.assertFalse(c[6]["dat"])
        self.assertIn("404", c[6]["ly_do"])
        lac = chuyen(nguon_lac=[2])
        self.assertFalse(tp.xet_cua(lac, phieu(), [])[6]["dat"])

    def test_nguon_chinh_thuc_len_dau(self):
        s = tp.nguon_dat(chuyen(mien=("vnexpress.net", "xaydungchinhsach.chinhphu.vn")))
        self.assertEqual([x["chinh_thuc"] for x in s], [True, False])

    def test_cua_lap(self):
        done = [{"id": "bh04", "chu_de": "Mở gian hàng gốm cho người mới"}]
        self.assertFalse(tp.xet_cua(chuyen(ten="Mở gian hàng gốm cho người mới?"), phieu(), done)[7]["dat"])
        self.assertFalse(tp.xet_cua(chuyen(trung_tap="bh04"), phieu(), [])[7]["dat"])
        self.assertTrue(tp.xet_cua(chuyen(ten="Mở gian hàng nến cho người mới"), phieu(), [{"id": "x", "chu_de": "Mở gian hàng gốm cho người mới"}])[7]["dat"])

    def test_chu_de_da_lam_va_da_bo_co_trong_danh_sach(self):
        with kho_gia(da_lam=[{"id": "bh03_gom", "chu_de": "Bán gốm qua mạng"}], da_bo=["Chuyện quá hẹp"], van_tay=["bh05b_dong_goi"]):
            ds = {d["chu_de"]: d["id"] for d in tp.done_episodes()}
            self.assertEqual(tp.next_ids("bh", 2), ["bh06", "bh07"])
        self.assertEqual((ds["Bán gốm qua mạng"], ds["Chuyện quá hẹp"], ds["dong goi"]), ("bh03_gom", "Sếp đã bỏ", "bh05b_dong_goi"))

    def test_kho_trong_van_chay_file_hong_thi_dung(self):
        with kho_gia() as d:
            self.assertEqual(tp.next_ids("zq", 1), ["zq01"])
            (d / "_chu-de.json").write_text("{hỏng", encoding="utf-8")
            with self.assertRaises(SystemExit):
                tp.done_episodes()

    def test_repo_khong_giu_danh_sach_chu_de_da_lam(self):
        self.assertFalse({"da_lam", "da_bo"} & set(tp.CFG))


class Diem(unittest.TestCase):
    TANG = {"tu_khoa": "a", "doan": [10, 10, 20], "cuoi7": 30, "thua": False, "dang_tang": []}

    def test_do_nong(self):
        yt = {"tu_khoa": "a", "video": [{"id": "1", "tieu_de": "x", "kenh": "A", "luot_xem": 30000, "link": "l"}, {"id": "2", "tieu_de": "y", "kenh": "B", "luot_xem": 2000, "link": "l"}]}
        n = tp.do_nong(chuyen(trends=self.TANG, youtube=yt), NAY)
        self.assertEqual((n["moi"], n["tuong_tac"], n["noi"], n["tong"]), (10, 10, 8, 28))
        self.assertEqual(n["nong_o"], ["báo, trang chính thức", "Google Trends", "YouTube"])

    def test_khong_co_so_thi_khong_uoc(self):
        n = tp.do_nong(chuyen(trends={"tu_khoa": "a", "loi": "hỏng"}, youtube={"tu_khoa": "a", "loi": "hỏng"}, ngay=40), NAY)
        self.assertEqual((n["moi"], n["tuong_tac"], n["tang"]), (0, 0, None))
        self.assertIsNone(tp.tang_truong({**self.TANG, "thua": True}))
        self.assertIn(tp.CHUA_CO, tp.dong_trends({"tu_khoa": "a", "loi": "hỏng"}))
        self.assertIn(tp.CHUA_CO, tp.dong_youtube(None))

    def test_do_nong_khong_qua_30(self):
        yt = {"tu_khoa": "a", "video": [{"id": str(i), "tieu_de": "x", "kenh": str(i), "luot_xem": 10**6, "link": "l"} for i in range(9)]}
        t = chuyen(mien=("a.vn", "b.vn", "c.vn", "d.vn"), trends=self.TANG, youtube=yt, ghi_chu=["bài"])
        self.assertEqual(tp.do_nong(t, NAY)["tong"], 30)

    def test_video_va_tu_khoa_lac_khong_duoc_tinh(self):
        v = lambda i, x: {"id": str(i), "tieu_de": f"v{i}", "kenh": str(i), "luot_xem": x, "link": "l"}  # noqa: E731
        t = chuyen(trends=self.TANG, youtube={"tu_khoa": "a", "video": [v(1, 40960), v(2, 1700)]})
        tp.bo_lac(t, [1, "2", 99], True, NAY)
        self.assertEqual((t["nong"]["xem_cao_nhat"], t["nong"]["tang"], t["nong"]["tuong_tac"], t["nong"]["noi"]), (1700, None, 2, 6))
        self.assertEqual([x["id"] for x in t["video_lac"]], ["1"])
        self.assertNotIn("40.960", tp.dong_youtube(t["youtube"]))

    def test_may_cong(self):
        self.assertEqual(tp.cong_diem({"group": 30, "nhieu_nguoi": 20, "hinh": 8, "tong": 99}, {"tong": 25}), (83, ""))
        self.assertEqual(sum(tp.THANG.values()) + 30, 100)

    def test_diem_ngoai_thang(self):
        for g in (36, -1, 30.5, "30", True, None):
            self.assertIsNone(tp.cong_diem({"group": g, "nhieu_nguoi": 20, "hinh": 8}, {"tong": 25})[0], g)


class Caption(unittest.TestCase):
    TAG = "\n\n#a #b #c #d #kienthucecom"

    def test_cau_nao_cung_qua_mien_dung_5_dieu(self):
        self.assertEqual(tp.caption_issues(CAP), [])
        for c in ("Ai đang gửi hàng thu hộ coi chừng, thiếu một tấm ảnh thôi là có thể mất trắng. Bạn chụp đủ chưa?",  # nhắc coi chừng, có câu hỏi, không emoji
                  "Một chiếc điện thoại cũ là đủ chụp ảnh sản phẩm sáng và rõ.",  # nói lợi ích, câu khẳng định, không emoji
                  "Chụp ảnh đẹp hơn trong năm phút 📸✨", "Đừng bấm vào link lạ người mua gửi.", "Khách nhắn tin đòi hoàn, làm gì trước?", "Bán hàng một mình vẫn kịp trả lời khách."):
            self.assertEqual(tp.caption_issues(c + self.TAG), [], c)

    def test_sai_luat(self):
        cau, tag = CAP.split("\n\n")
        for sai, chu in ((cau, "0 hashtag"), (CAP + " #sau", "6 hashtag"), (CAP.replace("#doanhthu", "#thue2027"), "4 hashtag"), (CAP.replace("#kienthucecom", "#ecom"), "thiếu #kienthucecom"),
                         (f"{cau} Vào nhóm nhé\n\n{tag}", "kêu gọi"), (f"{cau} Bấm theo dõi để xem tiếp\n\n{tag}", "kêu gọi"), (CAP.replace("Bán cả năm", "Mình bán cả năm"), "xưng"),
                         ("a" * 161 + self.TAG, "161 ký tự"), (tag, "chưa có câu"), ("", "chưa có câu")):
            self.assertTrue(any(chu in x for x in tp.caption_issues(sai)), (sai, tp.caption_issues(sai)))

    def test_loi_dan_may_theo_loai_tap(self):
        for x in ("coi chừng", "KHÔNG cảnh báo", "5 hashtag", "#kienthucecom", "160 ký tự"):
            self.assertIn(x, tp.LUAT_CAPTION)
        self.assertNotIn("ĐÚNG 1 câu hỏi", tp.LUAT_CAPTION)


class Nguon(unittest.TestCase):
    def mo(self, h):
        return lambda url: (url, h)

    def test_ngay_tren_trang_thang_ngay_khai(self):
        h = '<title>Tin</title><meta property="article:published_time" content="2026-12-01T08:00:00+07:00">'
        r = nguon.kiem_link("https://a.vn/x", "2026-12-20", date(2026, 12, 23), self.mo(h))
        self.assertEqual((r["dat"], r["ngay"]), (True, "2026-12-01"))
        self.assertIn("2026-12-20", r["ly_do"])

    def test_ngay_trong_chu(self):
        for chu in ("Thứ tư, 2/12/2026", "02/12/2026 08:00", "December 2, 2026", "ngày 2 tháng 12 năm 2026", "2026-12-02"):
            self.assertTrue(nguon.kiem_link("https://a.vn/x", "2026-12-02", date(2026, 12, 23), self.mo(f"<title>T</title><p>{chu}</p>"))["dat"], chu)
        self.assertFalse(nguon.kiem_link("https://a.vn/x", "2026-12-02", date(2026, 12, 23), self.mo("<title>T</title>12/12/2026"))["dat"])

    def test_link_hong(self):
        def no(url):
            raise OSError("chết")
        self.assertFalse(nguon.kiem_link("https://a.vn/x", "2026-12-02", mo=no)["dat"])
        self.assertFalse(nguon.kiem_link("https://a.vn/x", "2026-12-02", mo=self.mo("<title>404 Not Found</title> 2026-12-02"))["dat"])
        for u in ("http://127.0.0.1/x", "file:///etc/hosts", "http://[::1]/"):
            self.assertIn("máy không mở được", nguon.kiem_link(u, "2026-12-02")["ly_do"])

    def test_ten_mien(self):
        self.assertEqual(nguon.ten_mien("https://xaydungchinhsach.chinhphu.vn/a"), "chinhphu.vn")
        self.assertEqual(nguon.ten_mien("https://www.dantri.com.vn/a"), "dantri.com.vn")
        self.assertFalse(nguon.chinh_thuc("https://notamazon.com/a"))
        self.assertTrue(nguon.chinh_thuc("https://www.irs.gov/a"))

    def snap(self, v):
        return "\n".join(f'- row\n  - cell "\u202a{i % 28 + 1} thg 10\u202c" [ref=e{i}]\n  - cell "{x}" [ref=f{i}]' for i, x in enumerate(v)) + \
            '\nStaticText "Cụm từ tìm kiếm có liên quan"\n- link "1 payoneer là gì +120%" [ref=e1]\n- link "2 payoneer sign up Đột phá" [ref=e2]'

    def test_doc_trends(self):
        r = nguon.doc_trends(self.snap([10] * 30 + [20] * 30 + [40] * 30), "payoneer")
        self.assertEqual((r["doan"], r["cuoi7"], r["thua"]), ([10, 20, 40], 40, False))
        self.assertEqual(r["dang_tang"], [["payoneer là gì", "+120%"], ["payoneer sign up", "Đột phá"]])
        self.assertTrue(nguon.doc_trends(self.snap([0] * 80 + [90] * 10), "x")["thua"])
        self.assertIn("loi", nguon.doc_trends("trang lỗi", "x"))

    def test_cong_cu_loi_thi_tra_loi(self):
        with mock.patch.object(nguon.subprocess, "run", side_effect=FileNotFoundError("không có")):
            self.assertIn("loi", nguon.trends("a", 0))
            self.assertIn("loi", nguon.youtube("a"))
            self.assertEqual(nguon.binh_luan("a"), [])

    def test_loc_video_lac(self):
        self.assertTrue(nguon.khop_tu_khoa("Thuế hộ kinh doanh 2027 đổi gì", "thuế hộ kinh doanh"))
        self.assertFalse(nguon.khop_tu_khoa("Mô hình quán ăn hết thời", "thuế hộ kinh doanh"))

    def test_ghi_chu_che_so_dien_thoai_email(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "g.md"
            f.write_text("# bài FB\n- Hỏi phí Etsy, 120 bình luận, gọi 0912 345 678 hoặc a.b@c.com\n\n", encoding="utf-8")
            self.assertEqual(tp.doc_ghi_chu(f), ["Hỏi phí Etsy, 120 bình luận, gọi [số điện thoại] hoặc [email]"])
        self.assertEqual(tp.doc_ghi_chu(None), [])


class CaLuot(unittest.TestCase):
    """chạy main() với Neon, Opus, web giả"""

    def chay(self, so, hong=(), neon_ma=0, xet=None, cham=None, them=(), trends=None):
        raw = [{**chuyen(i, ten=f"chuyện số{i} riêng{i} khác{i}"), "tu_khoa": f"khoá {i}"} for i in range(1, so + 1)]

        def neon_gia(ep, ten, prompt, files, timeout, model):
            cd = raw if ten.endswith("san") and not neon_ma else []
            return neon_ma, {"stem": f"/x/{ten}", "seconds": 1.0, "parsed": {"chu_de": cd} if not neon_ma else None, "meta": {"error_verbatim": "Not logged in", "loai_loi": "dang_nhap"}}

        def opus_gia(self_, prompt, ten, can):
            if ten == "opus_cua":
                return {"xet": [phieu(i, **({"1": {"dat": False, "ly_do": "không ai hỏi"}} if i in hong else {})) for i in range(1, so + 1)]} if xet is None else xet
            if ten == "opus_cham":
                return {"cham": [{"stt": i, "diem": {"group": 10 + i, "nhieu_nguoi": 10, "hinh": 5}, "ly_do_diem": {}, "chu_de": f"Chủ đề | số {i}?", "tom_tat": "Tóm\ntắt.",
                                  "vi_sao_nong": "Nóng.", "vi_sao_vao_group": "Hỏi.", "cau_hoi": [1, 99], "cau_mo_dau": "Mở.", "luu_y": "", "caption": CAP} for i in range(1, so + 1)]} if cham is None else cham
            return {"sua": []}
        with kho_gia(da_lam=[{"id": "tnt07_mau", "chu_de": "Tập mẫu"}]), tempfile.TemporaryDirectory() as td, mock.patch.dict(os.environ, {"VH_MODE": "edit", "VH_OUT_ROOT": td}), \
                mock.patch.object(tp.neon, "run", neon_gia), mock.patch.object(proc_slot, "slot", lambda *a: contextlib.nullcontext()), mock.patch.object(tp.Vi, "opus", opus_gia), \
                mock.patch.object(nguon, "youtube", lambda k, n=15: {"tu_khoa": k, "loi": "yt-dlp: hỏng"}), \
                mock.patch.object(nguon, "trends", trends or (lambda k: {"tu_khoa": k, "loi": "Google Trends: hỏng"})), \
                mock.patch.object(nguon, "binh_luan", lambda *a: []), mock.patch.object(nguon, "goi_y_google", lambda k: ["bán hàng có cần đăng ký không"]), \
                mock.patch.object(nguon, "kiem_link", lambda u, n, h=None: {"dat": True, "link": u, "ngay": n, "ngay_tu": "trang ghi", "tieu_de": "t", "ly_do": ""}), \
                mock.patch.object(sys, "argv", ["topics.py", *them]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            ma = 0
            try:
                tp.main()
            except SystemExit as e:
                ma = e.code
            d = next((Path(td) / "_topics").iterdir())
            doc = lambda n: (d / n).read_text(encoding="utf-8") if (d / n).exists() else ""  # noqa: E731
            import make_batch
            return ma, doc("CHU_DE.md"), make_batch.read_topics(d / "topics.txt") if (d / "topics.txt").exists() else None, json.loads(doc("topics.json"))

    def test_nhieu_thi_trinh_5_diem_cao_nhat(self):
        ma, md, txt, d = self.chay(12)
        self.assertEqual((ma, len(txt), d["so_luong"]), (0, 5, {"gom": 12, "qua": 12, "cham": 10}))
        diem = [p["tong"] for p in d["picked"]]
        self.assertEqual(diem, sorted(diem, reverse=True))
        self.assertEqual(diem[0], 10 + 10 + 10 + 5 + d["picked"][0]["_raw"]["nong"]["tong"])
        for muc in ("Vì sao đang nóng", "Vì sao muốn vào group", "Câu người ta hay hỏi", "Câu mở đầu", "Nguồn kèm ngày", "Caption", "| 6. Ít nhất 2 nguồn"):
            self.assertEqual(md.count(muc), 5, muc)
        self.assertIn("Gom được 12 chuyện · qua đủ 7 cửa 12 · được chấm 10 · trình 5", md)

    def test_it_hon_5_van_xong(self):
        ma, md, txt, d = self.chay(4, hong=(1, 2))
        self.assertEqual((ma, len(txt)), (0, 2))
        self.assertIn("không thêm cho đủ", md)
        self.assertIn("không ai hỏi", md)
        self.assertTrue(txt[0][0].startswith("tnt08_"))  # kho giả đã có số 07
        self.assertNotIn("|", txt[0][1])
        self.assertIn("https://chinhphu.vn/bai-", txt[0][1])

    def test_khong_con_chu_de_nao_van_ra_bao_cao(self):
        ma, md, txt, _ = self.chay(2, hong=(1, 2))
        self.assertEqual((ma, txt), (0, []))
        self.assertIn("không có chủ đề nào đạt", md)

    def test_nguon_loi_ghi_chua_co_so(self):
        ma, md, _, d = self.chay(2)
        self.assertEqual(ma, 0)
        self.assertEqual([x for x in d["nguon_loi"] if not x.startswith("Neon")], ["YouTube (gom gợi ý)", "Google Trends", "YouTube"])
        self.assertIn("Google Trends «khoá 1»: chưa có số", md)
        self.assertEqual(d["picked"][0]["_raw"]["nong"]["tuong_tac"], 0)

    def test_neon_loi_het_thi_bao_ma(self):
        self.assertEqual(self.chay(1, neon_ma=4)[0], 4)

    def test_opus_bo_sot_thi_khong_doan(self):
        ma, md, txt, _ = self.chay(3, cham={"cham": []})
        self.assertEqual((ma, txt), (0, []))
        self.assertIn("Opus không trả điểm", md)

    def test_tran_tien(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(tp.subprocess, "run") as r:
            v = tp.Vi(1.0, Path(td))
            v.da = 0.8
            with self.assertRaises(tp.HetTien):
                v.opus("x", "opus_cham", 0.4)
            r.assert_not_called()


class NghienCuu(unittest.TestCase):
    def test_prompt_theo_khan_gia_moi(self):
        p = research.build_prompt("Chủ đề. Khán giả: người Việt, chuyện trong nước.", "tnt", "")
        for cu in ("noi_tiep_tap_truoc", "goi_y_tap_sau", "không lấy ví dụ Shopee", "LLC Mỹ"):
            self.assertNotIn(cu, p)
        for giu in ("Y NGUYÊN từng chữ", "nguồn gốc", "tiền đồng", "ĐỘC LẬP", "khan_gia"):
            self.assertIn(giu, p)

    def test_brief(self):
        card = {"khan_gia": {"nhom": "trong_nuoc", "mo_ta": "hộ kinh doanh bán online", "tien": "VND"}, "noi_tiep_tap_truoc": "x cũ", "goi_y_tap_sau": "y cũ",
                "facts": [{"ma": "R1", "su_that": "s", "trich_nguyen_van": "q", "van_ban": "v", "link": "l"}]}
        b = research.brief_md(card, "bh08_a", "Chủ đề", "tnt")
        for cu in ("tập trước", "tập sau", "x cũ", "y cũ", "LLC"):
            self.assertNotIn(cu, b)
        self.assertIn("hộ kinh doanh bán online", b)
        self.assertIn('"q"', b)
        self.assertIn("VND", b)
        research.brief_md({}, "a", "b", "tnt")  # thẻ cũ thiếu trường vẫn ra BRIEF


if __name__ == "__main__":
    unittest.main()
