"""Cú Diễn (khuôn v6, Sếp duyệt 27/12/2026): cú hất thẻ không che số, thẻ ảnh lớn, cảnh bình luận ghim, 10 giây đầu không đứng hình.
Hình vẽ bằng chính mã khuon6, như tests/test_luc.py."""
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import asset_tap  # noqa: E402
import khuon6 as K  # noqa: E402
from test_luc import CO_NODE, May, canh, ghep, mau, nang  # noqa: E402

TK, ND = K.TK, K.ND
DAY = 1574  # vạch 18 % đáy


def mau_a():
    return mau("mau_v6_chup_anh")


def bong(k6, o):
    """tập điểm (lưới 4 px) cú phủ trên màn hình ở một khung"""
    from PIL import Image
    z, st = k6["cu"][o["pose"]], o["st"]
    with Image.open(K.PUB / f"{z['src']}_closed.png") as im:
        a = im.convert("RGBA").getchannel("A")
    k, r, px, ra = st["H"] / z["fig"], math.radians(st["rot"]), a.load(), set()
    for ys in range(2, 1920, 4):
        for xs in range(2, 1080, 4):
            dx, dy = xs - st["cx"], ys - st["foot"]
            u = (dx * math.cos(r) + dy * math.sin(r)) / st.get("sx", 1) * (-1 if st.get("flip") else 1)
            v = (-dx * math.sin(r) + dy * math.cos(r)) / st["sy"]
            ix, iy = (u / k + z["fx"]) * a.width / z["w"], (v / k + z["fy"]) * a.height / z["h"]
            if 0 <= ix < a.width and 0 <= iy < a.height and px[int(ix), int(iy)] > 40 and not (o.get("clip") and ys > o["clip"]):
                ra.add((xs, ys))
    return ra


def phan_che(b, x, y, w, h):
    o = [(i, j) for i in range(2, 1080, 4) if x <= i < x + w for j in range(2, 1920, 4) if y <= j < y + h]
    return sum(p in b for p in o) / len(o)


def man(x, y, w, h):
    """ô trên thẻ (toạ độ gốc) -> màn hình"""
    return 540 + (x - 540) * .9, 269 + (y - 285) * .9, w * .9, h * .9


@unittest.skipUnless(CO_NODE, "chưa cài node_modules")
class CheSo(unittest.TestCase):
    def test_hat_the_mo_dau_khong_che_so(self):
        k6, _ = ghep(*mau_a())
        c, e = k6["canh"][0], next(x for x in k6["tro"] if x["ten"] == "hat_the")
        o = man(84, 857, K.rong_chu(c["so"], K._co_so(c), -7) + 24 + K.rong_chu(c["donVi"], 100), 150)
        f = range(int((e["luc"] + e["truoc"]) * 30), int((e["luc"] + e["giu"] + e["ve"]) * 30) + 2)
        che = [x["f"] for x in May.chay(k6, {"khung": list(f)})["khung"] if phan_che(bong(k6, x["cu"]), *o) > .02]
        self.assertLessEqual(len(che) / 30, .2)
        # mặt sau: số nhắc lại nằm ở dải trên của thẻ, hiện từ nửa sau cú lật
        sau = [i for i in f if i / 30 > e["luc"] + .08]
        che = [x["f"] for x in May.chay(k6, {"khung": sau})["khung"] if phan_che(bong(k6, x["cu"]), 380, 320, 560, 210) > .01]
        self.assertLess(len(che) / 30, .2)

    def test_khai_cho_dung_rieng_thi_giu_dung_cho_do(self):
        ep, C = mau_a()
        next(t for t in C["tro"] if t["ten"] == "hat_the")["x"] = 333
        e = next(x for x in ghep(ep, C)[0]["tro"] if x["ten"] == "hat_the")
        self.assertEqual((e["x"], e["loi"]), (333, "arc"))


class AnhLon(unittest.TestCase):
    def test_bai_vi_du_dung_hai_ba_canh_va_khong_loi(self):
        for ten in ("mau_v6_chup_anh", "mau_v6_dong_goi"):
            ep, C = (json.loads((ROOT / "examples" / ten / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
            k6, mix = ghep(ep, C)
            self.assertEqual(nang(k6, mix), [], ten)
            self.assertIn(sum(c["kieu"] == "anh_lon" for c in k6["canh"]), TK["so_canh"], ten)

    def test_thieu_anh_lon_chi_nhac(self):
        k6, mix = ghep(*mau())
        r = [x for x in K.soat(k6, mix) if "anh_lon" in x]
        self.assertTrue(r and all(x.startswith("(nhắc)") for x in r))

    def test_anh_chiem_du_man_hinh_ke_ca_phan_cu_che(self):
        """ảnh chụp và ảnh màn hình (nhỏ hơn vì có thanh cửa sổ), trừ phần cú và chữ che, vẫn từ 35 %"""
        for cao in (TK["day_hinh"], TK["day_hinh"] - TK["man_hinh_tu"]):
            self.assertGreaterEqual(1080 * cao / (1080 * 1920), TK["ti_le_toi_thieu"])

    @unittest.skipUnless(CO_NODE, "chưa cài node_modules")
    def test_cu_de_goc_anh_khong_che_phu_de_khong_ra_ngoai(self):
        for ben in ("phai", "trai"):
            ep, C = mau_a()
            for c in C["canh"]:
                if c["kieu"] == "anh_lon":
                    c["ben"] = ben
                    c.pop("cho", None)
            next(d for d in C["dang"] if d.get("cau") == 11)["p"] = "celebrate"  # dáng xoè cánh: phải tự nhỏ lại
            k6, mix = ghep(ep, C)
            self.assertEqual(nang(k6, mix), [])
            f = [round((k6["caps"][i - 1]["start"] + .4) * 30) for i in (3, 8, 10, 11)]
            for x in May.chay(k6, {"khung": f})["khung"]:
                L = next(c for c in k6["canh"] if c["t"] <= x["f"] / 30 < c["het"])["lon"]
                b = bong(k6, x["cu"])
                self.assertEqual(phan_che(b, L["x"], L["y"], L["w"], 270), 0, (ben, x["f"]))
                self.assertLess(min(p[1] for p in b), TK["day_hinh"] + 10)
                self.assertLess(max(p[1] for p in b), DAY)
                self.assertTrue(min(p[0] for p in b) > 2 and max(p[0] for p in b) < 1078, (ben, x["f"]))

    @unittest.skipUnless(CO_NODE, "chưa cài node_modules")
    def test_phu_de_doi_cho_cung_khung_voi_cu(self):
        k6, _ = ghep(*mau_a())
        a = k6["caps"][2]["start"] - K.DOI_CU
        r = May.chay(k6, {"khung": [math.floor(a * 30) - 1, math.ceil(a * 30)], "html": True})["khung"]
        canh_cu = f"left:{TK['phu_de']['x']}px;top:{TK['phu_de']['y']}px"
        self.assertEqual([(x["cu"]["st"]["H"] > 600, canh_cu in x["html"].replace(" ", "")) for x in r], [(False, False), (True, True)])

    def test_khai_sai_thi_noi_ro(self):
        for sua, chu in ((dict(ben="giua"), "ben"), (dict(cho="duoi_phai"), "cho"), (dict(chu="a\nb\nc"), "2 dòng"), (dict(soi=dict(x=0, y=0, to=1.2)), "soi")):
            ep, C = mau_a()
            canh(C, "sang").update(sua)
            with self.assertRaisesRegex(K.LoiCanh, chu):
                ghep(ep, C)

    def test_chu_dai_va_phu_de_dai_thi_bao(self):
        ep, C = mau_a()
        canh(C, "sang")["chu"] = "Đặt món hàng sát ngay cạnh cửa sổ phòng khách"
        self.assertTrue(any("dài quá chỗ" in x for x in nang(*ghep(ep, C))))
        dai = dict(text=" ".join(["nghiêng"] * 24), start=0, end=9)
        self.assertIsNone(K.phu_de_lon(dai, []))

    def test_thieu_anh_man_hinh_thi_khong_lay_anh_kho(self):
        """khai man_hinh mà chưa có file: dừng trước bước tìm kho và vẽ AI"""
        m = (ROOT / "scripts" / "asset_tap.py").read_text(encoding="utf-8")
        self.assertLess(m.index('v.get("man_hinh")'), m.index("m = _tim_kho(v, ep"))
        self.assertTrue(hasattr(asset_tap, "lam"))


class GhimNhom(unittest.TestCase):
    def test_khong_co_link_thi_chu_chung(self):
        k6, mix = ghep(*mau_a())
        c = k6["canh"][-2]
        self.assertEqual((c["kieu"], c["lienKet"], nang(k6, mix)), ("ghim_nhom", K.LINK_CHUNG, []))
        self.assertNotRegex(c["lienKet"] + c["loiGhim"], r"http|www|\.com")

    def test_co_link_thi_hien_dung_link(self):
        ep, C = mau_a()
        canh(C, "moi")["lienKet"] = "vi-du.example/nhom"
        self.assertEqual(ghep(ep, C)[0]["canh"][-2]["lienKet"], "vi-du.example/nhom")

    @unittest.skipUnless(CO_NODE, "chưa cài node_modules")
    def test_ngon_tay_cham_dung_o_link(self):
        for ben in ("phai", "trai"):
            ep, C = mau_a()
            canh(C, "moi")["ben"] = ben
            k6, _ = ghep(ep, C)
            c = k6["canh"][-2]
            o, f = c["o_link"], math.ceil((c["m"]["bam"] + .03) * 30)
            x = May.chay(k6, {"khung": [f], "html": True})["khung"][0]
            self.assertEqual(x["cu"]["pose"], "nguoc_nhin")
            b = bong(k6, x["cu"])
            trong = [p for p in b if o["x"] <= p[0] <= o["x"] + o["w"] and o["y"] <= p[1] <= o["y"] + o["h"]]
            self.assertTrue(trong, ben)  # có chạm
            self.assertLess(len(trong) * 16 / (o["w"] * o["h"]), .12, ben)  # chỉ đầu ngón tay, không che tên nhóm
            for chu in ("Đã ghim", "Link vào nhóm", *c["ten"]):
                self.assertIn(chu, x["html"])


class NhipDau(unittest.TestCase):
    def test_khai_nhip_dau_thi_khong_con_doan_dung_yen(self):
        for ten in ("mau_v6_chup_anh", "mau_v6_dong_goi"):
            ep, C = mau(ten)
            C["nhip_dau"] = True
            self.assertEqual(K.lo_dung_yen(ghep(ep, C)[0]), [], ten)

    def test_khong_khai_thi_khong_them_gi_chi_nhac(self):
        ep, C = mau_a()
        C.pop("nhip_dau")
        k6, mix = ghep(ep, C)
        self.assertNotIn("nhip", k6)
        self.assertTrue(any(x.startswith("(nhắc) 10 giây đầu") for x in K.soat(k6, mix)))

    @unittest.skipUnless(CO_NODE, "chưa cài node_modules")
    def test_nhip_anh_chi_phong_anh_nhip_may_phong_nhe_ca_the(self):
        k6, _ = ghep(*mau_a())
        k6.pop("nhip")
        sang = next(c for c in k6["canh"] if c["id"] == "sang")
        ve = lambda t, nhip: May.chay({**k6, "nhip": nhip}, {"khung": [round((t + .6) * 30)], "html": True})["khung"][0]["html"]  # noqa: E731
        la = lambda h: re.sub(r"scale\([^)]*\)", "", h)  # noqa: E731
        for t, may in ((sang["t"] + .5, False), (4.6, True)):
            a, b = ve(t, [dict(t=t, may=may)]), ve(t, [])
            self.assertNotEqual(a, b)
            if may:
                self.assertIn(f"scale({.9 * ND['may']})", a)  # chữ phóng theo thẻ, nhiều nhất 2 %
            else:
                self.assertEqual(la(a), la(b))  # chỉ hệ số phóng của ảnh khác
        self.assertLessEqual(ND["may"], 1.02)


if __name__ == "__main__":
    unittest.main()
