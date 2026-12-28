"""khuôn the_ke: mốc chữ, chia khúc phụ đề, vùng an toàn. Dữ liệu mẫu tự bịa."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import khuon_the_ke as K  # noqa: E402
from bang_so import BS  # noqa: E402


def cau(text, t0, hl=()):
    ws = [dict(w=w, start=round(t0 + i * 0.2, 2), end=round(t0 + i * 0.2 + 0.18, 2)) for i, w in enumerate(text.split())]
    return dict(text=text, hl=list(hl), start=t0, end=ws[-1]["end"], words=ws)


CAPS = [cau("Bạn dán nhãn lên thùng hàng.", 0.2), cau("Thùng nào nặng thì cân lại, ghi số cân ra giấy, rồi mới gọi người tới lấy hàng.", 2.0, ["ghi số cân"])]
TIM = dict(speechEnd=CAPS[-1]["end"], segments=[dict(captions=CAPS)])


class TheKe(unittest.TestCase):
    def ghep(self, *canh):
        return K.ghep(dict(canh=list(canh)), TIM, "v.mp3")["the_ke"]

    def test_moc_chu(self):
        self.assertEqual(K.giay("1:thùng hàng", CAPS), CAPS[0]["words"][4]["start"])
        for sai in ("1:xe tải", "9:Bạn", "abc"):
            with self.assertRaises(K.LoiCanh):
                K.giay(sai, CAPS)

    def test_canh_lien_khung_dau(self):
        r = self.ghep(dict(kieu="so_do", cau=1, o=[dict(chu="A", luc="1:nhãn")]), dict(kieu="hoa_don", cau=2))
        self.assertEqual((r["canh"][0]["t"], r["phu"][0]["tu"]), (0, 0))  # khung đầu có hình và chữ
        self.assertEqual(r["canh"][0]["het"], r["canh"][1]["t"])
        self.assertEqual(r["canh"][0]["o"][0]["luc"], CAPS[0]["words"][2]["start"])

    def test_hai_canh_cung_kieu_va_kieu_la(self):
        with self.assertRaises(K.LoiCanh):
            self.ghep(dict(kieu="so_do", cau=1), dict(kieu="so_do", cau=2))
        with self.assertRaises(K.LoiCanh):
            self.ghep(dict(kieu="khong_co", cau=1))

    def test_chia_khuc_du_chu(self):
        p, kh = BS["the_ke"]["phu_de"], K.chia_khuc(CAPS[1])
        self.assertEqual(" ".join(w["w"] for k in kh for w in k["words"]), CAPS[1]["text"])
        self.assertGreater(len(kh), 1)
        for k in kh:
            self.assertLessEqual(K.xep_dong([w["w"] for w in k["words"]], p["co"], p["w"]), p["dong"])
        self.assertEqual([w["w"] for k in kh for w in k["words"] if w["hl"]], ["ghi", "số", "cân"])

    def test_vung_an_toan(self):
        s, k = BS["the_ke"], BS["khung"]
        self.assertGreater(s["vung"]["y"], k["dau_khong_chu_den_y"])
        self.assertLessEqual(s["phu_de"]["y"] + s["phu_de"]["h"], k["day_sach_tu_y"])
        self.assertLessEqual(s["phu_de"]["x"] + s["phu_de"]["w"], s["cot_nut"]["x"])
        self.assertGreater(s["phu_de"]["y"], s["vung"]["day"])

    def test_kieu_khop_va_khong_co_cu(self):
        ma = (ROOT / "remotion-app/src/the_ke/canh.tsx").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"(\w+): [A-Z]\w+", ma[ma.index("export const KIEU"):].split("= {")[1])), K.KIEU)
        for f in (ROOT / "remotion-app/src/the_ke").glob("*.tsx"):
            self.assertIsNone(re.search(r"mascot|khuon6/cu|owl", f.read_text(encoding="utf-8").split("from '../MascotExplainer'")[-1], re.I), f.name)


if __name__ == "__main__":
    unittest.main()
