"""Đổi cảnh của Cú Diễn không đẩy chữ vào 14 % đầu, 18 % đáy; vùng cắt và mức phóng của trang web giữ trọn dòng chữ (Sếp giao 27/12/2026). Dữ liệu bịa."""
import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import doan_phim as DP  # noqa: E402
import khuon6 as K  # noqa: E402
from bang_so import BS  # noqa: E402

MUC, LE = {"so": "01", "ten": "Tưới cây"}, BS["doan_phim"]["le_chu_mep"]


def canh(*ds):
    """(hướng người viết khai, có đề mục, tràn khung)"""
    return [dict(huong=h, **({"muc": MUC} if m else {}), **({"lon": {"ben": "phai"}} if lon else {})) for h, m, lon in ds]


class HuongTruot(unittest.TestCase):
    def chay(self, *ds):
        c = canh(*ds)
        K.huong_an_toan(c)
        return [x["huong"] for x in c]

    def test_chi_truot_len_khi_ca_hai_canh_co_de_muc(self):
        self.assertEqual(self.chay(("L", 0, 0), ("U", 1, 0), ("U", 1, 0), ("U", 0, 0), ("U", 1, 0)), ["L", "R", "U", "L", "R"])
        self.assertEqual(self.chay(("L", 0, 0), ("L", 1, 1), ("U", 1, 0))[2], "L")  # cảnh cũ tràn khung: không bị cắt dưới thanh đề mục

    def test_de_muc_bi_giau_thi_coi_nhu_khong_co(self):
        c = canh(("L", 0, 0), ("L", 1, 0), ("U", 1, 0))
        c[1]["anMuc"] = True
        K.huong_an_toan(c)
        self.assertNotEqual(c[2]["huong"], "U")

    def test_khong_lap_mot_kieu(self):
        h = self.chay(*[("U", i % 3 == 0, 0) for i in range(14)])
        self.assertFalse([i for i in range(12) if h[i] == h[i + 1] == h[i + 2]], h)

    def test_bai_mau_cu_giu_huong_ban_moi_thi_tu_chon(self):
        f = next(p for p in sorted((ROOT / "examples").glob("*/episode.json")) if json.loads(p.read_text()).get("khuon") == "v6")
        ep, C = json.loads(f.read_text()), json.loads(K.tim_canh(f).read_text())
        def ghep(ne):
            c = copy.deepcopy(C)
            c.pop("ne_chu", None)
            return K.ghep(ep, {**c, **({"ne_chu": ne} if ne else {})}, K._caps_gia(ep, C))[0]
        cu, ba, bon = ghep(0), ghep(3), ghep(4)
        self.assertEqual([c["huong"] for c in cu["canh"]], [c["huong"] for c in ba["canh"]])
        self.assertNotIn("anToan", cu)
        self.assertNotIn("anToan", ba)
        self.assertTrue(bon["anToan"])
        for a, b in zip(bon["canh"], bon["canh"][1:]):
            self.assertTrue(b["huong"] != "U" or a.get("muc") and b.get("muc") and not a.get("lon") and not a.get("anMuc"))

    def test_lop_ve_chi_doi_khi_co_co(self):
        s = ROOT / "remotion-app" / "src" / "khuon6"
        self.assertIn("{AN_TOAN ? null : c.nguon}", (s / "anh_lon.tsx").read_text())
        self.assertTrue(re.search(r"AN_TOAN \? `,\$\{\(1 - 0\.55 \* h\)", (s / "cu.tsx").read_text()))
        self.assertIn("AN_TOAN = !!(V as any).anToan", (s / "nen.tsx").read_text())


class VungCat(unittest.TestCase):
    THAN = [[.07, y, .93, y + .05, 16, f"dòng {y}"] for y in (.3, .4, .5, .6, .7, .8, .9)]
    DAU = [[.1, .06, .5, .13, 18, "thanh đầu trang"]]

    def tron(self, v, dong):
        x, y, w, h = v
        self.assertAlmostEqual(w, h, 4)  # đúng tỉ lệ cửa sổ: lúc phủ kín không xén thêm hai mép
        self.assertTrue(min(x, y) >= 0 and x + w <= 1.0001 and y + h <= 1.0001, v)
        for q in dong:
            if q[3] > y + .004 and q[1] < y + h - .004:
                self.assertTrue(q[0] >= x + min(LE, q[0]) - 1e-4 and q[2] <= x + w - min(LE, 1 - q[2]) + 1e-4, (v, q))

    def test_noi_cho_tron_dong_chu(self):
        for vung in ([.2, .15, .6, .6], [.05, .12, .9, .7], [.1, .1, .5, .9]):
            v = DP.cat_vua_chu(vung, self.THAN)
            self.tron(v, self.THAN)
            self.assertLess(v[2], 1)

    def test_vung_da_vua_thi_giu(self):
        self.assertEqual(DP.cat_vua_chu([.05, .05, .9, .9], self.THAN), [.05, .05, .9, .9])

    def test_keo_theo_thanh_dau_trang_thi_lay_ca_trang(self):
        self.assertEqual(DP.cat_vua_chu([.05, .18, .9, .82], self.DAU + self.THAN), [0, 0, 1, 1])

    def test_phim_quay_tu_truoc_nhu_cu(self):
        with tempfile.TemporaryDirectory() as t:
            g, d = Path(t) / "a.mp4", {"quay": {"url": "https://vi.du"}, "cat": [.2, .15, .6, .6]}
            for mep, mong in ((1, DP.cat_khe(d["cat"], self.THAN)), (2, DP.cat_vua_chu(d["cat"], self.THAN))):
                g.with_suffix(".json").write_text(json.dumps({"dong": self.THAN, "mep": mep}))
                self.assertEqual(DP._cat_cua(d, g), mong)
                x, y, w, h = mong
                q = next(q for q in DP._dong_goc(d, g)["dong"] if q[5] == "dòng 0.5")
                self.assertAlmostEqual(q[1], (.5 - y) / h, 4)

    def test_phong_khong_qua_be_ngang_dong_chu(self):
        hep = [[.3, .5, .6, .55, 16, "ngắn"]]
        p = DP.phong_vua_chu({"x": .1, "y": .5, "to": 2.0}, hep)
        nua = .5 / p["to"]
        self.assertEqual(p["to"], 2.0)
        self.assertTrue(p["x"] - nua <= .3 and p["x"] + nua >= .6, p)
        self.assertIsNone(DP.phong_vua_chu({"x": .5, "y": .5, "to": 1.8}, [[.03, .5, .97, .55, 16, "dài"]]))
        vua = DP.phong_vua_chu({"x": .5, "y": .5, "to": 1.8}, [[.15, .5, .85, .55, 16, "vừa"]])
        self.assertAlmostEqual(vua["to"], 1 / (.7 + 2 * LE), 3)


if __name__ == "__main__":
    unittest.main()
