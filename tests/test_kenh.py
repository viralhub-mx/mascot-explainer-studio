"""bộ nhận diện theo kênh (config/kenh.json): màu, tên kênh, nhóm; độ tương phản. Dữ liệu mẫu tự bịa.
Chạy: .venv/bin/python -m unittest tests.test_kenh"""
import contextlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import kenh  # noqa: E402
import khuon_the_ke as K  # noqa: E402
import qa_safe  # noqa: E402
from tests.test_khuon_the_ke import EP, ghep  # noqa: E402

GOC, LUAT = "kien_thuc_ecom", "luat_de_hieu"
MAU = {"nen": "#CFE8E4", "ke": "rgba(20,60,70,0.07)", "vet": "rgba(20,60,70,0.2)", "nen_tren": ["#14404A", "#1D5560"], "tong": {
    "A": {"c": "#14404A", "tint": "#F0F7F8", "mid": "#C3DADF", "dk": "#14404A", "on": "#FFFFFF"}, "B": {"c": "#4A3B78", "tint": "#F3F1FA", "mid": "#D3CCE9", "dk": "#3D3066", "on": "#FFFFFF"},
    "G": {"c": "#2B5E3A", "tint": "#EFF6F0", "mid": "#C4DCCA", "dk": "#234D30", "on": "#FFFFFF"}, "Y": {"c": "#F2D16B", "tint": "#FFF9E6", "mid": "#F8E7B0", "dk": "#5E4700", "on": "#1F1F1F"},
    "N": {"c": "#CBBFA6", "tint": "#FCFAF4", "mid": "#E8E0CF", "dk": "#1F1F1F", "on": "#1F1F1F"}}}
NHAN = {"chu": "Quán Mẫu", "nen": "#14404A", "mau_chu": "#FFFFFF", "bieu_tuong": "can_can", "nen_bieu_tuong": "#F2D16B"}


@contextlib.contextmanager
def kenh_thu(**them):
    """thêm bộ "thu" (tự đặt) vào một bản sao của config/kenh.json"""
    d = json.loads(kenh.FILE.read_text(encoding="utf-8"))
    d["bo_nhan_dien"]["thu"] = {"ten": "Quán Mẫu", "nhom": {"ten": "", "link": ""}, **them}
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "k.json"
        f.write_text(json.dumps(d), encoding="utf-8")
        with mock.patch.object(kenh, "FILE", f):
            yield {**EP, "kenh": "thu"}


class Bo(unittest.TestCase):
    def test_mac_dinh_giu_mau_goc(self):
        b = kenh.bo()
        self.assertEqual((b["ma"], b["mau"], b["nhom"]), (GOC, {}, kenh.nhom()))
        self.assertEqual(kenh.bo({"khuon": "v6"}), b)
        k6 = ghep()[0]
        self.assertEqual((k6["mau"], k6["kenh"]["ma"]), ({}, GOC))

    def test_nhom_cu_y_nguyen(self):
        goc = json.loads(kenh.FILE.read_text(encoding="utf-8"))["nhom"]
        self.assertEqual(kenh.nhom(), {"ten": goc["ten"].strip(), "link": goc["link"].strip()})
        self.assertTrue(goc["ten"])
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "k.json"
            with mock.patch.object(kenh, "FILE", f):
                self.assertEqual(kenh.nhom(), {"ten": "", "link": ""})  # chưa có file
                f.write_text("{}")
                self.assertEqual(kenh.nhom(), {"ten": "", "link": ""})

    def test_luat_de_hieu(self):
        b = kenh.bo({"kenh": LUAT})
        self.assertEqual((b["ten"], b["mau"], b["nhan"]["chu"], b["nhan"]["bieu_tuong"]), ("Luật Dễ Hiểu", {}, "Luật Dễ Hiểu", "can_can"))  # màu gốc, chỉ khác nhãn

    def test_doi_mau_theo_kenh(self):
        with kenh_thu(mau=MAU) as ep:
            k6, mix = ghep(ep=ep)
            self.assertEqual((k6["mau"], K.ban_do(EP, k6, mix)["v6"]["nen"]), (MAU, MAU["nen"]))
            self.assertNotIn("cc6b49", json.dumps([k6, mix]).casefold())
            self.assertEqual(set(MAU["tong"]), set(K.MAU))

    def test_luat_de_hieu_khong_con_dau_kenh_goc(self):
        k6, mix = ghep(ep={**EP, "kenh": LUAT})
        chu = json.dumps([k6, mix, K.ban_do(EP, k6, mix)], ensure_ascii=False).casefold()
        for x in (kenh.bo()["ten"], kenh.nhom()["ten"], GOC):
            self.assertNotIn(x.casefold(), chu)
        self.assertEqual(k6["canh"][-1]["nhom"], kenh.CHUNG)  # kênh chưa có nhóm: chữ chung, không bịa

    def test_doi_kenh_khong_doi_canh(self):
        a, b = ghep()[0], ghep(ep={**EP, "kenh": LUAT})[0]
        self.assertEqual((a["dur"], a["phu"], a["canh"][:-1]), (b["dur"], b["phu"], b["canh"][:-1]))

    def test_link_nhom_co_thi_hien(self):
        d = json.loads(kenh.FILE.read_text(encoding="utf-8"))
        d["bo_nhan_dien"][LUAT]["nhom"] = {"ten": "Nhóm thử", "link": "vidu.vn/nhom"}
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "k.json"
            f.write_text(json.dumps(d), encoding="utf-8")
            with mock.patch.object(kenh, "FILE", f):
                c = ghep(ep={**EP, "kenh": LUAT})[0]["canh"][-1]
        self.assertEqual((c["nhom"], c["ghim"]["chu"]), ("Nhóm thử", "vidu.vn/nhom"))

    def test_ma_la(self):
        with self.assertRaises(ValueError):
            kenh.bo({"kenh": "khong_co"})
        with self.assertRaisesRegex(K.LoiCanh, "bộ nhận diện"):
            ghep(ep={**EP, "kenh": "khong_co"})


def dong(chu, x0, y0, x1, y1):
    return dict(text=chu, x0=x0, y0=y0, x1=x1, y1=y1, conf=0.9)


class Nhan(unittest.TestCase):
    """nhãn tên kênh phía trên thẻ"""

    def test_khong_khai_thi_nhu_cu(self):
        k6, mix = ghep()
        self.assertEqual(k6["kenh"], {"ma": GOC, "ten": kenh.bo()["ten"]})
        self.assertNotIn("nhan_kenh", K.ban_do(EP, k6, mix)["v6"])

    def test_co_khai(self):
        with kenh_thu(nhan=NHAN) as ep:
            k6, mix = ghep(ep=ep)
            self.assertEqual(k6["kenh"]["nhan"], NHAN)
            n = K.ban_do(EP, k6, mix)["v6"]["nhan_kenh"]
            self.assertFalse([x for x in K.soat(k6, mix) if "nhãn tên" in x])
        x0, y0, x1, y1 = n["hop"]
        self.assertEqual((n["chu"], x0 + x1, y0, y1), ("Quán Mẫu", 1080, 161, 259))
        self.assertLess(y1, K.SO["vung"]["y"])  # không chạm mép thẻ

    def test_nhan_dai_bi_bao(self):
        with kenh_thu(nhan={**NHAN, "chu": "Quán Mẫu Chuyên Bán Đồ Gốm Làm Tay"}) as ep:
            self.assertTrue([x for x in K.soat(*ghep(ep=ep)) if "nhãn tên kênh" in x])

    def test_khai_sai(self):
        for x in ({"bieu_tuong": "ngoi_sao"}, {"nen": "đỏ"}, {"chu": ""}):
            with kenh_thu(nhan={**NHAN, **x}), self.assertRaises(ValueError):
                kenh.bo({"kenh": "thu"})

    def test_bieu_tuong_co_ve(self):
        src = (ROOT / "remotion-app/src/the_ke/TheKe.tsx").read_text(encoding="utf-8")
        for x in kenh.BIEU_TUONG:
            self.assertIn(f"  {x}: (m) =>", src)
        ve = src[src.index("export const TheKe:"):]
        self.assertLess(max(ve.index(x) for x in ("<San", "<TenKenh", "<PhuDe")), ve.index("<NhanKenh"))  # vẽ sau cùng, ngoài lớp trượt

    def test_cong_s2_chi_chua_dung_o_nhan(self):
        n = dict(chu="Quán Mẫu", hop=[330, 161, 750, 259])
        ok = lambda *a: qa_safe.la_nhan_kenh(dong(*a), n)  # noqa: E731
        self.assertTrue(ok("Quán Mẫu", 430, 185, 700, 235))
        self.assertTrue(ok("Quan Mâu", 340, 170, 700, 240))  # máy đọc sai dấu
        self.assertTrue(ok("Mẫu", 580, 185, 700, 235))
        self.assertFalse(ok("Giảm giá sốc", 430, 185, 700, 235))  # chữ khác trong ô
        self.assertFalse(ok("Quán Mẫu", 430, 60, 700, 110))  # chữ của nhãn nhưng ngoài ô
        self.assertFalse(ok("Quán Mẫu", 100, 185, 700, 235))
        self.assertFalse(ok("", 430, 185, 700, 235))
        self.assertFalse(qa_safe.la_nhan_kenh(dong("Quán Mẫu", 430, 185, 700, 235), None))  # kênh không khai nhãn thì vẫn chặn


class TuongPhan(unittest.TestCase):
    def test_cong_thuc(self):
        self.assertEqual(kenh.tuong_phan("#000000", "#FFFFFF"), 21)
        self.assertEqual(kenh.tuong_phan("#FFFFFF", "#000000"), 21)
        self.assertEqual(kenh.tuong_phan("#777777", "#777777"), 1)

    def test_moi_bo_mau_du_doc(self):
        for ma in kenh.cac_bo():
            for ten, chu, nen, x in kenh.do_mau(ma):
                self.assertGreaterEqual(x, 4.5, f"{ma}: {ten} ({chu} trên {nen})")
        with kenh_thu(mau=MAU, nhan=NHAN):
            do = kenh.do_mau("thu")
            self.assertGreater(len(do), 15)
            for ten, chu, nen, x in do:
                self.assertGreaterEqual(x, 4.5, f"{ten} ({chu} trên {nen})")
        self.assertEqual([x[0] for x in kenh.do_mau(LUAT)], ["chữ trên nhãn tên kênh", "biểu tượng trên nhãn tên kênh"])
        self.assertEqual(kenh.do_mau(GOC), [])


if __name__ == "__main__":
    unittest.main()
