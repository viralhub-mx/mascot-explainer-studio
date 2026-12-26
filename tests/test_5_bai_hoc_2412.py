"""5 bài học đưa vào khuôn chung (Sếp duyệt 24/12/2026): soát dễ hiểu, đối chiếu nhận xét của người chấm, cặp âm đọc giống nhau, lúc nhạc vào, búa mở màn.
Không mạng, không gọi model, không dựng hình. Mọi câu ở đây tự đặt, không lấy từ tập nào."""
import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import build_episode as BE  # noqa: E402
import doi_model as DM  # noqa: E402
import dung_v6 as DV  # noqa: E402
import khuon6 as K  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import nhac  # noqa: E402
import qa_nhac as QN  # noqa: E402
import qa_v6  # noqa: E402
import run_qa as RQ  # noqa: E402
import vi_text as VT  # noqa: E402
from bang_so import BS  # noqa: E402
from gia_nguoi_xem import nguoi_xem_qua  # noqa: E402
from mau_bua_cuoi import ve_bua_cuoi  # noqa: E402
from test_7_cho_2412 import BAN, Nen, Tap, loi3, phieu, tra_c0  # noqa: E402

try:
    import doi_chieu_hinh as DCH
except ImportError:  # code cũ chưa có
    DCH = None

MAU = ("mau_v6_chup_anh", "mau_v6_dong_goi")
im = lambda: contextlib.redirect_stdout(io.StringIO())  # noqa: E731


def mau(ten):
    return tuple(json.loads((ROOT / "examples" / ten / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


# ---------------------------------------------------------------- 1. đọc như người mới
KHO = "Bên kia trừ xong thì cái đó mới về bên này."  # câu khó hiểu tự đặt: "bên kia", "cái đó" không rõ chỉ ai
VUONG = {"vuong": "cái đó", "ly_do": "không biết cái gì về, bên nào trừ", "de_xuat": "Sàn trừ phí xong thì tiền mới về ví bạn."}


class DeHieu(Nen):
    def setUp(self):
        super().setUp()
        self.r = Tap(self.tmp)
        self.va(ME, "write_report")
        self.va(ME, "narration_style", side_effect=lambda r, nar: nar)
        self.va(ME, "goi_nguoi_xem", side_effect=nguoi_xem_qua)
        import doi_chieu as DC
        self.va(DC, "tra", side_effect=lambda nar, can, *a: ({m["khoa"]: [{"ket_qua": "khong_can", "khang_dinh": "", "thuc_te": "", "link": ""}] for m in can}, {"sec": 1, "usd": 0.1}))
        kho = loi3()
        kho["parts"][1]["cau"][3] = KHO
        self.kho = kho
        self.opus = self.va(ME, "call_opus", side_effect=[(True, json.dumps(ME._de_sua(x), ensure_ascii=False)) for x in (kho, loi3(), loi3(), loi3())])

    def c0(self, dl):
        """dl(nar) -> mục doc_lai của phiếu (None = người soát bỏ sót mục này)"""
        def g(r, name, p, f, **k):
            self.prompt = p
            nar = nr.load(r.ep_dir)
            v = tra_c0(nar, doc_lai=dl(nar))
            if v["doc_lai"] is None:
                v.pop("doc_lai")
            return {"parsed": v, "stem": str(self.tmp / name), "seconds": 1}
        self.neon = self.va(ME, "neon_call", side_effect=g)

    def dung(self):
        with im(), self.assertRaises(SystemExit) as cm:
            ME.narration_step(self.r)
        return cm.exception.code

    @staticmethod
    def thay_kho(nar):
        c = nr.sentences(nar)
        return [{"cau": c.index(KHO) + 1, "chu": KHO, **VUONG}] if KHO in c else []

    def test_cau_kho_duoc_viet_lai_truoc_khi_trinh(self):
        self.c0(self.thay_kho)
        self.assertEqual(self.dung(), 9)
        self.assertIn("doc_lai", self.prompt)
        self.assertEqual((self.neon.call_count, self.opus.call_count), (2, 2))  # soát, viết lại, soát lại
        self.assertIn(VUONG["ly_do"], self.opus.call_args[0][1])                # người viết nhận đúng lý do
        self.assertNotIn(KHO, nr.sentences(nr.load(self.r.ep_dir)))

    def test_khong_qua_3_vong_roi_van_trinh_kem_canh_bao(self):
        self.opus.side_effect = lambda *a, **k: (True, json.dumps(ME._de_sua(self.kho), ensure_ascii=False))
        self.c0(self.thay_kho)
        self.assertEqual(self.dung(), 9)
        self.assertLessEqual(self.neon.call_count, ME.CAP_C0)
        md = (self.r.ep_dir / "narration.md").read_text(encoding="utf-8")
        self.assertIn("Người mới có thể phải nghe lại", md)
        self.assertIn(VUONG["ly_do"], md)

    def test_cau_sep_tu_viet_chi_canh_bao(self):
        self.opus.side_effect = lambda *a, **k: (True, json.dumps(ME._de_sua(self.kho), ensure_ascii=False))
        self.c0(self.thay_kho)
        n = nr.sentences(self.kho).index(KHO) + 1
        self.va(nr, "da_duyet", return_value={n})
        self.assertEqual(self.dung(), 9)
        self.assertEqual((self.neon.call_count, self.opus.call_count), (1, 1))  # không viết lại
        self.assertIn(KHO, nr.sentences(nr.load(self.r.ep_dir)))
        self.assertIn("Người mới có thể phải nghe lại", (self.r.ep_dir / "narration.md").read_text(encoding="utf-8"))

    def test_nguoi_soat_bo_sot_thi_hoi_lai_dung_1_lan(self):
        self.c0(lambda nar: None)
        self.r.ep_dir.joinpath("scripts").mkdir(exist_ok=True)
        with im():
            rv = ME.narration_c0(self.r, loi3(), 1)
        self.assertEqual((rv["verdict"], self.neon.call_count), ("KHONG_QUA", 2))

    def test_cau_mo_dau_ghi_dung_ban(self):
        x = {"cau": 1, "ban": 2, "chu": BAN[1]["cau"][0], **VUONG}
        rv = ME.xet_doc_lai({"verdict": "QUA"}, {"doc_lai": [x]}, nr.sentences(loi3()), set(), BAN)
        self.assertEqual((rv["verdict"], rv["doc_lai"][0]["ban"], rv["doc_lai"][0]["cau"]), ("KHONG_QUA", 2, 1))


# ---------------------------------------------------------------- 2. nhận xét của người chấm đối chiếu với khung hình
def phieu_ta(n_sai, n_dung):
    return phieu(9, loi_can_sua=[{"giay": float(i), "cau": i, "loi": f"{'voi tím' if i <= n_sai else 'hộp cây'} số {i}", "phan": "hinh"} for i in range(1, n_sai + n_dung + 1)])


class DoiChieuHinh(Nen):
    def setUp(self):
        super().setUp()
        self.assertIsNotNone(DCH, "chưa có scripts/doi_chieu_hinh.py")
        self.va(DCH, "dai_khung", side_effect=lambda mp4, g, out: out)
        self.nhin = self.va(DM, "nhin", side_effect=self.mat)

    @staticmethod
    def mat(cau, anh, canh, ten, buoc, viet):
        dong = [x for x in cau.splitlines() if x.startswith("Ảnh ")]
        return {"_model": "opus", "kq": [{"so": i, "thay": "hộp cây", "ket_qua": "sai" if "voi tím" in x else "dung"} for i, x in enumerate(dong, 1)]}

    def cham(self, *ps, n=1, tran=3):
        r = Tap(self.tmp)
        mp4 = self.tmp / "v.mp4"
        mp4.write_bytes(b"x")
        with mock.patch.object(ME, "neon_call", side_effect=[{"parsed": p, "stem": "x", "seconds": 1} for p in ps]) as g, im():
            r.step = r.cap_time = lambda *a, **k: None
            return (*ME.cham(r, n, mp4, True, tran), g.call_count, r)

    def test_ta_sai_thi_danh_dau_va_khong_dua_cho_nguoi_sua(self):
        n, q, luot, _ = self.cham(phieu_ta(1, 3))
        self.assertEqual((n, luot, q["doi_chieu_hinh"]["sai"]), (1, 1, 1))
        self.assertFalse([x for x in q["issues"] if "voi tím" in str(x)])
        self.assertEqual(len([x for x in q["issues"] if "hộp cây" in str(x)]), 3)
        self.assertTrue([x for x in ME.bao_doi_chieu(q) if "voi tím" in x])

    def test_khen_sai_cung_bi_bat(self):
        v = phieu(9)
        v["bang_chung"]["9"].append({"giay": 2.0, "thay": "voi tím rất nổi bật"})
        _, q, _, _ = self.cham(v)
        self.assertEqual([x["muc"] for x in q["ta_sai"]], ["bang_chung.9"])

    def test_qua_nguong_thi_cham_lai_va_tinh_vao_so_lan(self):
        n, q, luot, r = self.cham(phieu_ta(4, 2), phieu(9))
        self.assertEqual((n, luot, len(r.s["qc"]), bool(r.s["qc"][0].get("bo")), r.s["qc"][0]["pass"], q["pass"]), (2, 2, 2, True, False, True))

    def test_het_luot_thi_giu_phieu_va_bao(self):
        n, q, luot, _ = self.cham(phieu_ta(4, 2), n=3)
        self.assertEqual((n, luot, q.get("bo")), (3, 1, None))
        self.assertTrue([x for x in ME.bao_doi_chieu(q) if "hết lượt chấm" in x])

    def test_thieu_giay_thi_hoi_lai(self):
        thieu = phieu(9, loi_can_sua=[{"cau": 2, "loi": "hộp cây mờ", "phan": "hinh"}])
        _, q, luot, _ = self.cham(thieu, thieu)
        self.assertEqual(luot, 2)
        self.assertFalse([x for x in q["issues"] if "hộp cây mờ" in str(x)])

    def test_loi_chan_khong_giay_van_giu(self):
        v = {"loi_chan": [{"ma": "X1", "mo_ta": "số sai"}]}
        self.assertEqual(DCH.bo_ta_sai(v, DCH.doi_chieu(v, self.tmp / "v.mp4", self.tmp / "d"))["loi_chan"], v["loi_chan"])

    def test_het_may_nhin_thi_giu_nguyen_va_ghi_ro(self):
        self.nhin.side_effect = DM.DungModel(DCH.BUOC, [("opus", "hết hạn mức")])
        _, q, luot, _ = self.cham(phieu_ta(4, 0))
        self.assertEqual((luot, len([x for x in q["issues"] if "voi tím" in str(x)])), (1, 4))
        self.assertTrue(q["doi_chieu_hinh"]["loi"])

    def test_nguoi_cham_khong_tu_doi_chieu(self):
        self.assertEqual(DM.cfg()["buoc"][DCH.BUOC]["soat_bai_cua"], ["cham_video"])
        self.assertEqual(DM.thu_tu(DCH.BUOC), ["opus", "neon"])
        self.cham(phieu(9))
        self.assertEqual(self.nhin.call_args[0][5], {"neon"})  # nói thẳng ai vừa chấm, không trông vào sổ
        goi = []
        for cham, mong in (("neon", "opus"), ("opus", "neon")):
            DM.chay_buoc(DCH.BUOC, lambda m: goi.append(m.khoa) or {"text": "{}"}, so=DM.So(self.tmp / f"{cham}.jsonl"), viet={cham})
            self.assertEqual(goi[-1], mong)


# ---------------------------------------------------------------- 3. cặp âm đọc giống nhau
CAU = "Bạn để giấy trong rổ rồi dán kín."


class CungAm(unittest.TestCase):
    def test_chi_lech_cap_am_thi_khong_chan(self):
        for nghe in ("Bạn để dấy trong rổ rồi dán kín.", "Bạn để giấy chong rổ rồi dán kín.", "Bạn để giấy trong dổ rồi rán kín."):
            self.assertEqual(VT.both_wrong(CAU, nghe, nghe), [], nghe)
            self.assertTrue(VT.cung_am(CAU, nghe, nghe), nghe)

    def test_nghe_sai_that_van_chan(self):
        for nghe in ("Bạn để giấy trong tủ rồi dán kín.",     # chữ khác hẳn
                     "Bạn để giấy trong rỗ rồi dán kín.",      # khác dấu
                     "Bạn để giầy trong rổ rồi dán kín.",      # khác thanh
                     "Bạn để giấy trong rổ rồi gián kính.",    # cặp âm đúng nhưng vần chữ sau sai
                     "Bạn để giấy trong đổ rồi dán kín.",      # đ không phải d
                     "Bạn để giấy trong rổ dán kín."):         # thiếu chữ
            self.assertTrue(VT.both_wrong(CAU, nghe, nghe), nghe)

    def test_mot_may_nghe_khac_han_thi_van_chan(self):
        self.assertTrue(VT.both_wrong(CAU, "Bạn để dấy trong rổ rồi dán kín.", "Bạn để máy trong rổ rồi dán kín."))

    def test_am_doc(self):
        for a, b in (("giếng", "diếng"), ("gì", "dì"), ("giá", "rá"), ("trăm", "chăm")):
            self.assertEqual(VT.am_doc(a), VT.am_doc(b))
        for a, b in (("đá", "dá"), ("sao", "xao"), ("gia", "dia"), ("nón", "lón"), ("trăm", "chằm")):
            self.assertNotEqual(VT.am_doc(a), VT.am_doc(b))


class LuuDoanNghe(Nen):
    def test_cat_dung_doan(self):
        f = self.tmp / "v.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=440:duration=4", str(f)], check=True, stdin=subprocess.DEVNULL)
        am = [{"i": 2, "chu": "giấy", "nghe": ["dấy", "dấy"]}]
        rows = [{"n": 0, "tu": 0.5, "den": 1.5, "text": CAU, "cung_am": am, "both_wrong": []}, {"n": 1, "tu": 2, "den": 3, "text": CAU, "cung_am": am, "both_wrong": ["rổ"]},
                {"n": 2, "tu": 3, "den": 4, "text": CAU, "cung_am": [], "both_wrong": []}]
        ra = RQ.luu_doan_nghe(f, rows, self.tmp)
        self.assertEqual([x["cau"] for x in ra], [1])
        self.assertIn("giấy", ra[0]["lech"][0])
        dai = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ra[0]["doan_nghe"]], capture_output=True, text=True).stdout)
        self.assertAlmostEqual(dai, 1.0, delta=0.12)


# ---------------------------------------------------------------- 4. lúc nhạc vào
class NhacVao(Nen):
    """âm thanh thật (mức 20 %, cổng nhạc) nằm ở test_nhac.LuiNhacVao"""
    EP = {"bgmFile": "a.mp3", "bgmBatDau": 20.0}
    MIX = dict(dur=30.0, music_cut=[[0.0, 1.26]], hit=0.6)

    def thu(self, kho_sai=False, dat_o=0.9, truot=(), dang=0):
        self.voice = self.tmp / "voice.mp3"
        self.voice.write_bytes(b"giong")
        self.muc = []

        def tron(ff, raw, out, ep, v, mix, chi_tieng=False):
            self.muc.append((round(mix["music_cut"][0][1] - 1.26, 3), chi_tieng))
            return Path(f"{self.muc[-1][0]}.wav")

        def nghe(f, timings, chi=None):
            sai = kho_sai if Path(f) == self.voice else float(Path(f).stem) != dat_o
            return [{"n": 3, "text": "câu bốn", "both_wrong": ["ví"] if sai else []}]

        def cong(f, ep, giong, dur, cut, khong_khi=None):
            self.assertEqual((cut[0][1], khong_khi), (round(1.26 + self.muc[-1][0], 3), "tò mò"))  # cổng đo theo đúng chỗ lặng của bản vừa trộn
            return {"loi": ["nhạc to"] if self.muc[-1][0] in truot else []}
        self.va(DV, "tron", side_effect=tron)
        self.va(RQ, "wer_gate", side_effect=nghe)
        self.va(QN, "cong", side_effect=cong)
        with im():
            return DV.thu_nhac_vao("ffmpeg", self.tmp / "r.mp4", self.EP, self.voice, self.MIX, {}, [3], self.tmp, "tò mò", dang)

    def nho(self, ep=None, mix=None):
        return DV.nhac_lui_da_chon({**self.EP, **(ep or {})}, self.voice, {**self.MIX, **(mix or {})}, self.tmp)

    def test_giong_kho_dat_thi_tu_thu_va_nho_lai(self):
        self.assertEqual(self.thu(), 0.9)
        self.assertTrue(all(t for _, t in self.muc))  # chỉ trộn tiếng, không dựng lại hình
        self.assertEqual(self.nho(), 0.9)

    def test_doi_bai_doi_doan_doi_giong_doi_cho_lang_thi_quen_muc_cu(self):
        self.thu()
        self.assertEqual([self.nho({"bgmFile": "b.mp3"}), self.nho({"bgmBatDau": 35.5}), self.nho(mix={"music_cut": [[0.0, 1.3]]})], [0, 0, 0])
        self.voice.write_bytes(b"giong khac")
        self.assertEqual(self.nho(), 0)

    def test_chua_tung_thu_thi_giu_mac_dinh(self):
        self.voice = self.tmp / "voice.mp3"
        self.voice.write_bytes(b"giong")
        self.assertEqual(self.nho(), 0)

    def test_giong_kho_cung_sai_thi_khong_thu(self):
        self.assertIsNone(self.thu(kho_sai=True))
        self.assertEqual(self.muc, [])

    def test_thu_het_van_sai_thi_tra_ve_nhu_cu(self):
        self.assertIsNone(self.thu(dat_o=99))
        self.assertEqual([m for m, _ in self.muc], BS["video"]["nhac_lui_thu"])

    def test_muc_truot_cong_nhac_thi_bo_du_nghe_dung(self):
        self.assertIsNone(self.thu(dat_o=0.9, truot=(0.9,)))

    def test_muc_dang_dung_vua_nghe_sai_thi_khong_thu_lai(self):
        self.thu(dat_o=99, dang=0.6)
        self.assertEqual([m for m, _ in self.muc], [x for x in BS["video"]["nhac_lui_thu"] if x != 0.6])

    def test_khong_bao_gio_vao_truoc_khi_bua_go_xong(self):
        ep, C = mau(MAU[1])
        k6, mix = K.ghep(ep, C, K._caps_gia(ep, C))
        goc = nhac.lang(mix["music_cut"])[0]
        self.assertGreater(goc, k6["bua"]["ra"])
        self.assertLess(goc, k6["caps"][0]["start"])
        for lui in [-1, 0, *BS["video"]["nhac_lui_thu"]]:
            self.assertAlmostEqual(nhac.lang(DV.lui_nhac_vao(mix, lui)["music_cut"])[0], goc + max(0, lui))

    def test_tap_cu_bua_cuoi_van_lang_dung_nhat_bua(self):
        ep, C = ve_bua_cuoi(*mau(MAU[1]))
        k6, mix = K.ghep(ep, C, K._caps_gia(ep, C))
        self.assertEqual(nhac.lang(mix["music_cut"])[0], 0)
        m = DV.lui_nhac_vao(mix, 0.6)
        self.assertEqual(m["music_cut"], [[0.0, 0.6]] + mix["music_cut"])
        self.assertTrue(any(a < k6["bua"]["go"] < b for a, b in m["music_cut"]))


# ---------------------------------------------------------------- 5. búa mở màn
class BuaMoMan(unittest.TestCase):
    def ghep(self, ep, C, som=0.0):
        caps = K._caps_gia(ep, C)
        for c in caps:
            c["start"] += som
            c["end"] += som
            for w in c["words"]:
                w["start"] += som
                w["end"] += som
        return K.ghep(ep, C, caps)

    def loi(self, k6, mix):
        return [x for x in K.soat(k6, mix) if not x.startswith("(nhắc)") and not x.startswith("video ")]

    def test_mac_dinh_o_dau_dung_1_phat(self):
        for ten in MAU:
            k6, mix = self.ghep(*mau(ten))
            b, d = k6["bua"], k6["caps"][0]["start"]
            self.assertTrue(b["dau"])
            self.assertTrue(0 < b["nang"] < b["gio"] < b["go"] < b["ra"] < d <= 1.0, ten)  # giơ trước, gõ, bàn rút, rồi mới đọc
            self.assertEqual([c["n"] for c in mix["cues"]].count("GÕ BÚA"), 1)
            self.assertLess(mix["hit"], d)
            self.assertTrue(mix["bua_dau"])
            self.assertEqual(self.loi(k6, mix), [], ten)
            self.assertEqual(K.ban_do(mau(ten)[0], k6, mix)["v6"]["bua_dau"], d)

    def test_qua_1_giay_la_chan(self):
        self.assertEqual(self.loi(*self.ghep(*mau(MAU[1]), som=0.05)), [])
        self.assertTrue([x for x in self.loi(*self.ghep(*mau(MAU[1]), som=0.1)) if "tối đa 1.0 s" in x])

    def test_giong_chua_chua_cho_thi_khong_ghep(self):
        with self.assertRaises(K.LoiCanh):
            self.ghep(*mau(MAU[1]), som=-0.6)

    def test_go_2_phat_la_chan(self):
        k6, mix = self.ghep(*mau(MAU[1]))
        mix["cues"].append(copy.deepcopy(next(c for c in mix["cues"] if c["n"] == "GÕ BÚA")))
        self.assertTrue([x for x in self.loi(k6, mix) if "chỉ được đúng 1" in x])

    def test_cau_tom_y_phai_co_tro_khac(self):
        ep, C = mau(MAU[1])
        C["tro"] = [t for t in C["tro"] if not t["luc"].startswith("15:")]
        self.assertTrue([x for x in self.loi(*self.ghep(ep, C)) if "câu tóm ý" in x])

    def test_tap_cu_giu_bua_cuoi(self):
        for ten in MAU:
            ep, C = ve_bua_cuoi(*mau(ten))
            k6, mix = self.ghep(ep, C)
            n = C["bua"]["cau"]
            self.assertFalse(k6["bua"].get("dau") or mix.get("bua_dau"))
            self.assertGreater(k6["bua"]["go"], k6["caps"][n - 1]["end"])
            self.assertLess(k6["bua"]["go"], k6["caps"][n]["start"])
            self.assertLess(k6["caps"][0]["start"], 0.5)          # vào lời ngay như lúc dựng
            self.assertEqual(nhac.lang(mix["music_cut"])[0], 0)       # nhạc vẫn vào từ khung đầu
            self.assertEqual(self.loi(k6, mix), [], ten)

    def test_phan_cuoi_chi_co_cau_goi_va_loi_moi(self):
        bai = lambda *n: {"segments": [{"phrases": [{"text": "Câu."}] * k} for k in n]}  # noqa: E731
        self.assertEqual((ME.thu_tu_cuoi(bai(5, 2)), ME.thu_tu_cuoi(bai(5, 3))), ([], []))
        self.assertTrue(ME.thu_tu_cuoi(bai(5, 1))[0].startswith("cảnh báo"))
        for x in (bai(5, 4), bai(9)):
            self.assertFalse(ME.thu_tu_cuoi(x)[0].startswith("cảnh báo"))

    def test_loi_dan_nguoi_viet_va_nguoi_cham(self):
        self.assertIn("BÚA MỞ MÀN", ME.WRITER_HEAD_V6)
        self.assertNotIn('có "goBua": true', ME.SCRIPT_TASK_V6)
        self.assertIn("Búa mở màn", (ROOT / "docs/RUBRIC_CHECKER.md").read_text(encoding="utf-8"))

    def test_man_hinh_chua_doc_thi_chua_co_phu_de(self):
        self.assertTrue("{s < het + 0.24 && (ci > 0 || !dau) && <Caption" in (ROOT / "remotion-app/src/khuon6/Khuon6.tsx").read_text(encoding="utf-8"))


class BuaTapMoi(Nen):
    def r(self, moi):
        r = Tap(self.tmp)
        ep, C = ve_bua_cuoi(*mau(MAU[1]))
        r.ep_json.write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
        (r.ep_dir / "canh.json").write_text(json.dumps(C, ensure_ascii=False), encoding="utf-8")
        r.s.update({"bua_dau": True} if moi else {})
        return r

    def test_tap_moi_lo_khai_bua_cuoi_thi_go(self):
        r = self.r(True)
        self.assertTrue(ME.bo_bua_cuoi(r))
        ep, C = (json.loads((r.ep_dir / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
        self.assertFalse(K.bua_cuoi(ep, C))
        self.assertIn("MỞ MÀN", ME.ghi_chu_bua(r))

    def test_tap_cu_giu_nguyen_tung_byte(self):
        r = self.r(False)
        cu = [(r.ep_dir / f).read_bytes() for f in ("episode.json", "canh.json")]
        self.assertFalse(ME.bo_bua_cuoi(r))
        self.assertEqual(cu, [(r.ep_dir / f).read_bytes() for f in ("episode.json", "canh.json")])
        self.assertNotIn("MỞ MÀN", ME.ghi_chu_bua(r))

    def test_do_tren_bai_giong_that(self):
        for cho in (0.92, 1.38):
            f = self.tmp / f"g{cho}.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=220:duration=1", "-af", f"adelay={int(cho * 1000)}:all=1", str(f)], check=True, stdin=subprocess.DEVNULL)
            self.assertAlmostEqual(qa_v6.tu_dau_toi_loi(f), cho, delta=0.03)


if __name__ == "__main__":
    unittest.main()
