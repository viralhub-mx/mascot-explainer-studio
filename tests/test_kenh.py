"""bộ nhận diện theo kênh (config/kenh.json): màu, tên kênh, nhóm; độ tương phản. Dữ liệu mẫu tự bịa.
Chạy: .venv/bin/python -m unittest tests.test_kenh"""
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
from tests.test_khuon_the_ke import EP, ghep  # noqa: E402

GOC, LUAT = "kien_thuc_ecom", "luat_de_hieu"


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
        self.assertEqual((b["ten"], b["mau"]["nen"], b["mau"]["tong"]["A"]["c"]), ("Luật Dễ Hiểu", "#FFC145", "#7A182E"))
        self.assertEqual(set(b["mau"]["tong"]), set(K.MAU))
        for t in b["mau"]["tong"].values():
            self.assertEqual(set(t), {"c", "tint", "mid", "dk", "on"})

    def test_luat_de_hieu_khong_con_dau_kenh_goc(self):
        k6, mix = ghep(ep={**EP, "kenh": LUAT})
        chu = json.dumps([k6, mix, K.ban_do(EP, k6, mix)], ensure_ascii=False).casefold()
        for x in ("cc6b49", "204,107,73", kenh.bo()["ten"], kenh.nhom()["ten"], GOC):
            self.assertNotIn(x.casefold(), chu)
        self.assertEqual(k6["canh"][-1]["nhom"], kenh.CHUNG)  # kênh chưa có nhóm: chữ chung, không bịa
        self.assertEqual(K.ban_do(EP, k6, mix)["v6"]["nen"], "#FFC145")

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


class TuongPhan(unittest.TestCase):
    def test_cong_thuc(self):
        self.assertEqual(kenh.tuong_phan("#000000", "#FFFFFF"), 21)
        self.assertEqual(kenh.tuong_phan("#FFFFFF", "#000000"), 21)
        self.assertEqual(kenh.tuong_phan("#777777", "#777777"), 1)

    def test_moi_bo_mau_du_doc(self):
        for ma in kenh.cac_bo():
            for ten, chu, nen, x in kenh.do_mau(ma):
                self.assertGreaterEqual(x, 4.5, f"{ma}: {ten} ({chu} trên {nen})")
        self.assertGreater(len(kenh.do_mau(LUAT)), 15)
        self.assertEqual(kenh.do_mau(GOC), [])


if __name__ == "__main__":
    unittest.main()
