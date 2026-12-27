"""4 lỗi khuôn v6 (Sếp duyệt sửa 24/12/2026): búa chạm phụ đề 2 dòng, nhãn chong_anh bị che, binh_luan hiện sớm, "eTax" bị nghe thành "Itax". Dữ liệu bịa."""
import json
import math
import os
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import khuon6 as K  # noqa: E402
from mau_bua_cuoi import ve_bua_cuoi  # noqa: E402
from the_v6_cu import the_cu  # noqa: E402
import vi_text as VT  # noqa: E402

V6 = ROOT / "remotion-app" / "src" / "khuon6"
BUA_1 = "Lót kín, bọc riêng rồi hãy dán."
BUA_2 = "Nhớ lót kín, bọc riêng rồi hãy dán thùng."  # 41 chữ cái: máy không tách vế, màn hình 2 dòng
BUA_DAI = "Nhường khoảng trống, lót giấy, bọc riêng, nghiêng thùng trước khi dán."  # 12 từ, trần của luật lời


def mau():
    ep, C = (json.loads((ROOT / "examples" / "mau_v6_dong_goi" / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
    return ep, the_cu(C)


def bua(cau):
    ep, C = ve_bua_cuoi(*mau())  # luật phụ đề này của tập ghi búa ở cuối
    p = next(p for s in ep["segments"] for p in s["phrases"] if p.get("goBua"))
    p.update(text=cau, hl=["bọc riêng"])
    C["bua"].update(dat="15:lót", lay="15:bọc", nang="15:thùng" if cau == BUA_DAI else "15:rồi", gio="15:dán")
    next(c for c in C["canh"] if c["id"] == "tom")["m"]["o"] = ["15:lót", "15:bọc", "15:dán"]
    return K.ghep(ep, C, K._caps_gia(ep, C))


def dinh_bua() -> float:
    """y của điểm cao nhất trên đầu búa lúc giơ cao, tính từ ảnh thật và số trong judge() (cu.tsx)"""
    d = K.doc_kho("dang")["dang"]["bua_cao"]
    a = np.array(Image.open(K.PUB / f"{d['src']}_closed.png").convert("RGBA"))[..., 3]
    y, x = np.nonzero(a > 40)
    s, k, r = a.shape[1] / d["w"], 505 / d["fig"], math.radians(-3.4)
    return float((1621 + (x / s - d["fx"]) * k * math.sin(r) + (y / s - d["fy"]) * k * math.cos(r)).min())


class CanhBua(unittest.TestCase):
    def test_dau_bua_khong_cham_phu_de(self):
        dinh = dinh_bua()
        for cau in (BUA_1, BUA_2, BUA_DAI):
            k6, mix = bua(cau)
            phu = k6["bua"].get("phu") or dict(dong=[2 if cau == BUA_2 else 1] * 2, nang=[0, 0])  # code cũ: không dời
            day = 1028 + phu["dong"][1] * 48 * 1.26 / 2 - phu["nang"][1]
            self.assertLess(day + 8, dinh, cau)  # 8 px: viền màu giấy quanh chữ
            for d, n in zip(phu["dong"], phu["nang"]):  # thẻ không chạm dòng đầu
                self.assertLessEqual(269 + 684 * phu.get("the", 1) + 7.9, 1028 - d * 48 * 1.26 / 2 - n, cau)
            self.assertFalse([x for x in K.soat(k6, mix) if "gõ búa dài" in x])

    def test_chi_thu_the_khi_can(self):
        self.assertNotIn("the", bua(BUA_1)[0]["bua"]["phu"])
        self.assertGreater(bua(BUA_2)[0]["bua"]["phu"]["the"], 0.94)

    def test_giu_nguyen_nhip(self):
        b = bua(BUA_2)[0]["bua"]
        self.assertNotIn("tach", b)
        w = {x["w"].strip(",."): x["start"] for x in bua(BUA_2)[0]["caps"][14]["words"]}
        self.assertEqual((b["lay"], b["nang"], b["gio"]), (w["bọc"], w["rồi"], w["dán"]))

    def test_dai_qua_thi_bao(self):
        k6, mix = bua(BUA_2)
        k6["bua"]["phu"]["dong"] = [4, 2]
        self.assertTrue([x for x in K.soat(k6, mix) if "gõ búa dài 4 dòng" in x])

    def test_man_hinh_dung_so_nay(self):
        t = (V6 / "Khuon6.tsx").read_text(encoding="utf-8")
        self.assertIn("V.bua.phu?.nang[bo ? 1 : 0]", t)
        self.assertIn("K * thuThe(s)", t)


class NhanChongAnh(unittest.TestCase):
    def canh(self, *nhan, muc=True):
        return dict(id="x", kieu="chong_anh", anhs=[dict(anh="a.jpg", nhan=n) for n in nhan], **({"muc": {"ten": "Lót"}} if muc else {}))

    def test_nhan_ngan_khong_doi(self):
        for ds in (("Giấy vụn", "Tấm xốp"), ("Rèm", "Đèn", "Bàn")):
            self.assertEqual(K.khop_chu(self.canh(*ds)), ({}, None, []))

    def test_nhan_bi_che_mot_phan_thi_doi_cho(self):
        co, _, loi = K.khop_chu(self.canh("Giấy vụn, báo cũ", "Tấm xốp"))
        self.assertEqual(loi, [])
        self.assertLess(co["anhsDx"][0], 0)
        self.assertEqual(co["anhsDx"][1], 0)

    def test_the_khong_de_muc_anh_sau_thap_hon_nen_khong_che(self):
        self.assertEqual(K.khop_chu(self.canh("Giấy vụn, báo cũ", "Tấm xốp", muc=False)), ({}, None, []))

    def test_mat_chu_thi_bao(self):
        for ds, i in ((("Giấy vụn lẫn với báo cũ xé nhỏ", "Tấm xốp"), 1), (("Rèm", "Giấy vụn lẫn báo cũ", "Bàn"), 2)):
            loi = K.khop_chu(self.canh(*ds))[2]
            self.assertEqual(len(loi), 1, ds)
            self.assertIn(f"nhãn ảnh {i} mất chữ", loi[0])

    def test_kiem_bat_duoc_trong_ca_tap(self):
        ep, C = mau()
        next(c for c in C["canh"] if c["id"] == "lot")["anhs"][0]["nhan"] = "Giấy vụn lẫn với báo cũ xé nhỏ"
        self.assertTrue([x for x in K.soat(*K.ghep(ep, C, K._caps_gia(ep))) if "mất chữ" in x])

    def test_man_hinh_dung_so_nay(self):
        self.assertIn("coChu(c, 'anhsDx', 0, i)", (V6 / "the_moi.tsx").read_text(encoding="utf-8"))


class BinhLuanChoMoc(unittest.TestCase):
    def ghep(self, **m):
        ep, C = mau()
        C["canh"][-1].update(kieu="binh_luan", m={**dict(gui="16:lót", link="17:nhóm", nut="17:vào", tra="17:cao"), **m})
        k6, mix = K.ghep(ep, C, K._caps_gia(ep))
        return next(c for c in k6["canh"] if c["kieu"] == "binh_luan")["m"], mix

    def test_nut_va_tieng_khong_som_hon_khung(self):
        m, mix = self.ghep()
        self.assertGreater(m["nut"], m["link"])
        self.assertGreater(next(c["hinh"] for c in mix["cues"] if "nút tham gia" in c["n"]), m["nut"])

    def test_nut_sau_link_thi_giu(self):
        m, _ = self.ghep(link="17:vào", nut="17:cao", tra="17:chỉ")
        self.assertEqual(m["nut"], K.Moc(K._caps_gia(mau()[0]))("17:cao"))

    def test_khung_nhom_hien_theo_moc_link(self):
        t = (V6 / "mo_ket.tsx").read_text(encoding="utf-8")
        than = t[t.index("export const BinhLuan"):t.index("/* ---- kết 4")]
        khung = next(d for d in than.splitlines() if "abs(76, 466, 928, 292)" in d)
        self.assertIn("vao(s, khung, 'no')", khung)
        self.assertIn("khung = Math.max(c.t + 0.1, c.m.link)", than)


class NgheETax(unittest.TestCase):
    CAU = "Mở ứng dụng eTax Mobile lên xem."

    def sai(self, nghe, cau=CAU):
        return VT.wer_vs_script(cau, nghe)[0]

    def test_cach_chep_deu_dat(self):
        for x in ("Itax", "eTax", "I-tax", "e tax", "E-Tax", "i tax"):
            self.assertEqual(self.sai(f"Mở ứng dụng {x} Mobile lên xem."), 0, x)

    def test_khong_lot_loi_khac(self):
        for x in ("tax", "thuế", "e tắc", "y tá", "ai tax", "itex", "taxi", "i", ""):
            self.assertGreater(self.sai(f"Mở ứng dụng {x} Mobile lên xem."), 0, x)
        self.assertGreater(self.sai("Bạn gọi itax ra sân bay.", "Bạn gọi taxi ra sân bay."), 0)
        self.assertGreater(self.sai("Mở ứng dụng Itax Mobai lên xem."), 0)

    def test_chi_them_ba_muc(self):
        a = VT.load_pron()["asr_alias"]
        self.assertEqual({k for k, v in a.items() if v == "etax"}, {"itax", "i tax", "e tax"})


if __name__ == "__main__":
    unittest.main()
